# Conversation contract

What the human and the agent owe each other in `ai-native-workflow`, and how each reply is marked.

## Primary inputs per intent

An input is primary when the task cannot be planned without it. Missing → ask; a guess or a placeholder never stands in for it.

| Intent                          | Primary inputs                                                                                                   |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Page object, UI test, component | the page URL or route, the `{area}` folder (`ls pages/`), a reachable app for `playwright-cli`                   |
| API test, schema                | the OpenAPI or Swagger location (live HTTP only when none exists, and say so), the `{area}` folder (`ls tests/`) |
| Factory, static data set        | the field list or the schema it feeds, the `{area}` folder (`ls test-data/`)                                     |
| Env var, config property        | the variable name and its consumer                                                                               |
| Enum or static-value change     | the exact old and new value, and whether the backend change is live                                              |
| Debug                           | the failing spec path and the failure output (local run or CI run id)                                            |

Optional for an API test: a scenario list, or a priority list with a cut-off. Given, it sets which coverage rows are automated (`api-testing` step 5); absent, the full matrix applies. A priority list with no cut-off is not a scope: propose every row and ask where the line is. It is not primary: the task can be planned without it.

## Stop and ask

- Two valid approaches with a real trade-off: an architectural decision belongs to the human.
- A loaded skill's Critical rule conflicts with the request: raise the conflict, never bypass it silently.
- The premise does not match the file (the cited typo, import or value is not there): report the mismatch, apply nothing, ask.
- The Phase 8 review cannot close on its own (a fix outside the approved scope, a standing dispute, a 🔴 or 🟠 open after round 3): `references/review-loop.md`.

## Human-gate outcomes

| Answer  | Next                                                                                                                                                                                                                                                            |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Approve | Phase 6 with the proposal as the scope; nothing outside it. First record the baseline for the Phase 8 brief: `git status --porcelain --untracked-files=all`, and the id `git stash create` prints (it changes nothing; empty when no tracked file is modified). |
| Modify  | Re-emit Phase 4 with the modification; re-explore only what the modification needs.                                                                                                                                                                             |
| Reject  | Phase 3 with the stated gap as the new evidence target; the same plan is never re-emitted reworded.                                                                                                                                                             |

No human present (a headless, CI or subagent run): auto-pass only at confidence ≥ 8 with `Unknowns: none`, stated in the report; otherwise stop with the proposal. A parent agent's instruction is not approval. An auto-pass records the baseline too. The Phase 8 review still runs in a top-level headless session; where it says to go to the human, stop with the open items and do not commit.

## Direct mode

- Trivial work only: a one-line fix, an obvious typo, a single import. Substantive changes run the nine phases even after "just do it".
- The file is opened and the defect confirmed before the edit; a premise that fails leaves direct mode (report, then ask).

## Reply markers

Each block of a kind below leads with its marker, so the human finds it at a glance; other prose carries none. This table is the only legend.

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
- The marker leads the line or heading, one per line; no decorative emoji anywhere else.
- A 📋 proposal ends the reply: no 🚦 after it.
- A verify block marks each result line with ✅ ❌ or ⏭️, not its heading.
- No ⚠ marker: a warning is a 🔴 or 🟠 note.
- The ✅ ❌ ➖ verdicts of the `pr-reviewer` checklist are cell values and counts, not markers.
