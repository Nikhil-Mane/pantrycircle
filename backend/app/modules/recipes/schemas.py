import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.modules.recipes.domain import (
    DIET_TAGS,
    Course,
    Cuisine,
    DietBadge,
    DietPreference,
    RecipeKind,
    speed_for_minutes,
)
from app.modules.recipes.models import (
    MediaKind,
    Recipe,
    RecipeMedia,
    RecipeStatus,
    ReviewStatus,
    average_rating,
)
from app.modules.users.schemas import avatar_url

INGREDIENT_PREVIEW_COUNT = 6


def normalise_name(value: str) -> str:
    """Lower case with single spaces, so "Green  Chilli" and "green chilli" match."""
    return " ".join(value.lower().split())


ItemName = Annotated[
    str, AfterValidator(normalise_name), StringConstraints(min_length=1, max_length=60)
]
Tag = Annotated[str, AfterValidator(normalise_name), StringConstraints(min_length=1, max_length=30)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)]
StepText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def _check_diet_tags(values: list[DietPreference]) -> list[DietPreference]:
    if not set(values) <= DIET_TAGS:
        raise ValueError("Only vegan and jain can be used as diet tags.")
    return list(dict.fromkeys(values))


class IngredientInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ItemName
    quantity: ShortText = ""
    unit: ShortText = ""


class RecipeFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: RecipeKind
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    cuisine: Cuisine
    course: Course
    total_minutes: Annotated[int, Field(ge=1, le=2880)]
    servings: Annotated[int, Field(ge=1, le=100)]
    difficulty: Annotated[Decimal, Field(ge=Decimal("0.5"), le=5, multiple_of=Decimal("0.5"))]
    # Optional: a creator may not know these. Filters on them skip recipes without a value.
    calories: Annotated[int, Field(ge=0, le=10000)] | None = None
    protein_grams: Annotated[int, Field(ge=0, le=1000)] | None = None
    cost_amount: Annotated[Decimal, Field(ge=0, le=100000, decimal_places=2)] | None = None
    ingredients: Annotated[list[IngredientInput], Field(min_length=1, max_length=50)]
    equipment: Annotated[list[ItemName], Field(max_length=20), AfterValidator(_unique)] = []
    steps: Annotated[list[StepText], Field(min_length=1, max_length=40)]
    diet_tags: Annotated[list[DietPreference], AfterValidator(_check_diet_tags)] = []
    tags: Annotated[list[Tag], Field(max_length=10), AfterValidator(_unique)] = []


class RecipeCreate(RecipeFields):
    client_request_id: uuid.UUID


class RecipeUpdate(RecipeFields):
    version: int


class CreatorSummary(BaseModel):
    username: str
    first_name: str
    last_name: str
    avatar_url: str | None


class DietBadgeResponse(BaseModel):
    kind: RecipeKind
    is_veg: bool

    @classmethod
    def from_badge(cls, badge: DietBadge) -> "DietBadgeResponse":
        return cls(kind=badge.kind, is_veg=badge.is_veg)


class MediaResponse(BaseModel):
    id: uuid.UUID
    kind: MediaKind
    url: str
    review_status: ReviewStatus

    @classmethod
    def from_media(cls, media: RecipeMedia) -> "MediaResponse":
        return cls(
            id=media.id,
            kind=MediaKind(media.kind),
            url=f"/api/v1/media/recipes/{media.id}",
            review_status=ReviewStatus(media.review_status),
        )


def _cover_url(recipe: Recipe) -> str | None:
    for media in recipe.media:
        if media.kind == MediaKind.IMAGE and media.review_status == ReviewStatus.APPROVED:
            return MediaResponse.from_media(media).url
    return None


class RecipeCard(BaseModel):
    """What search results show. The query must load creator, tags, media and ingredients."""

    id: uuid.UUID
    title: str
    creator: CreatorSummary
    diet: DietBadgeResponse
    tags: list[str]
    cuisine: Cuisine
    course: Course
    total_minutes: int
    speed: float
    difficulty: float
    cost_amount: float | None
    cost_currency: str
    calories: int | None
    protein_grams: int | None
    servings: int
    view_count: int
    rating_average: float | None
    rating_count: int
    comment_count: int
    cover_url: str | None
    status: RecipeStatus
    ingredient_preview: list[str]
    created_at: datetime

    @classmethod
    def from_recipe(cls, recipe: Recipe) -> "RecipeCard":
        creator = recipe.creator
        return cls(
            id=recipe.id,
            title=recipe.title,
            creator=CreatorSummary(
                username=creator.username,
                first_name=creator.first_name,
                last_name=creator.last_name,
                avatar_url=avatar_url(creator),
            ),
            diet=DietBadgeResponse.from_badge(recipe.diet_badge()),
            tags=[tag.tag for tag in recipe.tags],
            cuisine=Cuisine(recipe.cuisine),
            course=Course(recipe.course),
            total_minutes=recipe.total_minutes,
            speed=speed_for_minutes(recipe.total_minutes),
            difficulty=float(recipe.difficulty),
            cost_amount=None if recipe.cost_amount is None else float(recipe.cost_amount),
            cost_currency=recipe.cost_currency,
            calories=recipe.calories,
            protein_grams=recipe.protein_grams,
            servings=recipe.servings,
            view_count=recipe.view_count,
            rating_average=average_rating(recipe.rating_sum, recipe.rating_count),
            rating_count=recipe.rating_count,
            comment_count=recipe.comment_count,
            cover_url=_cover_url(recipe),
            status=RecipeStatus(recipe.status),
            ingredient_preview=[
                item.ingredient.name for item in recipe.ingredients[:INGREDIENT_PREVIEW_COUNT]
            ],
            created_at=recipe.created_at,
        )


class IngredientResponse(BaseModel):
    name: str
    quantity: str
    unit: str


class RecipeDetail(RecipeCard):
    description: str
    steps: list[str]
    ingredients: list[IngredientResponse]
    equipment: list[str]
    media: list[MediaResponse]
    version: int
    is_owner: bool

    @classmethod
    def for_viewer(
        cls, recipe: Recipe, viewer_id: uuid.UUID, *, is_admin: bool = False
    ) -> "RecipeDetail":
        is_owner = recipe.creator_id == viewer_id
        return cls(
            **RecipeCard.from_recipe(recipe).model_dump(),
            description=recipe.description,
            steps=[step.instruction for step in recipe.steps],
            ingredients=[
                IngredientResponse(
                    name=item.ingredient.name, quantity=item.quantity, unit=item.unit
                )
                for item in recipe.ingredients
            ],
            equipment=sorted(item.equipment.name for item in recipe.equipment),
            # Media waiting for review is shown only to the owner and administrators.
            media=[
                MediaResponse.from_media(media)
                for media in recipe.media
                if is_owner or is_admin or media.review_status == ReviewStatus.APPROVED
            ],
            version=recipe.version,
            is_owner=is_owner,
        )
