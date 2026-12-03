"""Who may see a recipe. Every query for other people's content uses these conditions."""

from sqlalchemy import ColumnElement, and_, or_, select, true

from app.modules.recipes.models import Recipe, RecipeStatus
from app.modules.users.models import User, UserStatus


def is_public() -> ColumnElement[bool]:
    """Published, by an account that is not suspended."""
    active_creators = select(User.id).where(User.status == UserStatus.ACTIVE)
    return and_(Recipe.status == RecipeStatus.PUBLISHED, Recipe.creator_id.in_(active_creators))


def visible_to(viewer: User) -> ColumnElement[bool]:
    """Public recipes, your own in any state, and everything for administrators."""
    if viewer.is_admin:
        return true()
    return or_(is_public(), Recipe.creator_id == viewer.id)
