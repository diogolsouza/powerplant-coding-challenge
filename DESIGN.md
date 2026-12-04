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
1. **Cost per MWh** for each plant:
   - windturbine: 0
   - gasfired: gas price / efficiency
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

Choices I made:
- CO2 is not included in the cost. It was optional and I did Docker as the
  extra.
- Wind can be used partially when the load is small. The challenge says a
  wind turbine is on or off, but with the example payloads this never
  happens.
- The algorithm takes the first plan that works, cheapest plants first. It
  is right for the three example payloads, but it does not try every
  combination, so it is not always the cheapest plan possible.

## Tests
The tests check the rules from the challenge: same answer as
`response3.json`, total equals the load, every value is a multiple of 0.1,
plants stay inside pmin/pmax, no plant is missing, and an impossible load
gives an error.

## Docker
- `requirements.txt` is copied and installed before the code, so Docker can
  reuse that step and rebuilds are fast.
- uvicorn runs with `--host 0.0.0.0`, otherwise you can't reach it from
  outside the container.