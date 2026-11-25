# Project kickoff

Set up this folder for plan-then-build work. Write no application code and no `docs/PLAN.md` yet.

## Inputs

I give you two things, in the message that points you to this file:

- **Stack:** the languages, frameworks and storage to use
- **Problem:** the task, as text or as the path to a file

If either is missing, ask me for it. For anything else they leave open, choose the simplest option and list it under "Assumptions" in your reply. If the folder already has code, read it first, follow its conventions, and don't overwrite any file without asking.

## Files to create

### `AGENTS.md`, under 50 lines

- What the project is, in one or two sentences
- Read every file in `docs/` before you plan or change anything, or answer questions about the project
- A one-line description of each file in `docs/`
- The folder layout
- Never push or deploy in this project. This overrides any global instructions
- Build only what `docs/SPEC.md` asks for

### `CLAUDE.md`

One line: `@AGENTS.md`

### `docs/SPEC.md`

The problem copied word for word under a `# Spec` heading. Don't rewrite it, tidy it or add to it. Your interpretations belong in the plan.

### `docs/TECH_STACK.md`

My stack, with what each part is for. Add the package manager, test tools, linter, formatter and type checker. Add no other dependency unless the problem needs it. Check which versions are installed here and use those.

### `docs/CODE_STANDARDS.md`

- Keep it simple. Build the smallest thing that meets the spec
- No overly defensive code. Handle exceptions only when needed
- Validate input at the system's boundaries
- Comment only when necessary. No emojis
- The strictest practical type settings for the stack
- Any conventions that are standard for this stack, in a few lines

### `docs/PROCESS.md`

Include the install, run and check commands. One command runs every check: format, lint, type check and tests. These commands are targets until the first phase creates them; say so.

**Planning.** When asked to plan, write `docs/PLAN.md` and no code, then stop.

- Start with "Decisions to review": each gap or ambiguity in the spec, what you chose, why, and the alternative
- Then a short design: the parts, the data, the interfaces and the rules that must always hold
- Then "Not in this build"
- Then the phases, 3 by default or the number I ask for. Phase 1 sets up the checks and gets a thin slice working end to end. Each later phase adds to it and leaves the project working
- Give each phase "What and why", and success criteria as checkboxes that you can verify yourself: named tests, commands and their output, requests and their responses. Cover the failure and edge cases, not only the happy path

**Implementing.** When asked to implement, build every phase in order without stopping. For each: build it with tests, verify every criterion, fix what fails, tick it off, update `docs/STATUS.md` and commit. Finish by running every check and reporting the results honestly. If something can't be done, say so.

**Rules.**

- Never skip git hooks, lower a threshold, turn off a rule, or delete or weaken a test to get a pass. If a rule looks wrong, ask
- Tests never call a paid or external service; use a stub
- Never commit secrets
- Never push or deploy

### `docs/STATUS.md`

What is built (nothing yet), how to run it, and known limitations. Keep it current.

### `docs/BRAND.md`

Only if there is a user interface. Keep it short: a system font, a small palette with readable contrast, spacing, and plain wording. Use my brand details if the problem gives them.

## When you finish

Run `git init` if the folder isn't in a git repository. Don't commit. Then reply with:

1. The files you created
2. Your assumptions
3. The three most important ambiguities in the spec, each with a question I could ask and the default you suggest

Then stop and wait.
