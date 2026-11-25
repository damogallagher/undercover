# Using agents in a coding interview

Check first that agents are allowed, and whether you may bring your own prompts.

## The two lines

Copy `DAMIEN.md` into an empty folder, start the agent there, and send:

```text
Follow DAMIEN.md. Stack: React + TypeScript, FastAPI, SQLite; pytest and vitest.
Problem: <paste it here, or "see PROBLEM.md">
```

For a long problem, save it exactly as given in `PROBLEM.md`.

This creates the setup files and stops. Then send these one at a time, reviewing in between:

```text
Plan the build in 3 phases.
```

```text
Implement the plan.
```

## If you can't bring the file

These two lines stand alone. The result will vary more than with `DAMIEN.md`.

```text
Stack: <stack>. Problem: <problem>. Write no code yet: create AGENTS.md and docs/ (SPEC.md with my problem verbatim, TECH_STACK.md, CODE_STANDARDS.md, STATUS.md, and PROCESS.md: plan then stop, implement phase by phase with tests, one check command, never weaken checks or push).
Then write docs/PLAN.md: decisions and ambiguities to review, a short design, and 3 phases (thin end-to-end slice first) with checkbox success criteria you can verify, including edge cases; then stop.
```

This version produces the plan in the same step.

## Optional: make it a slash command

```sh
mkdir -p ~/.claude/commands && cp -n DAMIEN.md ~/.claude/commands/kickoff.md && printf '\n## Inputs given\n\n$ARGUMENTS\n' >> ~/.claude/commands/kickoff.md
```

Run this once, from the folder that holds `DAMIEN.md`, and test the command before relying on it.

Then in a new Claude Code session:

```text
/kickoff Stack: <stack>
Problem: <problem>
```

## Where you show your skill

The documents are quick to generate. An interviewer can learn more from how you direct and check the work.

| When | What you do | Example of what to say |
|---|---|---|
| Before the prompt | Restate the problem and ask one or two questions | "Can this be paid twice if the request is retried?" |
| After setup | Pick the ambiguities that matter | "I'll assume a single user, and note it as a limitation." |
| Reviewing the plan | Change or cut something for a real reason | "We don't need authentication for this scope." |
| While it builds | Explain the design and the main rule | "The server enforces this, so a client can't bypass it." |
| After each phase | Run it, and read the diff and tests | "This test passes, but it misses the boundary value." |
| At the end | State limits and next steps | "With more time, I'd handle concurrent updates next." |

Only say what you have checked and understand. Don't change a plan just to be seen changing it.

## Useful follow-ups

```text
What are the three weakest points in this plan? Don't change anything yet.
```

```text
Which rules in the spec have no test for their failure or boundary case?
```

```text
Explain the request flow and the key design choice in five sentences, with file and line references.
```

```text
Review the diff for bugs and unnecessary code. Report first; don't edit.
```

## If time is short

| Time | Approach |
|---|---|
| Under 30 minutes | Use the two-line start, then ask for 2 phases |
| 30 to 60 minutes | Ask for 3 phases |
| Over 60 minutes | Ask for 3 or 4 phases, and keep 10 minutes for review |

These are starting points. If time runs low, stop after a working phase and explain what's left.

"Implement the plan" runs every phase without stopping. To review between them, send `Implement phase 1 only, then stop.`

## Practice before the day

1. Run the whole flow on a small problem, such as a URL shortener, with a timer.
2. Note how long setup, planning and building take.
3. Check that the agent loads `AGENTS.md` and obeys "never push or deploy". Your global instructions include a loop that pushes and deploys some kinds of work.
4. Have the stack's tools installed already.
5. Explain the finished code aloud without asking the agent.
