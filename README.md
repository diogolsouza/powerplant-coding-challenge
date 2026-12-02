# Powerplant Production Plan API

This is my solution to the powerplant coding challenge. Given a load and a
set of powerplants, the API works out how much power each plant should
produce so the total matches the load at the lowest cost.

## What you'll need
- Python 3.10 or higher
- Docker, if you'd rather run it in a container (optional)

## Getting started
First, create a virtual environment and install the dependencies:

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

## Running the API
Start the server with:

<command>

The API runs on http://localhost:8888. To try it out in your browser,
open http://localhost:8888/docs, where you can send requests directly.

## Using it
Send a POST request to `/productionplan` with a payload like the ones in
`example_payloads/`. For example:

<example request>

You'll get back a list with how much power each plant should produce:

<example response>

## Running the tests

<command>

## Running with Docker

<build and run commands>

## How the project is organized

<small tree, one line per file>

## How it works
<Two or three sentences about your approach, in your own words.>

If you'd like more detail on the design choices, the algorithm and how
errors are handled, have a look at [DESIGN.md](DESIGN.md).

## The challenge
The original challenge description is in [CHALLENGE.md](CHALLENGE.md).