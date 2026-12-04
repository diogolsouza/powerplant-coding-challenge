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

# =============================================================================
#  FUNCTION : calculate_cost_per_mwh
#  PURPOSE  : How much it costs a plant to make 1 MWh. This is what decides
#             the merit order, cheapest first.
# -----------------------------------------------------------------------------
#  TYPE         COST
#  -----------  ---------------------------------------------------------------
#  windturbine  0, wind is free
#  gasfired     gas price / efficiency
#  turbojet     kerosine price / efficiency
# =============================================================================
def calculate_cost_per_mwh(plant, fuels):
    if plant.type == "windturbine":
        return 0
    elif plant.type == "gasfired":
        return fuels.gas / plant.efficiency
    elif plant.type == "turbojet":
        return fuels.kerosine / plant.efficiency
    else:
        raise ProductionPlanError(f"Unknown plant type: {plant.type}")

# =============================================================================
#  FUNCTION : calculate_production_capacity
#  PURPOSE  : The most a plant can produce this hour, in MW.
# -----------------------------------------------------------------------------
#  TYPE         CAPACITY
#  -----------  ---------------------------------------------------------------
#  windturbine  pmax x wind / 100 (wind comes as a %, like 60)
#  gasfired     pmax
#  turbojet     pmax
# =============================================================================
def calculate_production_capacity(plant, fuels):
    if plant.type == "windturbine":
        return (plant.pmax * fuels.wind) / 100
    elif plant.type == "gasfired" or plant.type == "turbojet":
        return plant.pmax
    else:
        raise ProductionPlanError(f"Unknown plant type: {plant.type}")


# =============================================================================
#  FUNCTION : calculate_production_plan
#  PURPOSE  : The main one. Takes the payload and returns how much each
#             plant produces, so the total is the load, cheapest first.
# -----------------------------------------------------------------------------
#  STEPS
#  1. sort the plants by cost per MWh (merit order)
#  2. fill the load in that order, each plant gives as much as it can
#  3. pmin: if a plant ended up between 0 and its pmin, raise it to pmin
#     and take the difference back from the cheaper plants before it
#  4. if part of the load is still left, raise ProductionPlanError
# -----------------------------------------------------------------------------
#  NOTES    : Everything is in tenths of MW, as integers (910 -> 9100).
#             So every p is a multiple of 0.1 and the total is exactly the
#             load, no float problems. Divided by 10 only at the end.
#             It takes the first plan that works, not always the cheapest
#             one possible, but it is right for the example payloads.
# =============================================================================
def calculate_production_plan(request: ProductionPlanRequest)  -> list[PowerOutput]:
    
    pps = request.powerplants    

    # Sort the plants by cost, cheapest first
    pps = sorted(pps, key=lambda plant: calculate_cost_per_mwh(plant, request.fuels))

    remaining = round(request.load * 10)
    production = {}

    for pp in pps:
        capacity = round(calculate_production_capacity(pp, request.fuels) * 10)
        produced = min(capacity, remaining)
        remaining = remaining - produced
        production[pp.name] = produced

    
    # pmin problem: if a plant has pmin > 0, it must produce at least that much or it can't run. So we need to check that and adjust the production plan accordingly.
    for i, pp in enumerate(pps):

        pmin = round(pp.pmin * 10)

        # only plants that are ON but below their pmin
        if 0 < production[pp.name] < pmin:
            missing = pmin - production[pp.name]

            # most expensive first, never below their own pmin
            for earlier in reversed(pps[:i]):
                    can_give = production[earlier.name] - round(earlier.pmin * 10)
                    give = min(can_give, missing)
                    if give > 0:
                        production[earlier.name] -= give
                        missing -= give
                    if missing == 0:
                        break

            if missing > 0:
                raise ProductionPlanError(f"Cannot run {pp.name} at its pmin")

            production[pp.name] = pmin

    if remaining > 0:
        raise ProductionPlanError("Load bigger than all plants together")
    
    
    
    power_outputs = []

    for pp in pps:
        power_outputs.append(PowerOutput(name=pp.name, p=production[pp.name] / 10))
    
    return power_outputs