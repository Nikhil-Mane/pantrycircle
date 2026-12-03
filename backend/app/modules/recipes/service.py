import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.integrations.moderation import ContentModerator, Decision, Verdict
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType
from app.modules.moderation.service import Content
from app.modules.recipes import catalog, repository
from app.modules.recipes.domain import conflicting_ingredients
from app.modules.recipes.models import (
    RECIPE_CLASSES,
    TAG_FORBIDDEN_GROUPS,
    Equipment,
    Ingredient,
    Recipe,
    RecipeEquipment,
    RecipeIngredient,
    RecipeStatus,
    RecipeStep,
    RecipeTag,
)
from app.modules.recipes.schemas import RecipeCreate, RecipeFields, RecipeUpdate
from app.modules.recipes.visibility import visible_to
from app.modules.subscriptions.service import announce_recipe
from app.modules.users.models import User

_SIMPLE_FIELDS = (
    "title",
    "description",
    "cuisine",
    "course",
    "total_minutes",
    "servings",
    "difficulty",
    "calories",
    "protein_grams",
    "cost_amount",
)


class DietMismatchError(BadRequestError):
    code = "diet_mismatch"


class StaleVersionError(ConflictError):
    code = "stale_version"
    message = "This recipe was changed elsewhere. Reload it and try again."


def check_diet(data: RecipeFields) -> None:
    """Reject ingredients that obviously contradict the chosen type or diet tags."""
    names = [item.name for item in data.ingredients]
    recipe_class = RECIPE_CLASSES[data.kind]
    conflicts = set(recipe_class.validate_ingredients(names))
    for tag in data.diet_tags:
        if not recipe_class.allows(tag):
            raise DietMismatchError(
                f"A {data.kind.replace('_', '-')} recipe cannot be tagged {tag}.",
                errors=[{"field": "diet_tags", "message": str(tag)}],
            )
        conflicts.update(conflicting_ingredients(names, TAG_FORBIDDEN_GROUPS[tag]))
    if conflicts:
        listed = ", ".join(sorted(conflicts))
        raise DietMismatchError(
            f"These ingredients do not match the chosen diet: {listed}.",
            errors=[{"field": "ingredients", "message": listed}],
        )


def _check_unique_ingredients(data: RecipeFields) -> None:
    names = [item.name for item in data.ingredients]
    if len(names) != len(set(names)):
        raise BadRequestError(
            "List each ingredient once.",
            errors=[{"field": "ingredients", "message": "Duplicate ingredient."}],
        )


def _written_text(data: RecipeFields) -> str:
    """Everything the creator typed, for the content check."""
    lines = [data.title, data.description, *data.steps]
    lines += [f"{item.quantity} {item.unit} {item.name}" for item in data.ingredients]
    lines += [*data.equipment, *data.tags]
    return "\n".join(line for line in lines if line)


def _content(recipe_id: uuid.UUID, author_id: uuid.UUID, text: str, version: int) -> Content:
    return Content(
        type=ContentType.RECIPE,
        id=recipe_id,
        author_id=author_id,
        excerpt=text,
        source=text,
        version=version,
    )


def _held_content(content: Content) -> Content:
    # Two different recipes with the same text each need their own review.
    return Content(
        type=content.type,
        id=content.id,
        author_id=content.author_id,
        excerpt=content.excerpt,
        source=f"held:{content.id}:{content.version}:{content.source!s}",
        version=content.version,
    )


async def _apply_fields(session: AsyncSession, recipe: Recipe, data: RecipeFields) -> None:
    ingredient_ids = await catalog.get_or_create(
        session, Ingredient, [item.name for item in data.ingredients]
    )
    equipment_ids = await catalog.get_or_create(session, Equipment, data.equipment)

    for field in _SIMPLE_FIELDS:
        setattr(recipe, field, getattr(data, field))
    recipe.steps = [
        RecipeStep(position=position, instruction=instruction)
        for position, instruction in enumerate(data.steps, start=1)
    ]
    recipe.ingredients = [
        RecipeIngredient(
            ingredient_id=ingredient_ids[item.name],
            position=position,
            quantity=item.quantity,
            unit=item.unit,
        )
        for position, item in enumerate(data.ingredients, start=1)
    ]
    recipe.equipment = [RecipeEquipment(equipment_id=item_id) for item_id in equipment_ids.values()]
    all_tags = dict.fromkeys([*data.diet_tags, *data.tags])
    recipe.tags = [RecipeTag(tag=str(tag)) for tag in all_tags]
    recipe.ingredient_ids = sorted(ingredient_ids.values())
    recipe.equipment_ids = sorted(equipment_ids.values())


def announce_once(session: AsyncSession, recipe: Recipe) -> None:
    """Tell followers the first time a recipe becomes public."""
    if recipe.announced_at is None:
        recipe.announced_at = datetime.now(UTC)
        announce_recipe(session, recipe_id=recipe.id, creator_id=recipe.creator_id)


async def get_recipe(session: AsyncSession, recipe_id: uuid.UUID) -> Recipe:
    """Loads any recipe. Use view_recipe for requests from users."""
    recipe = await repository.get_detail(session, recipe_id)
    if recipe is None:
        raise NotFoundError("That recipe does not exist.")
    return recipe


async def view_recipe(session: AsyncSession, recipe_id: uuid.UUID, viewer: User) -> Recipe:
    # Hidden recipes give the same answer as missing ones.
    visible = await session.scalar(
        select(Recipe.id).where(Recipe.id == recipe_id, visible_to(viewer))
    )
    if visible is None:
        raise NotFoundError("That recipe does not exist.")
    recipe = await get_recipe(session, recipe_id)
    if recipe.creator_id != viewer.id and recipe.status == RecipeStatus.PUBLISHED:
        await repository.record_view(session, recipe_id, viewer.id)
        await session.commit()
        recipe = await get_recipe(session, recipe_id)
    return recipe


async def create_recipe(
    session: AsyncSession,
    settings: Settings,
    moderator: ContentModerator,
    creator_id: uuid.UUID,
    data: RecipeCreate,
) -> Recipe:
    existing = await repository.find_by_request_id(session, creator_id, data.client_request_id)
    if existing:
        return await get_recipe(session, existing)

    _check_unique_ingredients(data)
    check_diet(data)
    # No database connection is held while the content check runs.
    await session.commit()
    text = _written_text(data)
    verdict = await moderator.check_text(text)
    content = _content(uuid.uuid4(), creator_id, text, version=1)
    await moderation_service.enforce(session, settings, content, verdict)

    recipe = RECIPE_CLASSES[data.kind](
        id=content.id, creator_id=creator_id, client_request_id=data.client_request_id
    )
    await _apply_fields(session, recipe, data)
    recipe.status = RecipeStatus.PUBLISHED if verdict.allowed else RecipeStatus.PENDING
    session.add(recipe)
    try:
        await session.flush()
        if verdict.allowed:
            # Part of this transaction, so followers hear about every published recipe.
            announce_once(session, recipe)
        else:
            await moderation_service.hold(session, _held_content(content), verdict)
        await session.commit()
    except IntegrityError:
        # The same request arrived twice at once; return the copy that was saved.
        await session.rollback()
        existing = await repository.find_by_request_id(session, creator_id, data.client_request_id)
        if not existing:
            raise
        return await get_recipe(session, existing)
    return await get_recipe(session, recipe.id)


async def lock_own_recipe(session: AsyncSession, recipe_id: uuid.UUID, user_id: uuid.UUID) -> int:
    """Lock the recipe until the transaction ends and return its version."""
    found = await repository.lock_owner_and_version(session, recipe_id)
    if found is None:
        raise NotFoundError("That recipe does not exist.")
    owner_id, version = found
    if owner_id != user_id:
        raise ForbiddenError("Only the owner can change this recipe.")
    return version


async def update_recipe(
    session: AsyncSession,
    settings: Settings,
    moderator: ContentModerator,
    recipe_id: uuid.UUID,
    user_id: uuid.UUID,
    data: RecipeUpdate,
) -> Recipe:
    if await lock_own_recipe(session, recipe_id, user_id) != data.version:
        raise StaleVersionError()
    _check_unique_ingredients(data)
    check_diet(data)
    await session.commit()

    text = _written_text(data)
    verdict = await moderator.check_text(text)
    content = _content(recipe_id, user_id, text, version=data.version + 1)
    await moderation_service.enforce(session, settings, content, verdict)

    # Locked again, because the recipe may have changed during the check.
    if await lock_own_recipe(session, recipe_id, user_id) != data.version:
        raise StaleVersionError()
    # Changing the diet type changes the Python class, so the object is loaded afterwards.
    await repository.set_kind(session, recipe_id, data.kind)
    recipe = await get_recipe(session, recipe_id)

    # Old rows are removed first, because new rows may reuse the same primary keys.
    recipe.steps.clear()
    recipe.ingredients.clear()
    recipe.equipment.clear()
    recipe.tags.clear()
    await session.flush()

    await _apply_fields(session, recipe, data)
    recipe.version = data.version + 1
    recipe.updated_at = datetime.now(UTC)
    # Editing cannot bring back a recipe that an administrator removed without a new review.
    if verdict.allowed and recipe.status == RecipeStatus.BLOCKED:
        verdict = Verdict(Decision.REVIEW, "edited after removal")
    if verdict.allowed:
        recipe.status = RecipeStatus.PUBLISHED
        await moderation_service.supersede_pending(session, ContentType.RECIPE, recipe_id)
        announce_once(session, recipe)
    else:
        recipe.status = RecipeStatus.PENDING
        await moderation_service.hold(session, _held_content(content), verdict)
    await session.commit()
    return await get_recipe(session, recipe_id)
