# =============================================================================
#  MODULE  : main.py
#  PURPOSE : The API. Gets the payload on POST /productionplan (port 8888)
#            and sends back the plan. The calculation is not here, it is in
#            app/services/production_plan.py
# -----------------------------------------------------------------------------
#  ERRORS
#  LAYER  STATUS  LEVEL    WHEN
#  -----  ------  -------  ---------------------------------------------------
#  1      422     WARNING  payload is wrong (checked in models.py)
#  2      400     WARNING  payload is ok but the plan is not possible
#  3      500     ERROR    something else broke, a bug
# =============================================================================
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.models import ProductionPlanRequest, PowerOutput
from app.services.production_plan import calculate_production_plan, ProductionPlanError

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

logger = logging.getLogger(__name__)

app = FastAPI()

# =============================================================================
#  FUNCTION : create_production_plan
#  PURPOSE  : Gets the payload and returns the plan.
# -----------------------------------------------------------------------------
#  NOTES    : I kept this one small on purpose. Only HTTP stuff here, the
#             logic is in the service so I can test it without FastAPI.
# =============================================================================
@app.post("/productionplan", response_model=list[PowerOutput]) 
def create_production_plan(request: ProductionPlanRequest):
    return calculate_production_plan(request)

# =============================================================================
#  FUNCTION : error_response
#  PURPOSE  : Makes the error JSON.
# -----------------------------------------------------------------------------
#  NOTES    : All 3 handlers use it, so the errors always look the same:
#             {"error": "...", "details": ["..."]}
# =============================================================================
def error_response(status_code: int, error: str, details: list[str]) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error, "details": details}
    )

# =============================================================================
#  FUNCTION : handle_validation_error (LAYER #1 - 422 - WARNING)
#  PURPOSE  : Sends back all the payload errors in one go.
# -----------------------------------------------------------------------------
#  NOTES    : I join the full path (body -> powerplants -> 0 -> type) so
#             you can see which plant is wrong, not only the field.
# =============================================================================
@app.exception_handler(RequestValidationError)
def  handle_validation_error (request: Request, exc: RequestValidationError):
    errors = exc.errors()
    
    details = []
    
    for error in errors:
        location = " -> ".join(str(loc) for loc in error['loc'])
        details.append(f"{location}: {error['msg']}")
    
    logger.warning(f"Request validation error: {details}") 
    
    return error_response(status_code=422, error="Invalid payload", details=details)

# =============================================================================
#  FUNCTION : handle_production_plan_error (LAYER #2 - 400 - WARNING)
#  PURPOSE  : When the calculation says no, like when the load can not be met
#             with the plants we have.
# -----------------------------------------------------------------------------
#  NOTES    : I used 400 because the payload itself is fine, it is the
#             request that can not be done.
# =============================================================================
@app.exception_handler(ProductionPlanError)
def handle_production_plan_error(request: Request, exc: ProductionPlanError):
    logger.warning(f"Production plan error: {str(exc)}")
    
    return error_response(status_code=400, error="Production plan error", details=[str(exc)])

# =============================================================================
#  FUNCTION : handle_catastrophic                  (LAYER #3 - 500 - ERROR)
#  PURPOSE  : Catches anything the other two do not catch.
# -----------------------------------------------------------------------------
#  NOTES    : exc_info=exc and not True! FastAPI calls this after the error
#             was already caught, so with True the stack trace is empty.
#             I found this testing it.
#             The client only gets a generic message, nothing from inside.
# =============================================================================
@app.exception_handler(Exception)
def handle_catastrophic(request: Request, exc: Exception):
    logger.exception(f"Unexpected error: {str(exc)}", exc_info=exc)
    
    return error_response(status_code=500, error="Catastrophic server error", details=["An unexpected error occurred."])