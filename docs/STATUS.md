# Status

The pilot is built, as planned in `docs/PLAN.md`.

- `backend/`: UnderCover's records in SQLite, the read API, and the claim lifecycle with its payment and sign-off rules
- `agent/`: the UnderCover Agent, which decides claims from the policy wording through the API. Its instructions are in `backend/instructions.md`
- `dashboard/`: the claims queue with filter cards that count and show each group, each claim in full with the agent's steps and decision, sign-off, and the agent's instructions
- `e2e/`: tests of the queue, the instructions, a claim being worked and a sign-off. They call no model

## Run it

Put `OPENROUTER_API_KEY` in `.env`. Set `MODEL_NAME`, such as `openrouter/free`, to use another model.

| Command | What it does |
|---|---|
| `uv sync` and `npm install` | Install everything. Use Node 26 |
| `npm run dev` | Start the backend and the dashboard at http://localhost:5173 |
| `uv run -m agent` | Work every waiting claim in queue order. Needs the backend running |
| `uv run -m agent CLM-1001` | Work one claim. Also repeats a run that was interrupted |
| `uv run -m backend.reset` | Reset the database, so every claim is waiting again |
| `npm run check` | Run every check. Stop `npm run dev` first |

The database is `undercover.db`, or the path in `UNDERCOVER_DB`.

## Not yet

- The agent's decisions have not been scored against the handlers' decisions. One claim, CLM-1001, has been run live.
- No sign-in: anyone who can reach the backend can use any operation, including sign-off.
- No way to reject or send back a claim waiting for sign-off.
- The claims manual, real payments and messages to customers are outside the pilot.
