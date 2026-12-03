from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.modules.recipes.domain import Cuisine, DietPreference


class Preferences(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    diet: DietPreference = DietPreference.ANY
    cuisines: Annotated[list[Cuisine], Field(max_length=len(Cuisine))] = []
    max_calories: Annotated[int, Field(ge=1, le=10000)] | None = None
    min_protein_grams: Annotated[int, Field(ge=0, le=1000)] | None = None
