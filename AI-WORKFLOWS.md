# AI Task Workflows — Step-by-Step Playbook

A canonical, drift-proof reference for **how each task is executed** in this scaffold. Every common flow — build an API suite, write functional tests from a ticket, an E2E journey, debug a failure, and more — is laid out as an explicit step sequence so you (and the agent) follow the **same path every time**.

> **How to read this.** Each step cites its owning skill and phase (e.g. `api-testing · step 5`). This file is the **map**; the `.claude/skills/**` skills (generated into `.agents/skills/` for Codex, Cursor and Copilot) remain the **authoritative source of the deep rules**. If this map and a skill ever disagree, the skill wins — and that's a bug to fix here. `{area}` is a placeholder (e.g. `front-office`); always resolve it with `ls` first, never guess.

---

## Contents

- [The Universal Spine (every task)](#the-universal-spine-every-task)
- [The Confidence Gate](#the-confidence-gate)
- [Reply Markers](#reply-markers)
- [The Review Loop](#the-review-loop)
- [Routing — intent → first skill](#routing--intent--first-skill)
- [Flow 1 — API test suite for a controller / resource group](#flow-1--api-test-suite-for-a-controller--resource-group)
- [Flow 2 — Functional tests from a ticket](#flow-2--functional-tests-from-a-ticket)
- [Flow 3 — E2E test suite](#flow-3--e2e-test-suite)
- [Flow 4 — Debug a failing or flaky test](#flow-4--debug-a-failing-or-flaky-test)
- [Flow 5 — Page object (with exploration)](#flow-5--page-object-with-exploration)
- [Flow 6 — Zod schema for an endpoint](#flow-6--zod-schema-for-an-endpoint)
- [Flow 7 — Data factory & static data](#flow-7--data-factory--static-data)
- [Flow 8 — Fixture (page object & helper)](#flow-8--fixture-page-object--helper)
- [Flow 9 — Refactor an enum value / static data](#flow-9--refactor-an-enum-value--static-data)
- [Flow 10 — Add an enum / endpoint / message](#flow-10--add-an-enum--endpoint--message)
- [Flow 11 — Add an env var / config value](#flow-11--add-an-env-var--config-value)
- [Flow 12 — Add a helper / reusable component](#flow-12--add-a-helper--reusable-component)
- [Anti-Drift Guardrails](#anti-drift-guardrails)
- [Command Cheat-Sheet](#command-cheat-sheet)

---

## The Universal Spine (every task)

Every non-trivial task runs through these 8 phases in order. Owned by `ai-native-workflow`.

| #   | Phase             | What happens                                                                                                                                                                      | Gate                                                                                               |
| --- | ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| 1   | Classify intent   | Map the request to an intent class (codegen / edit / refactor / debug / explore).                                                                                                 | —                                                                                                  |
| 2   | Route             | Pick the first skill from the routing table. Prompt-template ask → `common-tasks`.                                                                                                | —                                                                                                  |
| 3   | Explore           | Gather evidence (OpenAPI, `playwright-cli`, `ls`). **Missing primary input → ASK.**                                                                                               | Do not advance with critical gaps.                                                                 |
| 4   | Plan + Confidence | Emit the proposal block (scope, trade-offs, confidence 1-10, rationale, unknowns).                                                                                                | Gated on confidence — see [The Confidence Gate](#the-confidence-gate).                             |
| 5   | Human gate        | Wait for approve / modify / reject. Reject → back to P3 with the stated gap.                                                                                                      | No code before approval.                                                                           |
| 6   | Apply             | Make the edits per the leaf skill's rules; re-check every loaded Critical block.                                                                                                  | —                                                                                                  |
| 7   | Verify            | Lint + run the affected tests. Red → load `debugging`.                                                                                                                            | Never suppress failures or bump timeouts.                                                          |
| 8   | Review + report   | A fresh-context reviewer checks the uncommitted change; fix or dispute each finding. Then list files changed, lint and test status, the review ledger. **Ask before committing.** | Clean verdict, 3 rounds at most — see [The Review Loop](#the-review-loop). Commit only on request. |

**Trivial work** (one-line fix, typo, single import; never a changed rule) may use Direct Mode — but still verify the user's premise (the defect actually exists) before editing.

### The Confidence Gate

Phase 4's proposal **must** carry a 1-10 confidence — the number gates whether the plan may be emitted at all. The thresholds and their required actions live in **one canonical place**: `ai-native-workflow` → "Procedure", step 4. Read them there; this document links to them rather than restating them.

**Unattended runs.** A run with nobody to answer (CI, a script, `claude -p`) still stops at the proposal, unless it is told that no human will answer: in the prompt, or with `AGENTIC_NO_HUMAN=1` in the environment. Told so, the agent may pass its own gate only at confidence 8 or more with no unknowns; it says so in the report, still runs the review and never commits. The agent never infers this from how the session looks. The rule lives in `conversation-contract.md` of `ai-native-workflow`, "Human-gate outcomes".

**Proposal block format:**

```
## 📋 Proposal
- Scope: <files + what changes>
- Trade-offs: <if any>
- Confidence: <1-10> (<low|medium|high>)
- Rationale: <one line per +/- factor>
- Unknowns: <list or "none">
```

### Reply Markers

The 📋 is a reply marker. Each block of an agent's chat reply (question, proposal, gate, refusal, note, verify result, review ledger, final report) leads with one, so you find it at a glance. The legend lives in **one place**, the "Reply markers" section of `conversation-contract.md`, for [Claude Code](.claude/skills/ai-native-workflow/references/conversation-contract.md#reply-markers) or [other agents](.agents/skills/ai-native-workflow/references/conversation-contract.md#reply-markers), depending on which skill tree is installed. The Reply line of `AGENTS.md` carries the one-line form, so every agent has it without loading the skill, a direct-mode reply included. A terse output style (a caveman-like plugin) shapes the prose, never the markers or the block fields; the contract's "What counts as approval" section says which answers approve an edit.

### The Review Loop

Phase 8 hands the uncommitted change to a reviewer that never saw the author's session: the `change-reviewer` subagent in Claude Code, a second session you start in any other harness. The author sends a facts-only brief (task, approved scope, changed files, pre-existing changes, verify evidence, known deviations), answers every finding as fixed, disputed with evidence or deferred, and repeats until the verdict is clean, three rounds at most. A fix outside the approved scope, a standing dispute, a blocking finding still open after round 3 or a change to the reviewer's own rules (`AGENTS.md` included) comes to you. An edit made after the final verdict is verified again and listed in the ledger as not re-reviewed. The reviewer never edits, never runs tests and never touches git state; when a spec changed it looks in `test-results/.last-run.json` for a contradiction of the reported test result. Direct-mode work is not reviewed.

You can ask for the same review of uncommitted work at any time. A session that wrote any of it hands it off the same way and never reviews its own work; a session that wrote none of it is a fresh context already, so it reviews directly (through the subagent in Claude Code).

The author's side lives in `review-loop.md` of `ai-native-workflow`, for [Claude Code](.claude/skills/ai-native-workflow/references/review-loop.md) or [other agents](.agents/skills/ai-native-workflow/references/review-loop.md); the reviewer's side in `working-tree-mode.md` of `pr-reviewer`, for [Claude Code](.claude/skills/pr-reviewer/references/working-tree-mode.md) or [other agents](.agents/skills/pr-reviewer/references/working-tree-mode.md), depending on which skill tree is installed.

### Routing — intent → first skill

| You want to…                                  | First skill             | Then chains to                                            |
| --------------------------------------------- | ----------------------- | --------------------------------------------------------- |
| Add tests for `POST /api/...`                 | `api-testing`           | `data-strategy`, `enums`, `type-safety`, `debugging`      |
| Add a page object for X                       | `page-objects`          | `selectors`, `playwright-cli`, `enums`, `fixtures`        |
| "Generate a prompt for…" / "How do I add Y?"  | `common-tasks`          | the matching specialized skill                            |
| Test failing / flaky                          | `debugging`             | `api-testing`, `selectors`, `fixtures`, `refactor-values` |
| Rename an enum / change a static value        | `refactor-values`       | `enums` or `data-strategy` → `debugging`                  |
| Create a factory for X                        | `data-strategy`         | `type-safety`, `api-testing`                              |
| Wire a setup helper / helper fixture          | `helpers` or `fixtures` | `api-testing` · step 7                                    |
| Add an env var / config / utility URL         | `config`                | `enums`, `type-safety`                                    |
| Add an enum / endpoint / message              | `enums`                 | `playwright-cli` for live-text verification               |
| Refactor a Zod schema / convert `any` → typed | `type-safety`           | `api-testing`                                             |
| Add a spec file / tagging / structure Q       | `test-standards`        | `data-strategy`, `api-testing`, `page-objects`            |

---

## Flow 1 — API test suite for a controller / resource group

**Use when:** building full coverage for one resource group with multiple endpoints and methods (e.g. `GET/POST /products`, `GET/PUT/DELETE /products/:id`).
**Chain:** `api-testing` → `type-safety` · `data-strategy` · `enums` · `test-standards` · `debugging`

| Step | Action                                                                                                                                                                                                                                                                                               | Skill · Phase                                      | Gate / Output                                                                             |
| ---- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| 1    | Classify → route to `api-testing`.                                                                                                                                                                                                                                                                   | `ai-native` · P1–P2                                | —                                                                                         |
| 2    | **Source the contract.** OpenAPI / Swagger is the source of truth. No docs? ASK; live request only once the human confirms none exists, flagged.                                                                                                                                                     | `api-testing` · step 1                             | No contract & can't obtain → **ASK** (below the [Confidence Gate](#the-confidence-gate)). |
| 3    | **Build the coverage plan**: list every endpoint × method × status code from the spec; state the test for each and mark any row the human cut. **Present before coding.**                                                                                                                            | `api-testing` · step 5                             | Human approves the plan.                                                                  |
| 4    | Define one `z.strictObject()` schema per response; spell out the envelope; infer types. Repeated envelope (3+) → `_envelope.ts`.                                                                                                                                                                     | `api-testing` · step 2 · `type-safety` · steps 2–3 | Schemas mirror the documented contract 1:1.                                               |
| 5    | Endpoint paths → `enums/{area}/*` (`ApiEndpoints.*`); URLs / tokens → `process.env.*`. Never hardcode.                                                                                                                                                                                               | `api-testing` · Critical · `enums`                 | —                                                                                         |
| 6    | Happy-path payloads from Faker factories; negative inputs from the three tiers.                                                                                                                                                                                                                      | `data-strategy` · steps 2–3                        | —                                                                                         |
| 7    | Write tests with the **`apiRequest` fixture**; one `test.describe` per method + path; `beforeAll`/`afterAll` for shared resources.                                                                                                                                                                   | `api-testing` · step 4                             | —                                                                                         |
| 8    | Each response: `expect(SchemaName.parse(body)).toBeTruthy();`. Multi-call tests → each call in its own `test.step`.                                                                                                                                                                                  | `api-testing` · Critical                           | —                                                                                         |
| 9    | **Cover the full status matrix** per endpoint: 200/201, 400/422, 401, 403, 404, 405, 409, 204 (the demo API's codes; yours come from your contract) — plus every code the spec lists; a row the human cut is a `// SCOPE` line, a row the spec leaves out is captured live and marked `// OBSERVED`. | `api-testing` · step 5                             | Every status code has a test or a `// SCOPE` line.                                        |
| 10   | **Per-field negative coverage**: empty body, each required field omitted, each field with invalid types (`for...of` over `INVALID_*`). Fuzz path params (mandatory). A row leaves only through a human-set `// SCOPE` line.                                                                          | `api-testing` · step 6                             | No empty-body-only 400s.                                                                  |
| 11   | Behavior ≠ spec? Write the test as the spec says, `test.skip` it + `// FIXME: <ticket-url>`; no ticket yet: `// FIXME: pending <bug>` (lint passes, commit blocks). **Never loosen the schema.**                                                                                                     | `api-testing` · Critical                           | No silent coverage drops.                                                                 |
| 12   | Same setup/teardown reused in 3+ files? Promote to a helper fixture — otherwise use `apiRequest` directly.                                                                                                                                                                                           | `api-testing` · Critical                           | —                                                                                         |
| 13   | Tag every test `@api` (single tag).                                                                                                                                                                                                                                                                  | `test-standards` · step 3                          | —                                                                                         |
| 14   | Run the suite; red → `debugging`. Then review, report + ask to commit.                                                                                                                                                                                                                               | `ai-native` · P7–P8                                | Zero failures before "done".                                                              |

---

## Flow 2 — Functional tests from a ticket

**Use when:** a ticket / acceptance criteria describes one feature's behaviours to verify in isolation.
**Chain:** `test-standards` → `page-objects` · `selectors` · `playwright-cli` · `data-strategy`

| Step | Action                                                                                                                                   | Skill · Phase                                  | Gate / Output                            |
| ---- | ---------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- | ---------------------------------------- |
| 1    | Classify → route to `test-standards` (+ UI chain if new screens are involved).                                                           | `ai-native` · P1–P2                            | —                                        |
| 2    | Split the ticket into discrete behaviours → **one functional test per behaviour**.                                                       | `test-standards` · step 1                      | —                                        |
| 3    | Missing URL / area / unclear acceptance criteria? **ASK before planning.**                                                               | `ai-native` · P3                               | [Confidence Gate](#the-confidence-gate). |
| 4    | New screen/elements? Explore the live app with **`playwright-cli`** (`goto`, `snapshot`). No substitutes.                                | `page-objects` · step 2 · `selectors` · step 3 | Exploration evidence captured.           |
| 5    | Plan: list scenarios, the tag for each, and data needs. Present.                                                                         | `ai-native` · P4–P5                            | Human approves.                          |
| 6    | Create/extend the page object: semantic locators (`getByRole` > `getByLabel` > …), **including success / error / validation selectors**. | `page-objects` · step 4–6 · `selectors`        | No feedback-less POM.                    |
| 7    | Content values from Faker factories; curated invalid sets from static `.ts`.                                                             | `data-strategy` · steps 2–3                    | No hardcoded test content.               |
| 8    | Write the spec: import from `test-options.ts`; `describe` + `beforeEach`; `test.step` (Given/When/Then).                                 | `test-standards` · step 2, 4                   | —                                        |
| 9    | One tag per test: `@smoke` \| `@sanity` \| `@regression`. Web-first assertions only.                                                     | `test-standards` · step 3, Critical            | No `waitForTimeout`.                     |
| 10   | Run the affected file; red → `debugging`. Review, report + ask to commit.                                                                | `test-standards` · step 7                      | Zero failures.                           |

---

## Flow 3 — E2E test suite

**Use when:** verifying a complete multi-feature user journey end to end (e.g. login → add to cart → checkout → confirm).
**Chain:** `test-standards` → `page-objects` · `playwright-cli` · `data-strategy`

| Step | Action                                                                                              | Skill · Phase                                 | Gate / Output         |
| ---- | --------------------------------------------------------------------------------------------------- | --------------------------------------------- | --------------------- |
| 1    | Classify → route to `test-standards` (E2E type) + UI chain.                                         | `ai-native` · P1–P2                           | —                     |
| 2    | **Walk the full journey** in `playwright-cli` to discover each milestone, state, and final outcome. | `page-objects` · step 2                       | Journey mapped.       |
| 3    | Plan: **one test for the whole journey** (not one per step); list milestones + data.                | `test-standards` · step 1                     | Human approves.       |
| 4    | Build/extend page objects & components for each milestone.                                          | `page-objects` · step 4–6                     | —                     |
| 5    | Write a single `@e2e` test chaining setup → action → action → … → final assertion.                  | `test-standards` · step 3–4                   | One tag: `@e2e`.      |
| 6    | Factory data for journey inputs; web-first assertions throughout.                                   | `data-strategy` · `test-standards` · Critical | —                     |
| 7    | Run; flaky → `debugging` (re-run 5× after the fix). Review, report + ask to commit.                 | `debugging` · step 6                          | Stable across 5 runs. |

---

## Flow 4 — Debug a failing or flaky test

**Use when:** any test fails, flakes, or behaves unexpectedly. **Never** suppress — investigate first, fix second.
**Chain:** `debugging` → `api-testing` (Critical) · `selectors` · `fixtures` · `refactor-values`

| Step | Action                                                                                                     | Skill · Phase        | Gate / Output       |
| ---- | ---------------------------------------------------------------------------------------------------------- | -------------------- | ------------------- |
| 1    | Read the failure message fully (error type, expected vs received, the failing line).                       | `debugging` · step 1 | —                   |
| 2    | Classify the failure mode (see table below).                                                               | `debugging` · step 2 | Mode identified.    |
| 3    | Reproduce locally — run the single spec, deterministic.                                                    | `debugging` · step 3 | Reproduced.         |
| 4    | Investigate with the **right tool** for the mode (see table).                                              | `debugging` · step 4 | Root cause located. |
| 5    | Fix at the **root cause** — no `try/catch` on `expect`, no timeout bumps, no silent `.skip`.               | `debugging` · step 5 | —                   |
| 6    | Re-run; for flake fixes, run **5× consecutively**.                                                         | `debugging` · step 6 | Green & stable.     |
| 7    | Red in CI, green locally? Replay CI conditions: `CI=1 npx playwright test <file> --workers=1 --retries=0`. | `debugging` · step 3 | —                   |
| 8    | Flake you cannot fix now? Propose a quarantine with the evidence; a human approves owner and expiry.       | `debugging` · step 7 | Owner + expiry set. |

**Failure mode → tool / fix:**

| Failure mode                           | Likely cause                                  | Tool / next step                                                                   |
| -------------------------------------- | --------------------------------------------- | ---------------------------------------------------------------------------------- |
| `TimeoutError` on action/assertion     | Wrong/again-changed locator, state not ready  | Trace Viewer (`npm run report`), UI Mode (`test:ui`)                               |
| `ZodError` from `Schema.parse(body)`   | Response ≠ documented contract (schema drift) | If real bug → `test.skip` + `// FIXME` (`api-testing` · Critical); else fix schema |
| Strict-mode violation (multiple match) | Locator not specific enough                   | `selectors` (scope the locator)                                                    |
| Locator not found                      | Element/markup changed                        | Re-explore with `playwright-cli`; update page object                               |
| "fixture is undefined"                 | Missing registration / wrong import           | `fixtures`                                                                         |
| Passes alone, fails in suite           | Shared-state / ordering coupling              | `test-standards` · Critical (independence), `@destructive` cleanup                 |
| Assertion drift after a value change   | Enum / static value changed                   | `refactor-values`                                                                  |

---

## Flow 5 — Page object (with exploration)

**Use when:** a new screen needs a page object, or an existing one needs locators/actions.
**Chain:** `page-objects` → `selectors` · `playwright-cli` · `enums` · `fixtures`

| Step | Action                                                                                                                                                                                                                | Skill · Phase                                  |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| 1    | Verify prerequisites; `ls pages/` to resolve `{area}`.                                                                                                                                                                | `page-objects` · step 1                        |
| 2    | **Explore the live app with `playwright-cli`** (`goto`, `snapshot`). No IDE browser / codegen / substitutes — if the CLI can't run, **stop and tell the human**.                                                      | `page-objects` · step 2 · `selectors` · step 3 |
| 3    | Plan the page's test coverage (which elements, which actions, feedback messages).                                                                                                                                     | `selectors` · step 4                           |
| 4    | Build the class: get-accessor locators by priority (`getByRole` > `getByLabel` > `getByPlaceholder` > `getByText` > `getByTestId`); **JSDoc on action methods only**; include success / error / validation selectors. | `page-objects` · step 4 · `selectors`          |
| 5    | Register the page object in `fixtures/pom/page-object-fixture.ts`.                                                                                                                                                    | `page-objects` · step 6 · `fixtures`           |
| 6    | Consume from tests via the fixture (`async ({ appPage }) => …`) — never `new PageObject(page)`.                                                                                                                       | `fixtures` · Critical                          |

---

## Flow 6 — Zod schema for an endpoint

**Use when:** an endpoint needs a typed, validated response/request schema.
**Chain:** `api-testing` (step 2) → `type-safety`

| Step | Action                                                                                                                                                         | Skill · Phase                                     |
| ---- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| 1    | Source from OpenAPI / Swagger (default). No docs → ask; once confirmed none exists, capture the live shape and flag it.                                        | `api-testing` · step 1                            |
| 2    | `ls fixtures/api/schemas/` to resolve `{area}`.                                                                                                                | `type-safety` · step 1                            |
| 3    | Build with **`z.strictObject()`** (never `z.object()`); top-level validators (`z.uuid()`, `z.email()`, `z.int()`, …); spell out the envelope per the contract. | `type-safety` · step 2                            |
| 4    | Export the schema **and** the inferred type (`zOutput`). Reuse `util/errorResponseSchema.ts` for 401/403/404/422.                                              | `type-safety` · step 3                            |
| 5    | Validate at runtime in the test with `expect(SchemaName.parse(body)).toBeTruthy();`.                                                                           | `type-safety` · step 4 · `api-testing` · Critical |
| 6    | Runtime disagrees later? That's a **bug** → `test.skip` + `// FIXME`. Never loosen the schema.                                                                 | `api-testing` · Critical                          |

---

## Flow 7 — Data factory & static data

**Use when:** you need dynamic happy-path data, or curated invalid/boundary inputs.
**Chain:** `data-strategy` → `type-safety` · `api-testing`

| Step | Action                                                                                                                                                                                                          | Skill · Phase              |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- |
| 1    | Classify the value: dynamic happy-path → **factory**; reusable invalid set → **static**; one-off boundary → **inline**.                                                                                         | `data-strategy` · step 1   |
| 2    | Factory: `test-data/factories/{area}/[name].factory.ts` — Faker + Zod-validated output, `overrides`.                                                                                                            | `data-strategy` · step 2   |
| 3    | Static (the three-tier rule): universal type-mismatch → `test-data/static/util/invalid-values.ts` (import, never redefine); domain-specific → `test-data/static/{area}/*.ts`; field-specific boundary → inline. | `data-strategy` · step 3   |
| 4    | Static files are **`.ts` with `as const`** exports only — never `.json`, no logic.                                                                                                                              | `data-strategy` · Critical |
| 5    | Consume: factories for payloads/content; static via named imports in `for...of` loops.                                                                                                                          | `data-strategy` · step 4   |

---

## Flow 8 — Fixture (page object & helper)

**Use when:** wiring a page object into DI, or sharing setup/teardown across tests.
**Chain:** `fixtures` (+ `helpers`) → `api-testing` (step 7)

| Step | Action                                                                                                                              | Skill · Phase                                  |
| ---- | ----------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| 1    | Classify: page-object fixture, helper (setup/teardown) fixture, or a new fixture category.                                          | `fixtures` · step 1                            |
| 2    | Page-object fixture → add to `fixtures/pom/page-object-fixture.ts` + type in `FrameworkFixtures`.                                   | `fixtures` · step 2                            |
| 3    | Helper fixture → `fixtures/helper/helper-fixture.ts`: setup → `await use(data)` → teardown (runs on failure).                       | `fixtures` · step 3 · `api-testing` · Critical |
| 4    | **Promote to a helper fixture only when the same setup/teardown is reused across 3+ files** — otherwise call `apiRequest` directly. | `api-testing` · Critical                       |
| 5    | New category → `base.extend<…>()` then **merge into `test-options.ts`** via `mergeTests()`.                                         | `fixtures` · step 4                            |

---

## Flow 9 — Refactor an enum value / static data

**Use when:** changing the string value of an enum member, renaming an enum key, or editing existing `test-data/static/**`.
**Chain:** `refactor-values` → `enums` or `data-strategy` → `debugging`

| Step | Action                                                                                  | Skill · Phase              | Gate / Output        |
| ---- | --------------------------------------------------------------------------------------- | -------------------------- | -------------------- |
| 1    | **Find all consumers first** — search every usage before touching anything.             | `refactor-values` · step 1 | Full impact list.    |
| 2    | Categorize impact (value change vs key rename vs assertion-coupled string).             | `refactor-values` · step 2 | —                    |
| 3    | Make **all** changes atomically (definition + every consumer + assertions in one pass). | `refactor-values` · step 3 | No stale references. |
| 4    | Verify: TypeScript compiles, affected tests pass; red → `debugging`.                    | `refactor-values` · step 4 | Green.               |

---

## Flow 10 — Add an enum / endpoint / message

**Use when:** introducing a repeated string constant (endpoint path, UI message, route, storage-state path).
**Chain:** `enums` → `playwright-cli` (for live-text verification)

| Step | Action                                                                                       | Skill · Phase      |
| ---- | -------------------------------------------------------------------------------------------- | ------------------ |
| 1    | Confirm the value is app-defined & repeated (belongs in an enum, not `config`/static data).  | `enums` · step 1   |
| 2    | Pick the home: app-specific → `enums/{area}/*`; shared → `enums/util/*`. New file vs extend. | `enums` · step 2   |
| 3    | Name it: `PascalCase` enum, `SCREAMING_SNAKE_CASE` members.                                  | `enums` · Critical |
| 4    | **Verify message strings against the real app** with `playwright-cli` — never guess UI text. | `enums` · step 3   |
| 5    | Add JSDoc + export; consume via the enum everywhere (no hardcoded duplicates).               | `enums` · step 4   |

---

## Flow 11 — Add an env var / config value

**Use when:** a test/fixture needs a new URL, credential, or environment-driven setting.
**Chain:** `config` → `enums` · `type-safety`

| Step | Action                                                                                           | Skill · Phase                                |
| ---- | ------------------------------------------------------------------------------------------------ | -------------------------------------------- |
| 1    | Understand env loading (`ENVIRONMENT` → `env/.env.*` via `playwright.config.ts`).                | `config` · Critical                          |
| 2    | Decide where it belongs: URL/credential/env-setting → `config`; endpoint path/message → `enums`. | `config` · step 1                            |
| 3    | Declare it in `env/.env.example` (and the real env file).                                        | `config` · step 2                            |
| 4    | Add a config property with JSDoc **only if warranted**; otherwise read `process.env.*` directly. | `config` · step 3                            |
| 5    | Consume via `process.env.*` (`!` non-null or `??` fallback per `type-safety`) — never hardcode.  | `config` · step 4 · `type-safety` · Critical |

---

## Flow 12 — Add a helper / reusable component

**Use when:** a reusable plain function (no fixture lifecycle), or a composable UI component.
**Chain:** `helpers` / `page-objects` · `selectors`

| Step | Action                                                                                                      | Skill · Phase                |
| ---- | ----------------------------------------------------------------------------------------------------------- | ---------------------------- |
| 1    | **Helper**: no Playwright fixture lifecycle needed → `helpers/{area}/` (app) or `helpers/util/` (generic).  | `helpers` · steps 1–2        |
| 2    | Define typed signature + JSDoc; read env via `process.env.*`; if it makes API calls, validate with Zod.     | `helpers` · step 3           |
| 3    | **Component**: `pages/components/[name].component.ts`, semantic locators, composable into page objects.     | `page-objects` · `selectors` |
| 4    | Need the fixture lifecycle (setup/teardown) instead? Use a **helper fixture** (Flow 8), not a plain helper. | `fixtures` · step 3          |

---

## Anti-Drift Guardrails

The rules most often skipped under time pressure — and the one that catches each. These are hard stops (`AGENTS.md` Constitution).

| Drift you might make                                                      | The rule that prevents it                                                                                                   |
| ------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Guessing a selector / UI text / folder / enum value                       | **Explore first** (`playwright-cli` for UI, OpenAPI for API) or **ASK**. Never invent.                                      |
| Emitting a plan you're not sure of                                        | The **confidence gate** — thresholds canonical in `ai-native-workflow` step 4.                                              |
| `curl` the API then write a schema that matches reality                   | Schemas come from the **documented contract**; runtime mismatch is a **bug**, not a fix.                                    |
| Loosening a schema to make a test pass                                    | `test.skip` + `// FIXME: <ticket-url>`. Never weaken the contract.                                                          |
| `z.object()` for an API schema                                            | Always **`z.strictObject()`** — catches unexpected fields.                                                                  |
| Skipping `expect(Schema.parse(body)).toBeTruthy()`                        | Mandatory for every API response — type generics alone are insufficient.                                                    |
| Empty-body-only 400 test                                                  | Per-field omission **and** per-field invalid-type loops are required.                                                       |
| Two tags / `@functional` / tag on `describe`                              | **Exactly one** tag per test; `@destructive` wins — shared/global state only.                                               |
| `@destructive` for isolated own-data test                                 | Reserve `@destructive` for shared/global state (locale, permissions, roles, flags); isolated CRUD keeps its importance tag. |
| Any state-mutating test with no cleanup                                   | Required `afterEach`/`afterAll` that reverts state — destructive **and** isolated.                                          |
| `page.waitForTimeout(...)` / XPath / `any`                                | Web-first assertions only; semantic locators only; typed only.                                                              |
| `new PageObject(page)` in a test                                          | Consume via the fixture (`async ({ appPage }) => …`).                                                                       |
| Hardcoded URL / token / endpoint                                          | `process.env.*` for URLs & credentials; `enums/{area}/*` for paths & messages.                                              |
| `.json` static data                                                       | Static data is **`.ts` with `as const`** only.                                                                              |
| Marking a task done with failing tests                                    | Run the affected tests; green before "done"; red → `debugging`.                                                             |
| Suppressing a failure (try/catch on `expect`, raise timeout, silent skip) | Fix the **root cause**; `debugging` flow.                                                                                   |

---

## Command Cheat-Sheet

| Command                                                            | Purpose                                    |
| ------------------------------------------------------------------ | ------------------------------------------ |
| `npm test`                                                         | All non-destructive tests (parallel).      |
| `npm run test:smoke` / `:sanity` / `:regression` / `:api` / `:e2e` | Run one tag.                               |
| `npm run test:destructive`                                         | Destructive suite only (`--workers=1`).    |
| `npx playwright test <file>`                                       | Run a single spec.                         |
| `npm run test:ui`                                                  | UI Mode — time-travel debugging.           |
| `npm run test:debug`                                               | Inspector — step through a test.           |
| `npm run test:headed`                                              | Watch the browser run.                     |
| `npm run report`                                                   | Open the HTML report / Trace Viewer.       |
| `CI=1 npx playwright test <file> --workers=1 --retries=0`          | Replay CI conditions locally.              |
| `npm run lint` / `lint:fix` / `format`                             | ESLint / autofix / Prettier.               |
| `npm run check:skills`                                             | Validate the AI rules layer (eight gates). |

---

_This playbook mirrors the scaffold's skills (`.claude/skills/**`, generated into `.agents/skills/`). The skills own the deep rules and examples; this file is the orchestration map that keeps every task on the same path._
