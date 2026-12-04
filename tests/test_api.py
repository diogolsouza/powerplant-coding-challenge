# =============================================================================
#  MODULE  : test_api.py
#  PURPOSE : Tests for the API itself, mainly the 3 error layers in main.py.
#            Uses FastAPI's TestClient, so no server needs to be running.
# -----------------------------------------------------------------------------
#  TEST                                   CHECKS
#  -------------------------------------  -------------------------------------
#  valid_payload_returns_200              payload3 gives response3.json
#  invalid_payload_returns_422            layer 1, with where the error is
#  all_payload_errors_returned_at_once    payload4 gives every error together
#  impossible_load_returns_400            layer 2, with the reason
#  unexpected_error_returns_500           layer 3, generic message, full
#                                         stack trace in the log
# =============================================================================
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app

PAYLOAD3_PATH = "example_payloads/payload3.json"
PAYLOAD4_PATH = "example_payloads/payload4.json"
RESPONSE3_PATH = "example_payloads/response3.json"

# raise_server_exceptions=False so a bug comes back as a 500 response,
# like a real client would get, instead of crashing the test
client = TestClient(app, raise_server_exceptions=False)


def load_json(path):
    with open(path) as f:
        return json.load(f)


def test_valid_payload_returns_200():
    response = client.post("/productionplan", json=load_json(PAYLOAD3_PATH))

    assert response.status_code == 200

    result = {plant["name"]: plant["p"] for plant in response.json()}
    for expected in load_json(RESPONSE3_PATH):
        assert result[expected["name"]] == pytest.approx(expected["p"])


def test_invalid_payload_returns_422():
    payload = load_json(PAYLOAD3_PATH)
    payload["powerplants"][0]["type"] = "nuclear"

    response = client.post("/productionplan", json=payload)

    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "Invalid payload"
    assert len(body["details"]) == 1
    assert "powerplants -> 0 -> type" in body["details"][0]


def test_all_payload_errors_returned_at_once():
    response = client.post("/productionplan", json=load_json(PAYLOAD4_PATH))

    assert response.status_code == 422
    assert len(response.json()["details"]) == 18


def test_impossible_load_returns_400():
    payload = load_json(PAYLOAD3_PATH)
    payload["load"] = 100000

    response = client.post("/productionplan", json=payload)

    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "Production plan error"
    assert body["details"] == ["Load bigger than all plants together"]


def test_unexpected_error_returns_500(monkeypatch, caplog):
    # replace the calculation with one that crashes, to simulate a bug
    def broken_calculation(request):
        raise RuntimeError("something broke inside")

    monkeypatch.setattr("app.main.calculate_production_plan", broken_calculation)

    response = client.post("/productionplan", json=load_json(PAYLOAD3_PATH))

    assert response.status_code == 500
    body = response.json()
    # the client gets a generic message, nothing from inside
    assert "something broke inside" not in json.dumps(body)

    # but the log has the real error, with the stack trace
    assert "something broke inside" in caplog.text
    assert "Traceback" in caplog.text
