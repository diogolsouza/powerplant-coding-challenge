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

## Run with Docker
Docker Desktop needs to be running. From the project root:

```
docker build -t powerplant-api .
docker run -p 8888:8888 powerplant-api
```

Then it works the same as above, on http://localhost:8888.

## Project structure

```
app/
├── main.py                  API, endpoint, logging and error handling
├── models.py                payload and response models, with the checks
└── services/
    └── production_plan.py   the calculation (merit order)
tests/
└── test_production_plan.py  tests for the calculation
example_payloads/            the challenge payloads + payload4 (all errors)
Dockerfile
requirements.txt
```

## How it works
For each plant I calculate how much it costs to make 1 MWh. Wind is free,
gas and kerosine are the fuel price divided by the efficiency. Then I sort
the plants, cheapest first, and fill the load in that order.

If a plant ends up running below its pmin, I raise it to pmin and take the
difference back from the cheaper plants before it.

Everything is calculated in tenths of MW as whole numbers, so every value
is a multiple of 0.1 and the total is always exactly the load.

More details on why I did things this way are in [DESIGN.md](DESIGN.md).

## The challenge
The original challenge text is in [CHALLENGE.md](CHALLENGE.md).