"""Read-only search queries over recipe data."""

import uuid
from dataclasses import dataclass

from sqlalchemy import ColumnElement, Integer, Select, false, func, literal, or_, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import InstrumentedAttribute

from app.modules.recipes.domain import DIET_TAGS, DietPreference, max_minutes_for_speed
from app.modules.recipes.models import Recipe, RecipeTag, kinds_allowing
from app.modules.recipes.visibility import is_public
from app.modules.search.schemas import SearchFilters, SearchScope, VegChoice
from app.modules.social.models import SavedRecipe
from app.modules.users.models import User


@dataclass(frozen=True)
class ItemIds:
    """Catalog IDs for the names in the filters. Unknown names have no ID."""

    contains: list[int]
    has_unknown_contains: bool
    pantry: list[int]
    equipment: list[int]


def _int_array(values: list[int]) -> ColumnElement[list[int]]:
    return literal(values, ARRAY(Integer))


def _uses_any(column: InstrumentedAttribute[list[int]], wanted: list[int]) -> ColumnElement[bool]:
    """True when the recipe has at least one wanted item. Unknown names match nothing."""
    return column.overlap(_int_array(wanted)) if wanted else false()


def _has_tag(condition: ColumnElement[bool]) -> ColumnElement[bool]:
    return select(RecipeTag.recipe_id).where(RecipeTag.recipe_id == Recipe.id, condition).exists()


def _keyword_condition(filters: SearchFilters) -> ColumnElement[bool]:
    keyword = filters.q
    conditions: list[ColumnElement[bool]] = []
    # "autoescape" treats % and _ typed by users as ordinary characters.
    if SearchScope.TITLE in filters.scope:
        conditions.append(Recipe.title.icontains(keyword, autoescape=True))
    if SearchScope.CREATOR in filters.scope:
        full_name = User.first_name + " " + User.last_name
        conditions.append(
            Recipe.creator_id.in_(
                select(User.id).where(
                    or_(
                        User.username.icontains(keyword, autoescape=True),
                        full_name.icontains(keyword, autoescape=True),
                    )
                )
            )
        )
    if SearchScope.TYPE in filters.scope:
        as_code = keyword.lower().replace(" ", "_").replace("-", "_")
        conditions += [
            Recipe.cuisine.contains(as_code, autoescape=True),
            Recipe.course.contains(as_code, autoescape=True),
            _has_tag(RecipeTag.tag.contains(keyword.lower(), autoescape=True)),
        ]
    return or_(false(), *conditions)


def _diet_conditions(filters: SearchFilters) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    if filters.veg != VegChoice.ALL:
        veg_kinds = kinds_allowing(DietPreference.VEGETARIAN)
        wanted = Recipe.kind.in_(veg_kinds)
        conditions.append(wanted if filters.veg == VegChoice.VEG else ~wanted)
    if filters.diet != DietPreference.ANY:
        conditions.append(Recipe.kind.in_(kinds_allowing(filters.diet)))
        if filters.diet in DIET_TAGS:
            conditions.append(_has_tag(RecipeTag.tag == filters.diet.value))
    return conditions


def _range_conditions(filters: SearchFilters) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    if filters.max_cost is not None:
        conditions.append(Recipe.cost_amount <= filters.max_cost)
    if filters.max_minutes is not None:
        conditions.append(Recipe.total_minutes <= filters.max_minutes)
    if filters.min_speed is not None:
        limit = max_minutes_for_speed(filters.min_speed)
        if limit is not None:
            conditions.append(Recipe.total_minutes <= limit)
    if filters.max_difficulty is not None:
        conditions.append(Recipe.difficulty <= filters.max_difficulty)
    if filters.max_calories is not None:
        conditions.append(Recipe.calories <= filters.max_calories)
    if filters.min_protein is not None:
        conditions.append(Recipe.protein_grams >= filters.min_protein)
    if filters.min_views is not None:
        conditions.append(Recipe.view_count >= filters.min_views)
    if filters.min_rating is not None:
        # Compares totals, which avoids dividing by zero for unrated recipes.
        conditions += [
            Recipe.rating_count > 0,
            Recipe.rating_sum >= filters.min_rating * Recipe.rating_count,
        ]
    return conditions


def build_query(
    filters: SearchFilters, ids: ItemIds, preference: DietPreference, viewer_id: uuid.UUID
) -> Select[Recipe]:
    conditions = [*_diet_conditions(filters), *_range_conditions(filters)]
    # Others' recipes must be public. Your own list also shows items awaiting review.
    own_list = Recipe.creator_id == viewer_id if filters.creator else false()
    conditions.append(or_(is_public(), own_list))
    if filters.saved:
        conditions.append(
            Recipe.id.in_(select(SavedRecipe.recipe_id).where(SavedRecipe.user_id == viewer_id))
        )
    if filters.q:
        conditions.append(_keyword_condition(filters))
    if filters.creator:
        conditions.append(
            Recipe.creator_id.in_(select(User.id).where(User.username == filters.creator))
        )
    for column, value in ((Recipe.cuisine, filters.cuisine), (Recipe.course, filters.course)):
        if value:
            conditions.append(column == value.value)
    if filters.tag:
        conditions.append(_has_tag(RecipeTag.tag == filters.tag))

    if ids.has_unknown_contains:
        conditions.append(false())
    elif ids.contains:
        conditions.append(Recipe.ingredient_ids.contains(_int_array(ids.contains)))
    # Typed words narrow the results by themselves: recipes that use at least one of them.
    # The tick boxes make it strict: nothing else may be needed.
    if filters.cook_with_pantry:
        conditions.append(Recipe.ingredient_ids.contained_by(_int_array(ids.pantry)))
    elif filters.pantry:
        conditions.append(_uses_any(Recipe.ingredient_ids, ids.pantry))
    if filters.only_my_equipment:
        conditions.append(Recipe.equipment_ids.contained_by(_int_array(ids.equipment)))
    elif filters.my_equipment:
        conditions.append(_uses_any(Recipe.equipment_ids, ids.equipment))

    # A recommendation never includes food outside the viewer's diet.
    if preference != DietPreference.ANY:
        conditions.append(Recipe.kind.in_(kinds_allowing(preference)))
        if preference in DIET_TAGS:
            conditions.append(_has_tag(RecipeTag.tag == preference.value))

    return select(Recipe).where(*conditions)


def popular_tags_query(limit: int) -> Select[str]:
    return (
        select(RecipeTag.tag)
        .join(Recipe, Recipe.id == RecipeTag.recipe_id)
        .where(is_public())
        .group_by(RecipeTag.tag)
        .order_by(func.count().desc(), RecipeTag.tag)
        .limit(limit)
    )
