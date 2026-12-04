# =============================================================================
#  MODULE  : test_production_plan.py
#  PURPOSE : Tests for the calculation, using the example payloads.
#            Run from the project root with: pytest -v
# -----------------------------------------------------------------------------
#  TEST                                   CHECKS
#  -------------------------------------  -------------------------------------
#  payload3_matches_expected_response     same answer as response3.json
#  total_equals_load                      sum of all p is the load
#  power_is_multiple_of_0_1               every p is a multiple of 0.1
#  power_within_limits                    p is 0, or between pmin and pmax
#  all_plants_in_result                   no plant missing in the response
#  load_too_high_raises_error             impossible load gives an error
#  co2_added_to_gas_cost                  gas pays 0.3 x co2, the others don't
# =============================================================================
import json
import pytest

from app.models import ProductionPlanRequest
from app.services.production_plan import calculate_production_plan, calculate_cost_per_mwh, ProductionPlanError

example_payloads = 'example_payloads/payload3.json'
example_responses = 'example_payloads/response3.json'

def test_payload3_matches_expected_response():
    with open(example_payloads) as f:
        payload = json.load(f)
    
    with open(example_responses) as f:
        expected_response = json.load(f)

    request = ProductionPlanRequest(**payload)

    response = calculate_production_plan(request)

    for expected in expected_response:
        actual = next(plant for plant in response if plant.name == expected["name"])
        assert actual.p == pytest.approx(expected["p"]), f"{expected['name']}: expected {expected['p']}, got {actual.p}"


def test_total_equals_load():
    with open(example_payloads) as f:
        payload = json.load(f)

    request = ProductionPlanRequest(**payload)

    response = calculate_production_plan(request)

    total_power_output = sum(plant.p for plant in response)

    assert total_power_output == pytest.approx(request.load)


def test_power_is_multiple_of_0_1():
    with open(example_payloads) as f:
        payload = json.load(f)

    request = ProductionPlanRequest(**payload)

    response = calculate_production_plan(request)

    for plant in response:
        assert round(plant.p * 10) == pytest.approx(plant.p * 10), f"Power output {plant.p} is not a multiple of 0.1"


def test_power_within_limits():
    # Load the payload from JSON file
    with open(example_payloads) as f:
        payload = json.load(f)

    request = ProductionPlanRequest(**payload)

    response = calculate_production_plan(request)

    for plant in response:
        plant_info = next(p for p in request.powerplants if p.name == plant.name)
        assert plant.p == 0 or plant.p >= plant_info.pmin, f"Power output {plant.p} is below minimum {plant_info.pmin}"
        assert plant.p <= plant_info.pmax, f"Power output {plant.p} is above maximum {plant_info.pmax}"


def test_all_plants_in_result():
    with open(example_payloads) as f:
        payload = json.load(f)

    request = ProductionPlanRequest(**payload)

    response = calculate_production_plan(request)

    response_names = {plant.name for plant in response}
    request_names = {plant.name for plant in request.powerplants}

    assert response_names == request_names, "Not all plants from the request are in the response"


def test_load_too_high_raises_error():
    with open(example_payloads) as f:
        payload = json.load(f)

    payload["load"] = 100000

    request = ProductionPlanRequest(**payload)

    with pytest.raises(ProductionPlanError):
        calculate_production_plan(request)


def test_co2_added_to_gas_cost():
    with open(example_payloads) as f:
        payload = json.load(f)

    request = ProductionPlanRequest(**payload)
    plants = {plant.name: plant for plant in request.powerplants}

    # gas: 13.4 / 0.53 + 0.3 x 20 = 31.28
    gas_cost = calculate_cost_per_mwh(plants["gasfiredbig1"], request.fuels)
    assert gas_cost == pytest.approx(13.4 / 0.53 + 0.3 * 20)

    # turbojet: no CO2 in the challenge, only kerosine / efficiency
    turbojet_cost = calculate_cost_per_mwh(plants["tj1"], request.fuels)
    assert turbojet_cost == pytest.approx(50.8 / 0.3)

    # wind is free
    assert calculate_cost_per_mwh(plants["windpark1"], request.fuels) == 0