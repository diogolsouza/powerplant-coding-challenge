# =============================================================================
#  MODULE  : models.py
#  PURPOSE : The shape of the data in and out of the API. Pydantic checks
#            the payload with these rules before any of my code runs.
#            If something is wrong here, the API returns 422 (layer 1).
# =============================================================================
from enum import Enum

from pydantic import BaseModel, Field, model_validator

# =============================================================================
#  CLASS   : PlantType
#  PURPOSE : The 3 plant types of the challenge, in one place.
# -----------------------------------------------------------------------------
#  NOTES   : (str, Enum) so each value is also a normal string, and Pydantic
#            reads it straight from the JSON.
# =============================================================================
class PlantType(str, Enum):
    GASFIRED = "gasfired"
    TURBOJET = "turbojet"
    WINDTURBINE = "windturbine"

# =============================================================================
#  CLASS   : Fuels
#  PURPOSE : Fuel prices and wind for the hour. The JSON keys have odd
#            names like "gas(euro/MWh)", so I map them with alias.
# -----------------------------------------------------------------------------
#  FIELD        CONSTRAINT         WHY
#  -----------  -----------------  --------------------------------------------
#  gas          >= 0               a price can't be negative
#  kerosine     >= 0               same
#  co2          >= 0               same
#  wind         0 to 100           it is a %, so more than 100 makes no sense
# =============================================================================
class Fuels(BaseModel):
    gas: float = Field(alias="gas(euro/MWh)", ge=0)
    kerosine: float = Field(alias="kerosine(euro/MWh)", ge=0)
    co2: float = Field(alias="co2(euro/ton)", ge=0)
    wind: float = Field(alias="wind(%)", ge=0, le=100)

# =============================================================================
#  CLASS   : Powerplant
#  PURPOSE : One plant we can use to meet the load.
# -----------------------------------------------------------------------------
#  FIELD        CONSTRAINT         WHY
#  -----------  -----------------  --------------------------------------------
#  name         not empty          it is how the plant shows in the response
#  type         PlantType          only these 3 exist in the challenge
#  efficiency   > 0 and <= 1       I divide by it to get the cost, so 0 would
#                                  break. And it is a ratio, max 1.
#  pmin         >= 0               can be 0 (turbojet and wind have 0)
#  pmax         >= 0               can't be negative
#  pmin, pmax   pmin <= pmax       checked in the validator below, with the
#                                  plant name in the message
# =============================================================================
class Powerplant(BaseModel):
    name: str = Field(min_length=1)
    type: PlantType
    efficiency: float = Field(gt=0, le=1)
    pmin: float = Field(ge=0)
    pmax: float = Field(ge=0)

    @model_validator(mode="after")
    def check_pmin_not_above_pmax(self):
        if self.pmin > self.pmax:
            raise ValueError(f"Powerplant '{self.name}': pmin ({self.pmin}) cannot be greater than pmax ({self.pmax})")
        return self

# =============================================================================
#  CLASS   : ProductionPlanRequest
#  PURPOSE : The whole body of POST /productionplan.
# -----------------------------------------------------------------------------
#  FIELD        CONSTRAINT         WHY
#  -----------  -----------------  --------------------------------------------
#  load         > 0                I decided 0 is not a valid request, there
#                                  is nothing to plan
#  powerplants  at least 1         no plants, no plan
# =============================================================================
class ProductionPlanRequest(BaseModel):
    load: float = Field(gt=0)
    fuels: Fuels
    powerplants: list[Powerplant] = Field(min_length=1)

# =============================================================================
#  CLASS   : PowerOutput
#  PURPOSE : One line of the response: a plant and how much it produces.
# -----------------------------------------------------------------------------
#  No constraints: this is the output, not user input.
# =============================================================================
class PowerOutput(BaseModel):
    name: str
    p: float