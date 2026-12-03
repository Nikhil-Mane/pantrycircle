"""Recipe tables and the recipe class hierarchy (single-table inheritance)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, ClassVar

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models import Base, CreatedAtMixin
from app.modules.recipes.domain import (
    DIET_TAGS,
    DietBadge,
    DietPreference,
    FoodGroup,
    RecipeKind,
    conflicting_ingredients,
)
from app.modules.users.models import User

_CASCADE = "all, delete-orphan"
_ANIMAL_GROUPS = frozenset({FoodGroup.MEAT, FoodGroup.SEAFOOD, FoodGroup.EGG})


class MediaKind(StrEnum):
    IMAGE = "image"
    VIDEO = "video"


class ReviewStatus(StrEnum):
    APPROVED = "approved"
    PENDING = "pending"


class RecipeStatus(StrEnum):
    PUBLISHED = "published"
    PENDING = "pending"
    BLOCKED = "blocked"


def average_rating(rating_sum: int, rating_count: int) -> float | None:
    """One decimal place. None means the recipe has not been rated."""
    return round(rating_sum / rating_count, 1) if rating_count else None


class Ingredient(Base):
    __tablename__ = "ingredients"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)


class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True
    )
    ingredient_id: Mapped[int] = mapped_column(ForeignKey("ingredients.id"), primary_key=True)
    position: Mapped[int]
    quantity: Mapped[str] = mapped_column(String(20), default="")
    unit: Mapped[str] = mapped_column(String(20), default="")
    ingredient: Mapped[Ingredient] = relationship(lazy="joined")


class RecipeEquipment(Base):
    __tablename__ = "recipe_equipment"

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True
    )
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), primary_key=True)
    equipment: Mapped[Equipment] = relationship(lazy="joined")


class RecipeStep(Base):
    __tablename__ = "recipe_steps"

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    instruction: Mapped[str] = mapped_column(Text)


class RecipeTag(Base):
    __tablename__ = "recipe_tags"
    __table_args__ = (Index("ix_recipe_tags_tag", "tag"),)

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True
    )
    tag: Mapped[str] = mapped_column(String(30), primary_key=True)


class RecipeMedia(CreatedAtMixin, Base):
    __tablename__ = "recipe_media"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(5))
    storage_key: Mapped[str] = mapped_column(String(100))
    review_status: Mapped[str] = mapped_column(String(10))


class RecipeView(Base):
    """One row per viewer, recipe and day, so reloading a page does not inflate view counts."""

    __tablename__ = "recipe_views"
    __table_args__ = (Index("ix_recipe_views_day", "viewed_on", "recipe_id"),)

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True
    )
    viewer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    viewed_on: Mapped[date] = mapped_column(primary_key=True)


class Recipe(CreatedAtMixin, Base):
    """Abstract base class. Only the subclasses can be created.

    Each subclass says which diets it suits, how it is labelled and which ingredients it
    refuses. Callers use these methods without checking the concrete type.
    """

    __tablename__ = "recipes"
    __table_args__ = (
        UniqueConstraint("creator_id", "client_request_id"),
        CheckConstraint("total_minutes BETWEEN 1 AND 2880", name="minutes_range"),
        CheckConstraint("difficulty BETWEEN 0.5 AND 5", name="difficulty_range"),
        CheckConstraint("cost_amount >= 0", name="cost_not_negative"),
        Index("ix_recipes_creator_created", "creator_id", "created_at"),
        Index("ix_recipes_created", "created_at"),
        Index("ix_recipes_views", "view_count"),
        Index("ix_recipes_ingredient_ids", "ingredient_ids", postgresql_using="gin"),
        Index("ix_recipes_equipment_ids", "equipment_ids", postgresql_using="gin"),
        # Speeds up "contains" text search on titles in any language.
        Index(
            "ix_recipes_title_trgm",
            "title",
            postgresql_using="gin",
            postgresql_ops={"title": "gin_trgm_ops"},
        ),
    )

    badge_kind: ClassVar[RecipeKind]
    is_veg: ClassVar[bool]
    allowed_preferences: ClassVar[frozenset[DietPreference]]
    forbidden_groups: ClassVar[frozenset[FoodGroup]]

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    creator_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # Sent by the browser, so a retried "create" cannot make a second copy.
    client_request_id: Mapped[uuid.UUID]
    kind: Mapped[str] = mapped_column(String(10))
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(500), default="")
    cuisine: Mapped[str] = mapped_column(String(20))
    course: Mapped[str] = mapped_column(String(20))
    total_minutes: Mapped[int]
    servings: Mapped[int]
    difficulty: Mapped[Decimal] = mapped_column(Numeric(2, 1))
    calories: Mapped[int | None]  # per serving
    protein_grams: Mapped[int | None]  # per serving
    cost_amount: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    cost_currency: Mapped[str] = mapped_column(String(3), default="INR")
    view_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    # Totals kept here so lists need no counting. They change with the rows they count.
    rating_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    rating_sum: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    comment_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    status: Mapped[str] = mapped_column(
        String(10), default=RecipeStatus.PUBLISHED, server_default=RecipeStatus.PUBLISHED.value
    )
    # Set once, when followers are told. Later edits and approvals send nothing more.
    announced_at: Mapped[datetime | None]
    # Raised on each edit, so one edit cannot silently overwrite another.
    version: Mapped[int] = mapped_column(default=1, server_default=text("1"))
    # Copies of the linked IDs, kept for fast pantry and equipment filters.
    ingredient_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    equipment_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())

    creator: Mapped[User] = relationship(lazy="raise")
    steps: Mapped[list[RecipeStep]] = relationship(
        cascade=_CASCADE, order_by=RecipeStep.position, lazy="raise"
    )
    ingredients: Mapped[list[RecipeIngredient]] = relationship(
        cascade=_CASCADE, order_by=RecipeIngredient.position, lazy="raise"
    )
    equipment: Mapped[list[RecipeEquipment]] = relationship(cascade=_CASCADE, lazy="raise")
    tags: Mapped[list[RecipeTag]] = relationship(
        cascade=_CASCADE, order_by=RecipeTag.tag, lazy="raise"
    )
    media: Mapped[list[RecipeMedia]] = relationship(
        cascade=_CASCADE, order_by=RecipeMedia.created_at, lazy="raise"
    )

    __mapper_args__ = {"polymorphic_on": "kind"}

    def __init__(self, **values: Any) -> None:
        if type(self) is Recipe:
            raise TypeError("Recipe is abstract; create one of its subclasses.")
        super().__init__(**values)

    @classmethod
    def allows(cls, preference: DietPreference) -> bool:
        """Whether this type of recipe can ever suit the preference."""
        return preference in cls.allowed_preferences

    def is_suitable_for(self, preference: DietPreference) -> bool:
        if not self.allows(preference):
            return False
        return preference not in DIET_TAGS or preference in {tag.tag for tag in self.tags}

    def diet_badge(self) -> DietBadge:
        return DietBadge(kind=self.badge_kind, is_veg=self.is_veg)

    @classmethod
    def validate_ingredients(cls, names: list[str]) -> list[str]:
        """Return the ingredients that contradict this type of recipe."""
        return conflicting_ingredients(names, cls.forbidden_groups)


class VegRecipe(Recipe):
    __mapper_args__ = {"polymorphic_identity": RecipeKind.VEG}
    badge_kind = RecipeKind.VEG
    is_veg = True
    allowed_preferences = frozenset(DietPreference)
    forbidden_groups = _ANIMAL_GROUPS


class NonVegRecipe(Recipe):
    __mapper_args__ = {"polymorphic_identity": RecipeKind.NON_VEG}
    badge_kind = RecipeKind.NON_VEG
    is_veg = False
    allowed_preferences = frozenset({DietPreference.ANY})
    forbidden_groups = frozenset()


class EggRecipe(NonVegRecipe):
    """Contains egg but no meat or seafood."""

    __mapper_args__ = {"polymorphic_identity": RecipeKind.EGG}
    badge_kind = RecipeKind.EGG
    allowed_preferences = NonVegRecipe.allowed_preferences | {
        DietPreference.EGGETARIAN,
        DietPreference.PESCETARIAN,
    }
    forbidden_groups = frozenset({FoodGroup.MEAT, FoodGroup.SEAFOOD})


class SeafoodRecipe(NonVegRecipe):
    """Contains seafood but no other meat."""

    __mapper_args__ = {"polymorphic_identity": RecipeKind.SEAFOOD}
    badge_kind = RecipeKind.SEAFOOD
    allowed_preferences = NonVegRecipe.allowed_preferences | {DietPreference.PESCETARIAN}
    forbidden_groups = frozenset({FoodGroup.MEAT})


RECIPE_CLASSES: dict[RecipeKind, type[Recipe]] = {
    cls.badge_kind: cls for cls in (VegRecipe, NonVegRecipe, EggRecipe, SeafoodRecipe)
}

# Extra rules that a diet tag adds on top of the recipe type.
TAG_FORBIDDEN_GROUPS: dict[DietPreference, frozenset[FoodGroup]] = {
    DietPreference.VEGAN: _ANIMAL_GROUPS | {FoodGroup.DAIRY, FoodGroup.HONEY},
    DietPreference.JAIN: _ANIMAL_GROUPS | {FoodGroup.ROOT, FoodGroup.HONEY},
}


def kinds_allowing(preference: DietPreference) -> list[RecipeKind]:
    """Used by search, so the database filter follows the same class rules."""
    return [kind for kind, cls in RECIPE_CLASSES.items() if cls.allows(preference)]
