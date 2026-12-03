"""Recipe values and diet rules that do not depend on the database or the web framework."""

import math
import re
from dataclasses import dataclass
from enum import StrEnum


class RecipeKind(StrEnum):
    VEG = "veg"
    NON_VEG = "non_veg"
    EGG = "egg"
    SEAFOOD = "seafood"


class DietPreference(StrEnum):
    ANY = "any"
    VEGETARIAN = "vegetarian"
    EGGETARIAN = "eggetarian"
    PESCETARIAN = "pescetarian"
    VEGAN = "vegan"
    JAIN = "jain"


# These two can both apply to one dish, so they are tags and not subclasses.
DIET_TAGS = frozenset({DietPreference.VEGAN, DietPreference.JAIN})


class Cuisine(StrEnum):
    INDIAN = "indian"
    PAN_ASIAN = "pan_asian"
    CHINESE = "chinese"
    ENGLISH = "english"
    ITALIAN = "italian"
    MEXICAN = "mexican"
    MEDITERRANEAN = "mediterranean"
    OTHER = "other"


class Course(StrEnum):
    BREAKFAST = "breakfast"
    APPETIZER = "appetizer"
    SOUP = "soup"
    SALAD = "salad"
    MAIN = "main"
    BREAD = "bread"
    SNACK = "snack"
    DESSERT = "dessert"
    BEVERAGE = "beverage"


class FoodGroup(StrEnum):
    MEAT = "meat"
    SEAFOOD = "seafood"
    EGG = "egg"
    DAIRY = "dairy"
    HONEY = "honey"
    ROOT = "root or fungus"


@dataclass(frozen=True)
class DietBadge:
    kind: RecipeKind
    is_veg: bool


_KEYWORDS: dict[FoodGroup, tuple[str, ...]] = {
    FoodGroup.MEAT: (
        "chicken", "mutton", "beef", "pork", "lamb", "bacon", "ham", "meat", "turkey",
        "sausage", "salami", "duck", "gelatin", "gelatine", "lard", "keema", "gosht", "murgh",
    ),
    FoodGroup.SEAFOOD: (
        "fish", "prawn", "shrimp", "crab", "lobster", "tuna", "salmon", "squid", "mussel",
        "oyster", "anchovy", "anchovies", "sardine", "pomfret", "surmai", "machli", "jhinga",
    ),
    FoodGroup.EGG: ("egg", "anda", "mayonnaise"),
    FoodGroup.DAIRY: (
        "milk", "butter", "ghee", "paneer", "cheese", "curd", "yogurt", "yoghurt", "cream",
        "buttermilk",
    ),
    FoodGroup.HONEY: ("honey",),
    FoodGroup.ROOT: (
        "onion", "garlic", "potato", "potatoes", "carrot", "beetroot", "radish", "ginger",
        "turnip", "yam", "mushroom",
    ),
}  # fmt: skip

# Words such as "coconut milk" or "mock chicken" name plant foods.
_PLANT_MARKERS = re.compile(
    r"\b(coconut|almond|soy|soya|oat|rice|peanut|cashew|cocoa|shea|vegan|mock|plant[- ]based|"
    r"eggless|egg[- ]free)\b"
)
_NOT_ANIMAL = re.compile(r"\begg ?plants?\b|\boyster mushrooms?\b")
_PATTERNS = {
    group: re.compile(rf"\b({'|'.join(words)})(s|es)?\b") for group, words in _KEYWORDS.items()
}


def food_groups(ingredient: str) -> set[FoodGroup]:
    """A keyword check to catch obvious mistakes. It cannot certify that a dish is suitable."""
    name = ingredient.lower()
    groups = {group for group, pattern in _PATTERNS.items() if pattern.search(name)}
    if _PLANT_MARKERS.search(name):
        groups -= {FoodGroup.MEAT, FoodGroup.SEAFOOD, FoodGroup.EGG, FoodGroup.DAIRY}
    if _NOT_ANIMAL.search(name):
        groups -= {FoodGroup.EGG, FoodGroup.SEAFOOD}
    return groups


def conflicting_ingredients(names: list[str], forbidden: frozenset[FoodGroup]) -> list[str]:
    return [name for name in names if food_groups(name) & forbidden]


MINUTES_PER_SPEED_STEP = 15
MAX_SPEED = 5.0
MIN_SPEED = 0.5


def speed_for_minutes(minutes: int) -> float:
    """Up to 15 minutes is 5 stars; each further 15 minutes removes half a star."""
    steps = math.ceil(minutes / MINUTES_PER_SPEED_STEP) - 1
    return max(MIN_SPEED, MAX_SPEED - steps * 0.5)


def max_minutes_for_speed(speed: float) -> int | None:
    """The longest cooking time that still has at least this speed. None means no limit."""
    if speed <= MIN_SPEED:
        return None
    return (int((MAX_SPEED - speed) * 2) + 1) * MINUTES_PER_SPEED_STEP
