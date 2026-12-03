import base64
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.core.errors import BadRequestError
from app.modules.recipes.domain import Course, Cuisine, DietPreference
from app.modules.recipes.schemas import ItemName, RecipeCard, Tag, normalise_name

PAGE_SIZE = 12
# Deep pages are slow and rarely useful.
MAX_OFFSET = 960


class SortOrder(StrEnum):
    RECOMMENDED = "recommended"
    TOP_RATED = "top_rated"
    NEWEST = "newest"
    MOST_VIEWED = "most_viewed"
    TRENDING = "trending"


class SearchScope(StrEnum):
    TITLE = "title"
    CREATOR = "creator"
    TYPE = "type"


class VegChoice(StrEnum):
    ALL = "all"
    VEG = "veg"
    NON_VEG = "non_veg"


Names = Annotated[list[ItemName], Field(max_length=50)]


class SearchFilters(BaseModel):
    """Every filter is optional, so filters work without a keyword."""

    model_config = ConfigDict(extra="forbid")

    q: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = ""
    scope: list[SearchScope] = list(SearchScope)
    creator: Annotated[str, AfterValidator(normalise_name)] | None = None

    veg: VegChoice = VegChoice.ALL
    diet: DietPreference = DietPreference.ANY
    cuisine: Cuisine | None = None
    course: Course | None = None
    tag: Tag | None = None

    # Results must contain every one of these ingredients.
    contains: Names = []
    # With "cook_with_pantry", results need nothing outside this list and the staples.
    pantry: Names = []
    cook_with_pantry: bool = False
    my_equipment: Names = []
    only_my_equipment: bool = False

    max_cost: Annotated[float, Field(ge=0)] | None = None
    max_minutes: Annotated[int, Field(ge=1)] | None = None
    min_speed: Annotated[float, Field(ge=0.5, le=5, multiple_of=0.5)] | None = None
    max_difficulty: Annotated[float, Field(ge=0.5, le=5, multiple_of=0.5)] | None = None
    max_calories: Annotated[int, Field(ge=0)] | None = None
    min_protein: Annotated[int, Field(ge=0)] | None = None
    min_views: Annotated[int, Field(ge=0)] | None = None
    min_rating: Annotated[float, Field(ge=1, le=5)] | None = None
    # Only the asking user's saved recipes. Nobody can list another person's saves.
    saved: bool = False

    sort: SortOrder = SortOrder.RECOMMENDED
    cursor: Annotated[str, StringConstraints(max_length=32)] | None = None
    limit: Annotated[int, Field(ge=1, le=24)] = PAGE_SIZE


class SearchResults(BaseModel):
    items: list[RecipeCard]
    next_cursor: str | None


def encode_cursor(offset: int) -> str:
    return base64.urlsafe_b64encode(f"o:{offset}".encode()).decode()


def decode_cursor(cursor: str | None) -> int:
    """Cursors are opaque to clients, so how pages are found can change later."""
    if cursor is None:
        return 0
    try:
        prefix, value = base64.urlsafe_b64decode(cursor.encode()).decode().split(":")
        offset = int(value)
    except (ValueError, UnicodeDecodeError) as error:
        raise BadRequestError("The page cursor is not valid.") from error
    if prefix != "o" or not 0 <= offset <= MAX_OFFSET:
        raise BadRequestError("The page cursor is not valid.")
    return offset
