# Status

Building the pilot, as planned in `docs/PLAN.md`.

- `backend/`: UnderCover's records in SQLite, the read API, and the claim lifecycle with its payment and sign-off rules. `uv run -m backend.reset` rebuilds the database.
- `agent/`: the UnderCover Agent. `uv run -m agent` works every waiting claim in queue order, and `uv run -m agent CLM-1001` works one claim. It needs the backend running.
- `dashboard/`: the claims queue, each claim in full with the agent's steps and decision, sign-off, and the agent's instructions. `npm run dev` starts it with the backend.
- `e2e/`: tests of those two pages
