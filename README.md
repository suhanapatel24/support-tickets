# Support Tickets: CLI and API

A personal learning project (Weeks 1-3 of an AI engineering study plan) for a small support
team that wants to count tickets from a file, then manage them through an API.
All data is synthetic.

## Architecture

```
JSON file -> tickets/loader.py -> tickets/models.py -> tickets/cli.py (summary)
                                        |
                                   api/seed.py
                                        v
HTTP -> api/main.py (routes) -> api/service.py (rules) -> api/repository.py (SQL) -> SQLite
```

Two tables: `customers` (one) to `tickets` (many), joined in `api/repository.py`.

## Setup

Needs Python 3.13.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Command line

```bash
python -m tickets.cli data/tickets.json
```

```
Total tickets: 5

By status:
  closed: 1
  open: 3
  pending: 1
...
```

A missing, malformed or invalid file prints one `Error: ...` line and exits with code 1.

## API

```bash
python -m api.seed data/tickets.json
uvicorn api.main:create_app --factory
```

Interactive docs: http://127.0.0.1:8000/docs. The database is `tickets.db`
(set `TICKETS_DB` to change it).

| Endpoint | Does | Errors |
| --- | --- | --- |
| `POST /tickets` | Create | 422 |
| `GET /tickets?status=open&limit=50&offset=0` | List | 422 |
| `GET /tickets/{id}` | Detail | 404, 422 |
| `PATCH /tickets/{id}` | Change category, priority or status | 404, 409, 422 |
| `GET /health` | Health check | |

```bash
curl -X POST localhost:8000/tickets -H 'Content-Type: application/json' \
  -d '{"customer_name":"Eli","customer_email":"eli@example.com","subject":"Demo"}'
```

## Message triage (Week 3)

A local language model labels free-text messages. Method and measured results:
[triage/README.md](triage/README.md).

## Tests

```bash
pytest
```

The tests cover normal input, bad files, invalid payloads, missing records, the closed-ticket
rule, the customer join and data surviving an app restart. Each test uses a temporary database.

## Design choices

- `Ticket` is a class because it guarantees every instance is valid. `summarize` is a plain
  function because it holds no state.
- Plain `sqlite3` instead of an ORM, so the SQL and the JOIN stay visible.
- A closed ticket must be reopened before it changes (`409 Conflict`).
- An email identifies a customer. The first name stored for that email is kept.

## Limitations

- No authentication or rate limiting: run it locally only.
- SQLite allows one writer at a time; this is not built for load.
- No schema migrations. Latency and load were not measured.
- No recorded demo yet.
- Triage is not connected to the API.

## Sources

CS50 Python and CS50 SQL (Harvard), Pro Git, MDN HTTP overview, the FastAPI tutorial and the
pytest docs. The ticket domain, rules, layering and tests were written for this project,
with help from Claude Code.
