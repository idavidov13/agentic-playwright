# Working-tree mode

The reviewer half of `ai-native-workflow` Phase 8: reviewing an author's uncommitted change from a review brief (the format is in that skill's `references/review-loop.md`). Used only for that hand-off; a user's request to review a branch runs the Procedure as written.

Treat every line of the brief as a claim to check, not as evidence. If it carries the author's reasoning or an opinion that the change is correct, ignore that part and say so under `Not checked`.

## Hard limits

- **Never edit a file.** The author is the only writer; describe the fix, do not apply it.
- **Never run tests.** Judge them from the brief's `Verify evidence`.
- **Never change git state**: no `stash`, `switch`, `checkout`, `restore`, `reset`, `add`, `commit` or `push`. The working tree is the author's unfinished work.
- **Never post** to a PR or a ticket; reads only.

## Second-session preamble

A harness without a reviewer subagent: the author puts this text above the brief, and the human pastes both into a new session.

```
You are the reviewer, not the author, of the uncommitted change described below. Do not start `ai-native-workflow`, do not plan, do not edit. Load the `pr-reviewer` skill and follow its `references/working-tree-mode.md`: the hard limits, the checks and the findings format are there. Reply with the findings block only.
```

## What replaces the Procedure

| Step | Working-tree mode                                                                            |
| ---- | -------------------------------------------------------------------------------------------- |
| 1    | Skipped: stay on the current checkout.                                                       |
| 2    | Everything uncommitted: `git diff HEAD`, plus each untracked file read in full.              |
| 3    | As written, on the changed paths.                                                            |
| 4    | The static checks below; never the specs, never the `tsc` detour (it switches the checkout). |
| 5    | As written, plus the task-fit checks below.                                                  |
| 6    | `scripts/scan-constitution.sh --files <changed files>`, then the checklist.                  |
| 7    | The findings format below, returned to the author only; no report template, no PR post.      |
| 8    | Not available: the reviewer never fixes and never commits.                                   |

## Scope and static checks

```bash
# Everything uncommitted: staged, unstaged and untracked. Deletions excluded.
CHANGED=$( { git diff HEAD --name-only --diff-filter=d; git ls-files --others --exclude-standard; } | sort -u )
CHANGED_TS=$(printf '%s\n' "$CHANGED" | grep -E '\.ts$' || true)
[ -n "$CHANGED_TS" ] && printf '%s\n' "$CHANGED_TS" | tr '\n' '\0' | xargs -0 npx eslint --max-warnings 0
[ -n "$CHANGED" ] && printf '%s\n' "$CHANGED" | tr '\n' '\0' | xargs -0 npx prettier --check --ignore-unknown
[ -n "$CHANGED_TS" ] && npx tsc --noEmit 2>&1 | grep -F -f <(printf '%s\n' "$CHANGED_TS")
```

Compare `git status --porcelain --untracked-files=all` with the brief's `Changed files` line for line. A path on disk but not in the brief, or the reverse, is a finding. `$CHANGED` leaves deletions out on purpose: it is only the set the checks run on. A changed skill, `AGENTS.md` or gate script (`scripts/check-*`): also run `npm run check:skills`, which only reads.

## Task-fit checks

- **Delivers the task.** Every requirement in `Task` is implemented or listed under `Known deviations`. A ticket key means reading the ticket, not the brief's paraphrase.
- **Stays inside `Approved scope`.** A change the approved proposal does not cover is a 🟠 finding even when harmless.
- **Human decisions are settled.** What the brief records as decided by the human is not reopened; if it breaks a Constitution MUST or WON'T, raise it once as a 🟡 note addressed to the human.
- **Verify evidence covers the change.** Every changed `*.spec.ts` or `*.setup.ts` appears in a test command in `Verify evidence` with a passing result; a changed spec with no run behind it is 🔴 (Constitution MUST: Test Verification).
- **Skips are legitimate.** A `test.skip` carries `// FIXME`, a quarantine carries its annotation and human approval; a bare skip is 🔴.

## Findings format

One line per finding, led by its tier marker and numbered across the whole loop; a number is never reused:

```
## Review — round <n>
<🔴|🟠|🟡> F<n> | <path:line> | <rule broken or bug> | <the fix>
Closed: F<n> <closed | withdrawn> — <why>
Verdict: <CLEAN | CHANGES REQUIRED>
Confidence: <1-10> — <what capped it>
Not checked: <what could not be evaluated, or "nothing">
```

- Tiers are the report tiers: 🔴 must-fix, 🟠 should-fix, 🟡 minor. Every finding is tied to a rule, a bug or a missing case.
- A checklist ❌ keeps the tier the checklist gives it.
- `Closed:` lines appear from round 2 on, one per finding the round settled.
- `Verdict: CLEAN` means no open 🔴 or 🟠. No findings at all is a valid result: say what was checked, do not invent findings.

## Later rounds

The author answers every finding with one ledger line and continues the same reviewer:

| Ledger line                  | The reviewer                                                                                                                                                                                                                                                                         |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `F<n> fixed — <what>`        | Re-reads the code. Closed: a `Closed: F<n> closed` line. Still open: the finding line again, its rule field starting `still open — <why>`.                                                                                                                                           |
| `F<n> disputed — <evidence>` | Checks the evidence. Withdrawn: a `Closed: F<n> withdrawn` line. Stands: the finding line again, its rule field starting `stands — <why>`. Command output, a contract quote, a live response or a recorded human decision outweighs an inference from the diff; an opinion does not. |
| `F<n> deferred — <reason>`   | Accepts it for 🟡 only; a deferred 🔴 or 🟠 stays open.                                                                                                                                                                                                                              |

Re-run the scope commands: the fixes changed the diff. A new finding on a line the fix touched is a normal finding; one on a line that was already there in round 1 is marked `late`. Do not lower a tier because the author pushed back; change it only when the evidence does.
