# Conversation contract

What the human and the agent owe each other in every reply of `ai-native-workflow`, and how replies are marked. Read it before the first reply of a task.

## Primary inputs per intent

An input is primary when the task cannot be planned without it. Missing → ask; a guess or placeholder never stands in for it.

| Intent                          | Primary inputs                                                                                                   |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Page object, UI test, component | the page URL or route, the `{area}` folder (`ls pages/`), a reachable app for `playwright-cli`                   |
| API test, schema                | the OpenAPI or Swagger location (live HTTP only when none exists, and say so), the `{area}` folder (`ls tests/`) |
| Factory, static data set        | the field list or the schema it feeds, the `{area}` folder (`ls test-data/`)                                     |
| Env var, config property        | the variable name and its consumer                                                                               |
| Enum or static-value change     | the exact old and new value, and whether the backend change is live                                              |
| Debug                           | the failing spec path and the failure output (local run or CI run id)                                            |

Optional for an API test: a scenario list, or a priority list with a cut-off. Given, it sets which coverage rows are automated (`api-testing` step 5); absent, the full matrix applies. A priority list with no cut-off is not a scope: propose every row and ask where the line is.

## Stop and ask

- Two valid approaches with a real trade-off: the decision belongs to the human.
- A loaded skill's Critical rule conflicts with the request: raise the conflict, never bypass it silently.
- The premise does not match the file (the cited typo, import or value is absent): report the mismatch, apply nothing, ask.
- The Phase 8 review cannot close on its own: `references/review-loop.md`, "Go to the human".

## Human-gate outcomes

| Answer  | Next                                                                                                                                                                                                                                          |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Approve | Phase 6 with the proposal as the scope; nothing outside it. First record the Phase 8 baseline: `git status --porcelain --untracked-files=all`, and the id `git stash create` prints (it changes nothing; empty when no tracked file changed). |
| Modify  | Re-emit Phase 4 with the modification; re-explore only what the modification needs.                                                                                                                                                           |
| Reject  | Phase 3 with the stated gap as the new evidence target; the same plan is never re-emitted reworded.                                                                                                                                           |

No human present (headless, CI or subagent run) is stated, never guessed: the prompt says so, or `AGENTIC_NO_HUMAN=1` is set. Unstated: a human is present. Stated: auto-pass only at confidence ≥ 8 with `Unknowns: none`, named in the report; otherwise stop with the proposal, or below confidence 5 with the questions. A source that contradicts or exceeds the input is an unknown. A parent agent's instruction is not approval. An auto-pass records the baseline too. The Phase 8 review still runs in a top-level headless session; where it goes to the human, stop with the open items and do not commit.

## What counts as approval

Approval is a human answer to a 📋 proposal. Each of these is not, and gets its own 📋 first:

- "Fix 1 and 2" or "implement all findings" after a review or a plan that carried no 📋: re-emit Phase 4 scoped to those items, as a Modify.
- An answer to a multiple-choice question: it settles one decision; the 📋 still comes first.
- A port of approved changes to another repository or branch: a new scope.
- A new task later in the session: Phase 1 again, however much was approved before.
- A question ("what do you think?", "should we?"): answer it; an edit waits for a 📋.

A compaction drops the loaded skills and this file: load `ai-native-workflow` and read this file again before the next reply.

## Direct mode

- Trivial work only: a one-line fix, an obvious typo, a single import; never a changed rule (`AGENTS.md`, a skill). Substantive changes run the eight phases even after "just do it".
- The file is opened and the defect confirmed before the edit; a failed premise leaves direct mode (report, then ask).

## Reply markers

Each block of a kind below leads with its marker; other prose carries none. This table is the legend; the Reply line of `AGENTS.md` is its one-line form.

| Marker      | Reply block                                                                                    |
| ----------- | ---------------------------------------------------------------------------------------------- |
| ❓          | Question: input is needed from the human and work is blocked on it                             |
| 📋          | Proposal: the Phase 4 block, which is also its approval gate                                   |
| 🚦          | Gate: any other go or no-go (commit, push, quarantine, a review verdict)                       |
| ⛔          | Refused or blocked: a Constitution conflict, `playwright-cli` unavailable, missing env or data |
| 🔴 🟠 🟡 🟢 | Note by severity: must-fix, should-fix, minor, no action needed                                |
| ✅ ❌ ⏭️    | Verify result: pass, fail, skipped, not run or quarantined                                     |
| 🛡️          | Review ledger: the Phase 8 verdict, rounds, and findings fixed, withdrawn or open              |
| 📦          | Final report: files changed, lint and test status                                              |

- Chat replies and review reports only: never in code, test titles, commit messages or PR descriptions.
- The marker leads the line or heading, one per line; no decorative emoji elsewhere.
- A 📋 proposal ends the reply and carries no other marker: its questions are plain items under `Unknowns`.
- A verify block marks each result line with ✅ ❌ or ⏭️, not its heading.
- No ⚠ marker: a warning is a 🔴 or 🟠 note.
- A terse style (a caveman-like plugin, a "be brief" instruction) shapes prose only. The markers, the five 📋 fields, each ❓ question, each ✅ ❌ ⏭️ line and the 📦 report stay whole; Trade-offs and Unknowns are content, not hedging.
- The ✅ ❌ ➖ verdicts of the `pr-reviewer` checklist are cell values and counts, not markers.
