# Coding + testing workflow (driven from Jira)

This repo **is** the product (OPD-Vertex: backend, frontend, transcription/
summarization services, infra). Requirements arrive here as Jira tickets
(Epics / Stories / NFR Tasks, labelled `ai-drafted`), drafted and pushed into
Jira by a separate sibling repo, **`../ai-dev-orchestra/`** — the
ai-dev-orchestra orchestration pipeline (Gemini requirements drafting, Jira
push, visuals). You don't need to run anything in that sibling repo to
implement a ticket here; you only need this repo's own `.mcp.json` (already
present) and an authorized `/mcp` session to read/write Jira directly. If a
ticket's original source brief or backlog review is needed for extra context,
it lives in the sibling repo at `../ai-dev-orchestra/inputs/` or
`../ai-dev-orchestra/outputs/backlog-*.review.md`.

You read tickets via the Atlassian MCP server — do not ask the user to paste
ticket text manually if MCP access is available.

### Persistence architecture (decided during KAN-2 planning)

OPD-Vertex uses **polyglot persistence**: PostgreSQL for structured relational
data (patients, bookings, and similar entity/queue data), MongoDB for
unstructured data (transcripts, LLM-generated notes/summaries, and similar
free-form content). When planning a ticket, decide which store its data
belongs in using this split rather than defaulting to one database for
everything.

### Image/illustration assets (decided during UI-requirements planning)

Gemini's free tier grants **zero quota for image generation** — the sibling
orchestrator repo's `npm run visual -- <KEY> image` fails with a
`429 RESOURCE_EXHAUSTED` / `limit: 0` error unless billing is enabled, which
this project isn't doing. Since you're skipping billing: when a ticket needs
illustrations or a logo (e.g. KAN-27 doctor illustrations, KAN-28 logo +
favicon), do not attempt to generate images via Gemini. Instead, source free,
permissively-licensed illustration assets (unDraw, Storyset, or similar
MIT/CC0-licensed sources) for artwork, and build a simple geometric/text-based
logo (e.g. hand-authored SVG) rather than relying on AI-generated art. This
should happen naturally as part of implementing the relevant ticket — no
separate setup needed.

## When asked to implement a ticket (e.g. "implement PROJ-12")

Follow these three stages **in order**. Do not skip ahead — implementation code
must not be written until Stage 2's plan has been explicitly approved by the
human.

### Stage 1 — Brainstorming (understand, don't build)

1. **Fetch** the ticket via the Atlassian MCP (`/mcp` must be connected — run
   `claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp/authv2`
   then `/mcp` inside a session rooted in this repo, if not already done).
   Read its summary, description, acceptance criteria, and any linked
   Epic/NFR tickets for context. Check the sibling orchestrator repo's
   `inputs/`/`outputs/backlog-*.review.md` too if the ticket needs that
   original framing.
2. **Explain back** in plain English what you understood: the goal, the acceptance
   criteria, and how it fits the linked Epic/NFRs. This is a comprehension check,
   not a summary for its own sake.
3. **Ask.** If anything is ambiguous, underspecified, or the acceptance criteria
   can't be satisfied as written, stop and ask the user directly. Do not guess
   silently. Wait for the user's answer (or explicit go-ahead) before moving to
   Stage 2.

### Stage 2 — Planning (produce a reviewable plan, no code yet)

1. Enter Plan Mode (`EnterPlanMode`) before doing any exploratory-only-but-code-adjacent
   work.
2. Draft a plan covering: the acceptance criteria restated as a checklist, the
   files/modules affected, the implementation approach, and the test strategy
   (unit / functional / e2e as applicable per Stage 3 below).
3. **Persist the plan** to `outputs/<TICKET-KEY>.plan.md` (e.g.
   `outputs/PROJ-12.plan.md`, gitignored — a local, human-editable artifact,
   not committed) so the user can read and edit it directly, not just approve
   it in chat.
4. Call `ExitPlanMode` to present the plan for approval. The user may approve it,
   edit `outputs/<TICKET-KEY>.plan.md` directly, or ask for changes — re-plan and
   re-persist until approved.
5. Do not proceed to Stage 3 until the plan is approved.

### Stage 3 — Implementation (build exactly what was planned)

1. **Implement** the change by following `outputs/<TICKET-KEY>.plan.md`, not a
   fresh reading of the ticket. Stick to this repo's existing conventions (don't
   introduce new patterns/libraries the codebase doesn't already use unless the
   ticket calls for it). If reality diverges from the plan mid-implementation
   (e.g. a planned file doesn't exist, or an approach turns out unworkable), stop,
   update `outputs/<TICKET-KEY>.plan.md`, and confirm with the user rather than
   silently deviating.
2. **Test.** Write tests appropriate to the change:
   - **Unit tests** for new/changed logic in isolation.
   - **Functional/integration tests** for behavior that crosses module/API
     boundaries.
   - **E2E tests** when the ticket touches a user-facing flow.
   Use whatever test framework/runner this repo already has configured — check
   `package.json`/`pyproject.toml` (or equivalent) rather than assuming one.
3. **Verify.** Run the full test suite locally. Do not mark the ticket done or
   open a PR with failing tests. If something can't be verified locally (e.g.
   requires infra you don't have), say so explicitly instead of claiming success.
4. **Ship.** Open a Pull Request — never push directly to the main/default
   branch. The PR description should reference the Jira ticket key (e.g.
   `PROJ-12`) so it's traceable.
5. **Update Jira.** Move the ticket to "In Review" (or this project's equivalent
   status) and add a comment linking the PR. Leave the final merge decision to
   the human reviewer.

## No shortcuts for small tickets

- These three stages apply to every ticket, however small. A colour change
  still gets a brainstorm, an approved plan, and tests.
- Every ticket gets at least one new or updated test that proves its
  acceptance criteria. For a visual change, use a Vitest component test
  or a Playwright check of the computed style.

## Human checkpoints (do not bypass)

- Ambiguous acceptance criteria → ask, don't assume (Stage 1).
- Unapproved plan → do not write implementation code (Stage 2 must complete first).
- Failing tests → fix or report, don't paper over.
- Merge to main → always a human action, never automatic.
