# Powerplant Production Plan API

My solution for the powerplant coding challenge. You send a load and a list
of powerplants, and the API tells you how much each plant should produce so
the total matches the load, using the cheapest plants first.

## What you need
- Python 3.10 or higher
- Docker, only if you want to run it in a container

## Setup
Create a virtual environment and install the dependencies.

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If PowerShell blocks the activate script, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Run the API
From the project root, with the venv active:

```
uvicorn app.main:app --port 8888
```

The API is now on http://localhost:8888. The easiest way to try it is
http://localhost:8888/docs, you can send requests from there.

## Use it
Send a POST to `/productionplan` with one of the payloads from
`example_payloads/` in the body.

**Linux / macOS:**

```bash
curl -X POST http://localhost:8888/productionplan \
  -H "Content-Type: application/json" \
  -d @example_payloads/payload3.json
```

**Windows (PowerShell):**

```powershell
$body = Get-Content example_payloads/payload3.json -Raw
Invoke-RestMethod -Uri http://localhost:8888/productionplan -Method Post -Body $body -ContentType "application/json"
```

You get back how much each plant produces (p, in MW):

```json
[
  {"name": "windpark1", "p": 90.0},
  {"name": "windpark2", "p": 21.6},
  {"name": "gasfiredbig1", "p": 460.0},
  {"name": "gasfiredbig2", "p": 338.4},
  {"name": "gasfiredsomewhatsmaller", "p": 0.0},
  {"name": "tj1", "p": 0.0}
]
```

If something is wrong with the payload you get an error like this:

```json
{
  "error": "Invalid payload",
  "details": ["body -> powerplants -> 0 -> type: Input should be 'gasfired', 'turbojet' or 'windturbine'"]
}
```

`example_payloads/payload4.json` has an error in every field, if you want
to see all of them at once.

## Run the tests
From the project root, with the venv active:

```
pytest -v
```

The tests check the rules from the challenge: same answer as
`response3.json`, total equals the load, every value is a multiple of 0.1,
plants stay inside pmin/pmax, no plant is missing, an impossible load
gives an error, and CO2 is added to the gas cost.

The API tests check the 3 error responses: 422 for a bad payload (with all
the errors at once), 400 when the load can't be met, and 500 for a bug,
where the client gets a generic message and the full error goes to the log.

## Run with Docker
Docker Desktop needs to be running. From the project root:

```
docker build -t powerplant-api .
docker run -p 8888:8888 powerplant-api
```

Then it works the same as above, on http://localhost:8888.

- `requirements.txt` is copied and installed before the code, so Docker can
  reuse that step and rebuilds are fast.
- uvicorn runs with `--host 0.0.0.0`, otherwise you can't reach it from
  outside the container.

## Project structure

```
app/
├── main.py                  API, endpoint, logging and error handling
├── models.py                payload and response models, with the checks
└── services/
    └── production_plan.py   the calculation (merit order)
tests/
├── test_production_plan.py  tests for the calculation
└── test_api.py              tests for the API and the error handling
example_payloads/            the challenge payloads + payload4 (all errors)
Dockerfile
requirements.txt
```

- `main.py` only does HTTP: the endpoint, logging and errors.
- `production_plan.py` does the calculation and doesn't import FastAPI. So
  I can test it alone, without the API.
- `models.py` has the data shape and the rules for the payload.

## How it works
1. **Cost per MWh** for each plant:
   - windturbine: 0
   - gasfired: gas price / efficiency + 0.3 x co2 price
   - turbojet: kerosine price / efficiency
2. **Merit order:** sort the plants by that cost, cheapest first.
3. **Fill the load:** each plant gives as much as it can (pmax, or for wind
   pmax x wind / 100) until the load is covered.
4. **Pmin:** a plant is either off (0) or produces at least its pmin. If the
   fill left a plant between 0 and its pmin, I raise it to pmin and take the
   difference back from the cheaper plants before it, never below their own
   pmin.

   Example, payload2 (no wind, load 480): the fill gives gasfiredbig1 460
   and gasfiredbig2 only 20, below its pmin of 100. So gasfiredbig1 gives
   back 80 and the result is 380 + 100 = 480.
5. **Error:** if the load can't be met (too high, or the pmin can't be
   fitted), it raises an error and the API returns 400.

I work in tenths of MW as integers (910 becomes 9100) and only divide by 10
at the end. With floats, things like 0.1 + 0.2 don't give exactly 0.3, and
the total could be a tiny bit off.

## Assumptions
- CO2 is added only for gas-fired plants (0.3 ton per MWh), because the
  challenge only mentions gas-fired plants. The turbojet only pays kerosine.
- Wind can be used partially when the load is small. The challenge says a
  wind turbine is on or off, but with the example payloads this never
  happens.
- A load of 0 is not valid. I decided there is nothing to plan.
- A valid payload with a load that can't be met returns 400.
- The algorithm takes the first plan that works, cheapest plants first. It
  is right for the three example payloads, but it does not try every
  combination, so it is not always the cheapest plan possible.

## Design choices

### Framework: FastAPI
The challenge lets you use any Python framework. I went with FastAPI because:
- Pydantic checks the payload for me, and bad input gets a 422 without
  extra code.
- The payload has keys like `gas(euro/MWh)`. With Pydantic aliases they
  become normal fields like `fuels.gas`.
- `/docs` comes for free, so you can try the API in the browser.
- Type hints everywhere make the code easy to read.

Flask would need more work for the validation. Django was too much for one
endpoint.

### Validation
The rules are in the models, so bad data never gets to the calculation:
- prices can't be negative, wind is between 0 and 100 (it is a %)
- efficiency is more than 0 (I divide by it) and at most 1
- pmin and pmax can't be negative, and pmin can't be more than pmax
- type is only gasfired, turbojet or windturbine
- load must be more than 0
- at least one powerplant

All errors come back together, so the caller can fix everything at once.

### Errors
Three layers, all with the same simple format: `{"error": ..., "details": [...]}`

| Layer | Status | Log level | When |
|-------|--------|-----------|------|
| 1 | 422 | WARNING | the payload breaks a rule |
| 2 | 400 | WARNING | the payload is ok, but no plan is possible |
| 3 | 500 | ERROR | anything else, a bug |

- 400 for layer 2 because the payload itself is fine, it is the request
  that can't be done.
- The 500 only sends a generic message. The full stack trace goes to the
  log, not to the client.
- In the 500 handler I log with `exc_info=exc` and not `True`. FastAPI calls
  the handler after the error was already caught, so with `True` the stack
  trace comes out empty. I found this while testing.

## The challenge
The original challenge text is in [CHALLENGE.md](CHALLENGE.md).
