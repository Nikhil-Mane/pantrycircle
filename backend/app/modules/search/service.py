import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.preferences import service as preferences_service
from app.modules.recipes import catalog
from app.modules.recipes.domain import DietPreference
from app.modules.recipes.models import Equipment, Ingredient
from app.modules.recipes.repository import card_options
from app.modules.recipes.schemas import RecipeCard
from app.modules.search import repository
from app.modules.search.ranking import (
    MostViewedRanking,
    NewestRanking,
    RankingContext,
    RankingStrategy,
    RecommendedRanking,
    TopRatedRanking,
    TrendingRanking,
)
from app.modules.search.schemas import (
    MAX_OFFSET,
    SearchFilters,
    SearchResults,
    SortOrder,
    decode_cursor,
    encode_cursor,
)

# Assumed to be in every kitchen for "cook with my ingredients".
PANTRY_STAPLES = ("water", "salt", "oil", "cooking oil")

_STRATEGIES: dict[SortOrder, RankingStrategy] = {
    SortOrder.RECOMMENDED: RecommendedRanking(),
    SortOrder.TOP_RATED: TopRatedRanking(),
    SortOrder.NEWEST: NewestRanking(),
    SortOrder.MOST_VIEWED: MostViewedRanking(),
    SortOrder.TRENDING: TrendingRanking(),
}


async def _resolve_ids(session: AsyncSession, filters: SearchFilters) -> repository.ItemIds:
    contains = await catalog.find_ids(session, Ingredient, filters.contains)
    # Staples count only for "cook with my ingredients", where nothing else may be needed.
    pantry_words = (
        [*filters.pantry, *PANTRY_STAPLES] if filters.cook_with_pantry else filters.pantry
    )
    pantry = await catalog.find_ids(session, Ingredient, pantry_words)
    equipment = await catalog.find_ids(session, Equipment, filters.my_equipment)
    return repository.ItemIds(
        contains=list(contains.values()),
        has_unknown_contains=len(contains) < len(set(filters.contains)),
        pantry=list(pantry.values()),
        equipment=list(equipment.values()),
    )


async def search(
    session: AsyncSession, filters: SearchFilters, viewer_id: uuid.UUID
) -> SearchResults:
    offset = decode_cursor(filters.cursor)
    preferences = await preferences_service.get_preferences(session, viewer_id)
    # The saved diet limits recommendations only. Other sorts follow the chosen filters.
    diet_limit = preferences.diet if filters.sort == SortOrder.RECOMMENDED else DietPreference.ANY
    context = RankingContext(viewer_id=viewer_id, preferences=preferences)

    statement = (
        repository.build_query(filters, await _resolve_ids(session, filters), diet_limit, viewer_id)
        .options(*card_options())
        .order_by(*_STRATEGIES[filters.sort].order_by(context))
        .offset(offset)
        # One extra row shows whether another page exists.
        .limit(filters.limit + 1)
    )
    recipes = list((await session.scalars(statement)).unique())
    next_offset = offset + filters.limit
    has_more = len(recipes) > filters.limit and next_offset <= MAX_OFFSET
    return SearchResults(
        items=[RecipeCard.from_recipe(recipe) for recipe in recipes[: filters.limit]],
        next_cursor=encode_cursor(next_offset) if has_more else None,
    )


async def popular_tags(session: AsyncSession) -> list[str]:
    return list(await session.scalars(repository.popular_tags_query(limit=20)))
