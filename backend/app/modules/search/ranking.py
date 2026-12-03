"""Sort orders. Each strategy turns a recipe into a database sort expression.

Formulas:
- Most viewed: total unique daily views.
- Trending: views in the last 7 days / square root of (age in days + 2).
- Top rated: weighted rating = (sum of scores + 5 x 3) / (number of ratings + 5).
  Five imaginary 3-star ratings stop a single 5-star rating from ranking first.
- Recommended: +4 for a creator the viewer subscribes to, +3 for a preferred cuisine,
  +2 for a cuisine viewed recently, +2 for a cuisine the viewer rated 4 or 5,
  +1 within the calorie limit, +1 meeting the protein goal, plus (weighted rating - 3)
  and a small popularity score ln(1 + views).
  The diet preference is not scored: unsuitable recipes are removed before ranking.
"""

import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol

from sqlalchemy import ColumnElement, Float, Select, case, cast, func, select
from sqlalchemy.orm import aliased

from app.modules.preferences.schemas import Preferences
from app.modules.recipes.models import Recipe, RecipeView
from app.modules.social.models import Rating
from app.modules.subscriptions.models import Follow

TRENDING_DAYS = 7
HISTORY_DAYS = 30
RATING_PRIOR_COUNT = 5
RATING_PRIOR_SCORE = 3
GOOD_SCORE = 4


@dataclass(frozen=True)
class RankingContext:
    viewer_id: uuid.UUID
    preferences: Preferences = field(default_factory=Preferences)


class RankingStrategy(Protocol):
    def order_by(self, context: RankingContext) -> list[ColumnElement[Any]]: ...


def _tie_breakers() -> list[ColumnElement[Any]]:
    # A unique last key keeps the order stable between pages.
    return [Recipe.created_at.desc(), Recipe.id.desc()]


def _weighted_rating() -> ColumnElement[Any]:
    total = Recipe.rating_sum + RATING_PRIOR_COUNT * RATING_PRIOR_SCORE
    return cast(total, Float) / (Recipe.rating_count + RATING_PRIOR_COUNT)


def _bonus(condition: ColumnElement[bool], points: int) -> ColumnElement[Any]:
    return case((condition, points), else_=0)


class NewestRanking:
    def order_by(self, context: RankingContext) -> list[ColumnElement[Any]]:
        return _tie_breakers()


class MostViewedRanking:
    def order_by(self, context: RankingContext) -> list[ColumnElement[Any]]:
        return [Recipe.view_count.desc(), *_tie_breakers()]


class TopRatedRanking:
    def order_by(self, context: RankingContext) -> list[ColumnElement[Any]]:
        return [_weighted_rating().desc(), Recipe.rating_count.desc(), *_tie_breakers()]


class TrendingRanking:
    def order_by(self, context: RankingContext) -> list[ColumnElement[Any]]:
        recent_views = (
            select(func.count())
            .where(
                RecipeView.recipe_id == Recipe.id,
                RecipeView.viewed_on >= func.current_date() - TRENDING_DAYS,
            )
            .correlate(Recipe)
            .scalar_subquery()
        )
        age_days = func.extract("epoch", func.now() - Recipe.created_at) / 86400
        score = cast(recent_views, Float) / func.sqrt(cast(age_days, Float) + 2)
        return [score.desc(), *_tie_breakers()]


def _viewed_cuisines(viewer_id: uuid.UUID) -> Select[str]:
    viewed = aliased(Recipe)
    return (
        select(viewed.cuisine)
        .join(RecipeView, RecipeView.recipe_id == viewed.id)
        .where(
            RecipeView.viewer_id == viewer_id,
            RecipeView.viewed_on >= func.current_date() - HISTORY_DAYS,
        )
    )


def _liked_cuisines(viewer_id: uuid.UUID) -> Select[str]:
    liked = aliased(Recipe)
    return (
        select(liked.cuisine)
        .join(Rating, Rating.recipe_id == liked.id)
        .where(Rating.user_id == viewer_id, Rating.score >= GOOD_SCORE)
    )


class RecommendedRanking:
    def order_by(self, context: RankingContext) -> list[ColumnElement[Any]]:
        preferences = context.preferences
        subscriptions = select(Follow.followed_id).where(Follow.follower_id == context.viewer_id)

        score: ColumnElement[Any] = func.ln(cast(Recipe.view_count + 1, Float))
        score = score + (_weighted_rating() - RATING_PRIOR_SCORE)
        score = score + _bonus(Recipe.creator_id.in_(subscriptions), 4)
        score = score + _bonus(Recipe.cuisine.in_(_viewed_cuisines(context.viewer_id)), 2)
        score = score + _bonus(Recipe.cuisine.in_(_liked_cuisines(context.viewer_id)), 2)
        if preferences.cuisines:
            score = score + _bonus(Recipe.cuisine.in_(preferences.cuisines), 3)
        if preferences.max_calories is not None:
            score = score + _bonus(Recipe.calories <= preferences.max_calories, 1)
        if preferences.min_protein_grams is not None:
            score = score + _bonus(Recipe.protein_grams >= preferences.min_protein_grams, 1)
        return [score.desc(), *_tie_breakers()]
