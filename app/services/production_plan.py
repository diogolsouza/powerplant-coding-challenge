# =============================================================================
#  MODULE  : production_plan.py
#  PURPOSE : The calculation. Decides how much each plant produces, cheapest
#            first (merit order). No FastAPI in here on purpose, so I can
#            test it alone.
# =============================================================================
from app.models import ProductionPlanRequest, PowerOutput

# =============================================================================
#  CLASS   : ProductionPlanError
#  PURPOSE : Raised when the payload is valid but there is no plan, like a
#            load bigger than all the plants together.
# -----------------------------------------------------------------------------
#  NOTES   : main.py turns it into a 400 (layer 2). It lives here and not in
#            main.py so this file doesn't need to know about HTTP.
# =============================================================================
class ProductionPlanError(Exception):
    pass

def calculate_production_plan(request: ProductionPlanRequest)  -> list[PowerOutput]:
    
    pps = request.powerplants

    power_outputs = []

    for pp in pps:
        power_outputs.append(PowerOutput(name=pp.name, p=0))
    
    return power_outputs