# Design notes

Here I explain the main choices I made and why.

## Framework: FastAPI
The challenge lets you use any Python framework. I went with FastAPI because:
- Pydantic checks the payload for me, and bad input gets a 422 without
  extra code.
- The payload has keys like `gas(euro/MWh)`. With Pydantic aliases they
  become normal fields like `fuels.gas`.
- `/docs` comes for free, so you can try the API in the browser.
- Type hints everywhere make the code easy to read.

Flask would need more work for the validation. Django was too much for one
endpoint.

## Structure
- `main.py` only does HTTP: the endpoint, logging and errors.
- `production_plan.py` does the calculation and doesn't import FastAPI. So
  I can test it alone, without the API.
- `models.py` has the data shape and the rules for the payload.

## Validation
The rules are in the models, so bad data never gets to the calculation:
- prices can't be negative, wind is between 0 and 100 (it is a %)
- efficiency is more than 0 (I divide by it) and at most 1
- pmin and pmax can't be negative, and pmin can't be more than pmax
- type is only gasfired, turbojet or windturbine
- load must be more than 0. I decided 0 is not a valid request, there is
  nothing to plan.
- at least one powerplant

All errors come back together, so the caller can fix everything at once.

## Errors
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

## Algorithm
TODO: write this after the algorithm is done.
- how the cost per MWh is calculated (and if CO2 is included)
- merit order: cheapest first
- how Pmin is handled
- rounding to 0.1 MW

## Tests
I wrote the tests before the algorithm. They check the rules from the
challenge: same answer as `response3.json`, total equals the load, every
value is a multiple of 0.1, plants stay inside pmin/pmax, no plant is
missing, and an impossible load gives an error.

## Docker
- `requirements.txt` is copied and installed before the code, so Docker can
  reuse that step and rebuilds are fast.
- uvicorn runs with `--host 0.0.0.0`, otherwise you can't reach it from
  outside the container.

## Limits and what I would do with more time
- TODO: limits of the algorithm (after it is done).
- Validation errors show the plant by its position (`powerplants -> 2`), not
  by its name. The name could be added from the raw body.
- pytest and httpx are in the Docker image too. A separate
  `requirements-dev.txt` would make it smaller.
- The container runs as root. A non-root user would be safer.