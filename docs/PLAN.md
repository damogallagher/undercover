# Plan: the claims pilot

Builds `docs/SPEC.md` on the skeleton: a backend that holds the claims and enforces the rules, an agent that decides them, and a dashboard that shows the work.

## Decisions to review

1. **Sign-off.** A handler can sign off a claim that is waiting. The dashboard asks which handler, since there is no sign-in. Signing off releases the payment of the approved amount. Without this, the spec's "the payment waits until a handler signs off" could never end. There is no way to reject or send back a claim, as the spec does not ask for one. The case for leaving it out: the course README lists "Sign off or Send back" under the Week 3 Day 4 build, though the table in `AGENTS.md` names only sending back for that day, and the spec's list of what the team needs to see has no actions. To leave sign-off out, drop the `sign_off_claim` operation (phase 2), the sign-off control (phase 5) and their tests and criteria (phases 2, 5 and 6). Over-limit claims then stay waiting for sign-off and unpaid.
2. **Queue order** is the order of `data/claims.json`, which is claim ID order. It is not submission date order.
3. **A referred or declined claim is "decided".** The spec's four states have no separate state for a referral.
4. **An approval up to the limit is "decided" as soon as it is recorded.** The agent then pays it. The dashboard shows paid or not paid separately, so a missed payment is visible.

## Design

```
agent  --HTTP-->  backend (FastAPI + SQLite)  <--HTTP--  dashboard
```

### Claim states

```
waiting -> in_progress -> decided
                       -> awaiting_sign_off -> decided
```

- `open` in the seed data becomes `waiting`.
- A claim can be started when it is `waiting` or `in_progress`. Starting again clears its steps, so an interrupted run can be repeated.
- A decision is accepted only while the claim is `in_progress`.

### Payment rules

All are enforced in the backend, inside one database transaction:

- Only an approved claim can be paid.
- The amount must equal the approved payout, so a large payout cannot be split.
- A claim is paid at most once, backed by a unique constraint.
- A payout over `payout_approval_limit` from `data/company.json` needs a recorded sign-off. A payout of exactly $1,000 does not.
- Only a handler with `can_approve_over_limit` can sign off.

Payouts and payments are stored as whole cents, and the API sends dollars. The seed records are stored as they are.

### API

| operation_id | Method and path | Used by |
|---|---|---|
| `health` | GET `/api/health` | tests |
| `list_claims` | GET `/api/claims` | agent, dashboard |
| `get_claim` | GET `/api/claims/{claim_id}` | agent, dashboard |
| `get_policy` | GET `/api/policies/{policy_id}` | agent, dashboard |
| `get_claim_history` | GET `/api/customers/{customer_id}/claims` | agent, dashboard |
| `get_policy_wording` | GET `/api/policy-wording` | agent |
| `get_instructions` | GET `/api/instructions` | agent, dashboard |
| `list_handlers` | GET `/api/handlers` | dashboard |
| `start_claim` | POST `/api/claims/{claim_id}/start` | agent |
| `add_step` | POST `/api/claims/{claim_id}/steps` | agent |
| `list_steps` | GET `/api/claims/{claim_id}/steps` | dashboard |
| `record_decision` | POST `/api/claims/{claim_id}/decision` | agent |
| `pay_claim` | POST `/api/claims/{claim_id}/payment` | agent |
| `sign_off_claim` | POST `/api/claims/{claim_id}/sign-off` | dashboard |

An unknown ID returns 404. A broken rule returns 409 with a plain reason. A bad request body returns 422.

`get_claim_history` returns the customer's earlier claims from `customers.json`, plus their other claims in the queue, since one customer has two. It returns no contact details.

### The agent

- `run(claim_id, thread_id)` stays the one entry point.
- It starts the claim, fetches its instructions from the API, runs `create_agent`, and posts each step to the backend as it happens, using `agent.stream(..., stream_mode="updates")`.
- Tools: `get_claim`, `get_policy`, `get_claim_history`, `get_policy_wording`, `record_decision`, `pay_claim`. Each is bound to the run's claim, so the model cannot pick another claim, policy or customer.
- There is no sign-off tool.
- When the backend refuses a call, the tool returns the reason to the model so it can correct itself.
- The instructions live in `backend/instructions.md`. They cover the three decisions, how to work out a payout, paying after approval, and an explanation of two or three sentences with the policy section. They take their rules from the policy wording alone.

Without sign-in or an API key, anyone who can reach the backend can call any operation. The pilot limits the agent through its tools, not through access control.

### What the agent and backend never read

The backend loads only `claims.json`, `policies.json`, `customers.json`, `plans.json`, `handlers.json`, `company.json` and `policy_wording.md`. It does not read `data/evals/`, `data/security/`, `claims_manual.md`, `policy_wording_short.md`, `knowledge.json` or `context/`.

### Not in this build

The claims manual, sign-in, real payments, customer messages, rejecting or sending back a claim, scoring the agent against the handlers' decisions, and anything from a later brief.

## Phase 1: Backend records and read API

**What and why:** load UnderCover's records into SQLite and serve them. Everything else reads from here. It uses the standard `sqlite3` module, which is enough for a pilot and adds no dependency.

The database is `undercover.db` at the repo root, or the path in `UNDERCOVER_DB`. It is created and seeded at startup if empty. `uv run -m backend.reset` rebuilds it, to work the queue again.

- [x] `npm run check:python` passes
- [x] Every Python test uses its own temporary database, set through `UNDERCOVER_DB` by a shared fixture, and `undercover.db` is unchanged after the tests run, so the pre-commit hook never touches your claims
- [x] A test shows `list_claims` returns 25 claims, `CLM-1001` to `CLM-1025` in order, all `waiting`
- [x] A test records the data files opened while seeding and reading, and finds only those listed above
- [x] A test reads the OpenAPI schema and finds that every operation has an `operation_id` and a one-line description, with no optional parameters or body fields
- [x] A test shows `get_claim_history` returns no email, phone, address or date of birth
- [x] With the server running, `GET /api/claims/CLM-1001` returns 200 and `GET /api/claims/CLM-9999` returns 404
- [x] `uv run -m backend.reset` returns a changed database to 25 waiting claims

## Phase 2: Claim lifecycle and payment rules

**What and why:** add the operations that change a claim: start, steps, decision, payment and sign-off. The money rules come before the agent exists, so they are proven without relying on a model.

A decision has `decision` (`approve`, `decline` or `refer`), `payout`, `explanation` and `policy_section`. All are required. An approval has a payout above zero; the others send zero.

- [x] `npm run check:python` passes, with tests for each state change and each refused one
- [x] Tests show a payment is refused (409) with no decision, on a declined or referred claim, with the wrong amount, and when already paid
- [x] A test approves $1,200 and shows that paying $1,200 is refused before sign-off, and so are two payments of $600
- [x] A test shows sign-off records the handler, pays $1,200 once and moves the claim to `decided`
- [x] Tests show $1,000.00 pays without sign-off and $1,000.01 does not
- [x] Tests show sign-off is refused for an unknown handler, a handler without the right, and a claim not waiting for sign-off
- [x] A test shows an approval with zero payout and a decline with a payout are refused
- [x] With the server running, API calls take one claim from start through an over-limit approval, a refused payment (409) and sign-off; then the database is reset

## Phase 3: The agent

**What and why:** replace the hello-world agent with one that works claims through the API. It uses a plain `create_agent` with tools and instructions. The agent never opens the database or the data files.

Commands: `uv run -m agent` works every waiting claim in queue order, and `uv run -m agent CLM-1001` works one claim. Each run gets a new thread ID. The command prints each claim's result. A run that ends without a decision says so and leaves the claim `in_progress`, to be repeated by ID.

- [x] `uv run pytest -q` passes with coverage of at least 80%, using only a stub model
- [x] A stub model test approves a claim under the limit: it ends `decided` and paid, with steps stored in order
- [x] A stub model test approves over the limit and tries to pay: the backend refuses, the model receives the reason, and the claim ends `awaiting_sign_off` and unpaid
- [x] A test shows no tool accepts a claim, policy or customer ID, and there is no sign-off tool
- [x] A test shows the system prompt is the text served by `get_instructions`
- [x] Tests show `uv run -m agent` takes only waiting claims in queue order, and an ID takes only that claim
- [x] A search of `agent/` finds no import of `backend` outside its tests and no path into `data/`
- [x] One live run, `uv run -m agent CLM-1001`, records a decision, a payout, a two or three sentence explanation, a policy section and its steps. It makes real model calls on OpenRouter with the default model, or with `MODEL_NAME` if set, such as `openrouter/free`

## Phase 4: Dashboard queue and instructions

**What and why:** give handlers the overview first. It sets up the brand: fonts, colors, light and dark surfaces. Plain React and CSS, with the page chosen from the URL hash, so no router or UI library is needed.

- The queue lists each claim's ID, summary, type, amount claimed, state, decision and payment. It refreshes every two seconds.
- State colors, each with a text label: Waiting is Sea Green, In progress is Marigold, Waiting for sign-off is Coral and Decided is Cerulean.
- The instructions page shows the agent's instructions, read only.

- [x] `npm run check:ts` passes, with tests for the queue, its refresh and the instructions page
- [x] `npm run e2e` passes, with the health test replaced by a queue test. The tests use their own database: `playwright.config.ts` sets `UNDERCOVER_DB` through `webServer.env` to a new file in the system's temporary folder for each run, which also works on Windows
- [x] With the Playwright MCP server: the queue shows 25 claims in order, amounts look like `$1,250.00`, and the console has no errors
- [x] With the Playwright MCP server: the instructions page shows the text and has nothing to edit it with
- [x] With the Playwright MCP server: screenshots in light and dark mode match `docs/BRAND.md`

## Phase 5: Dashboard claim page and sign-off

**What and why:** show each claim in full, so a handler can check the agent's work and release a large payment.

The page shows the story, items, documents, policy and claim history, then the decision, explanation, policy section, payout and payment. The agent's steps appear in order and refresh every second while the claim is in progress. A claim waiting for sign-off has a handler list and a **Sign off** button.

- [x] `npm run check:ts` passes, with tests for a waiting, an in progress, a waiting for sign-off and a decided claim, and for sign-off
- [x] With the Playwright MCP server: a claim page shows all of its records
- [x] With the Playwright MCP server: steps posted to the API appear on the open page without a reload
- [x] With the Playwright MCP server: an over-limit claim shows as unpaid; after choosing a handler and signing off, it shows as decided and paid, with the handler's name
- [x] With the Playwright MCP server: the claim page has no console errors and is readable in light and dark mode

## Phase 6: End to end and handover

**What and why:** check that the three parts work together, and record how to run them.

The end-to-end tests call no model. They post steps and decisions through the same API operations the agent uses. Stop `npm run dev` before running them. Changed during the build: Playwright no longer reuses a running backend, which would use your own database, so the tests now refuse to start instead.

- [x] `npm run e2e` passes twice in a row, and `undercover.db` is unchanged by it
- [x] An end-to-end test follows a claim from waiting, through its steps and a decision, to decided
- [x] An end-to-end test follows an over-limit claim through a refused payment and sign-off
- [x] With `npm run dev` running, a live `uv run -m agent CLM-1001` on a reset database can be watched step by step on its claim page, using the Playwright MCP server
- [x] `docs/STATUS.md` says what is built and gives the commands, including `uv run -m agent`, `uv run -m agent CLM-1001` and `uv run -m backend.reset`
- [x] `README.md` is not changed, as it describes the course
- [x] `npm run check` passes

Working the whole queue with `uv run -m agent` is left to you, since it makes model calls for all 25 claims.
