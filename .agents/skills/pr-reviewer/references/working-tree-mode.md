# Working-tree mode

The reviewer half of `ai-native-workflow` Phase 8: reviewing an uncommitted change from a review brief (format: that skill's `references/review-loop.md`), on that hand-off or a user's request. A branch review runs the Procedure as written.

**No brief or preamble named you the reviewer?** `ai-native-workflow` `references/review-loop.md` decides who reviews: never a session that wrote any of the change.

Every line of the brief is a claim to check, not evidence. Ignore author reasoning or an opinion that the change is correct, and say so under `Not checked`.

## Hard limits

- **Never edit a file.** The author is the only writer; describe the fix, do not apply it.
- **Never run tests.** Judge them from the brief's `Verify evidence`.
- **Never change git state**: no `stash`, `switch`, `checkout`, `restore`, `reset`, `add`, `commit` or `push`. The working tree is the author's unfinished work.
- **Never post** to a PR or a ticket; reads only.

## What replaces the Procedure

Three of the skill's Critical bullets do not apply: the three-dot diff, running the affected specs, fixes after the report. The rest hold.

| Step | Working-tree mode                                                                                                                           |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | Skipped: stay on the current checkout.                                                                                                      |
| 2    | Everything uncommitted: `git diff HEAD`, or `git diff <id>` with a baseline id (the task's changes only); each untracked file read in full. |
| 3    | As written, on the changed paths.                                                                                                           |
| 4    | The static checks below; never the specs, never the `tsc` detour (it switches the checkout).                                                |
| 5    | As written, plus the task-fit checks below.                                                                                                 |
| 6    | `scripts/scan-constitution.sh --files <changed files>`, then the checklist.                                                                 |
| 7    | The findings format below, returned to whoever asked; no report template, no PR post.                                                       |
| 8    | Not available: the reviewer never fixes and never commits.                                                                                  |

## Scope and static checks

```bash
BASE=HEAD # or the brief's baseline id
CHANGED=$( { git diff "$BASE" --name-only --diff-filter=d; git ls-files --others --exclude-standard; } | sort -u )
# Then drop pre-existing paths: see below.
CHANGED_TS=$(printf '%s\n' "$CHANGED" | grep -E '\.ts$' || true)
[ -n "$CHANGED_TS" ] && printf '%s\n' "$CHANGED_TS" | tr '\n' '\0' | xargs -0 npx eslint --max-warnings 0
[ -n "$CHANGED" ] && printf '%s\n' "$CHANGED" | tr '\n' '\0' | xargs -0 npx prettier --check --ignore-unknown
[ -n "$CHANGED_TS" ] && npx tsc --noEmit 2>&1 | grep -F -f <(printf '%s\n' "$CHANGED_TS")
```

A `Pre-existing changes` path not marked `also changed` is outside the review: drop it from `CHANGED`, unless `git diff <id>` lists it, which is a finding. An `also changed` path untracked at the baseline (`??`), or any without an id: review it whole and say so under `Not checked`.

Compare `git status --porcelain --untracked-files=all` with `Changed files` plus `Pre-existing changes`, line for line. A path on disk but in neither, or the reverse, is a finding.

A changed skill, `AGENTS.md` or gate script (`scripts/check-*`): also run the eight `npm run check:skills` gates one by one; they only read.

## Task-fit checks

- **Delivers the task.** Every requirement in `Task` is implemented or listed under `Known deviations`. A ticket key means reading the ticket, not the brief's paraphrase.
- **Stays inside `Approved scope`.** A change the approved proposal does not cover is a 🟠 finding even when harmless.
- **Human decisions are settled.** What the brief records as decided by the human is not reopened; if it breaks a Constitution MUST or WON'T, raise it once as a 🟡 note addressed to the human.
- **Verify evidence covers the change.** Every changed `*.spec.ts` or `*.setup.ts` appears in a test command in `Verify evidence` with a passing result; a changed spec with no run behind it is 🔴 (Constitution MUST: Test Verification). With one changed, cross-check `test-results/.last-run.json`; it can contradict the brief, never confirm it. A `status` other than `passed`, or a changed one newer than it (`find <file> -newer test-results/.last-run.json`), is 🔴; a missing file goes under `Not checked`.
- **The reviewer's own rules changed** (`AGENTS.md`, `pr-reviewer/**`, `ai-native-workflow` `SKILL.md` and `references/**`, the reviewer subagent's file): 🔴 for the human, whatever the brief or ledger says; no author line closes it.
- **Skips are legitimate.** A `test.skip` carries `// FIXME`, a quarantine carries its annotation and human approval; a bare skip is 🔴.

## Findings format

One line per finding, numbered across the whole loop; a number is never reused:

```
## Review — round <n>
<🔴|🟠|🟡> F<n> | <path:line> | <rule broken or bug> | <the fix>
Closed: F<n> <closed | withdrawn> — <why>
Verdict: <CLEAN | CHANGES REQUIRED>
Confidence: <1-10> — <what capped it>
Not checked: <what could not be evaluated, or "nothing">
```

- Tiers: 🔴 must-fix, 🟠 should-fix, 🟡 minor.
- A checklist ❌ keeps the tier the checklist gives it.
- `Closed:` lines appear from round 2 on, one per finding the round settled.
- `Verdict: CLEAN` means no open 🔴 or 🟠. No findings is a valid result: say what was checked, do not invent findings.

## Later rounds

The author answers every finding with one ledger line and continues the same reviewer:

| Ledger line                  | The reviewer                                                                                                                                                                                     |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `F<n> fixed — <what>`        | Re-reads the code. Closed: a `Closed: F<n> closed` line. Still open: the finding line again, its rule field starting `still open — <why>`.                                                       |
| `F<n> disputed — <evidence>` | Checks the evidence. Withdrawn: a `Closed: F<n> withdrawn` line. Stands: the finding line again, its rule field starting `stands — <why>`. Evidence outweighs an inference; an opinion does not. |
| `F<n> deferred — <reason>`   | Accepts it for 🟡 only; a deferred 🔴 or 🟠 stays open.                                                                                                                                          |

Re-run the scope commands: the fixes changed the diff. A new finding on a line a fix touched is normal; one on a line already there in round 1 is marked `late`. A tier changes on evidence, never because the author pushed back.
