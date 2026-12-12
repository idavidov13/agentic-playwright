# Review loop

Phase 8 of `ai-native-workflow`. After Phase 7 is green, a reviewer with a fresh context checks the uncommitted change before anything is reported as done. The **author** is the session that applied the change. The **reviewer** never saw that session and never edits.

## When it runs

Every non-trivial task that changed files. Skipped when:

- the work was direct mode;
- nothing changed on disk (exploration, an answer, a rejected proposal);
- the agent is itself a subagent: the top-level session reviews the combined result once.

Phase 7 red is fixed first (`debugging`); red work is never sent for review. A `test.skip` with `// FIXME` and an approved quarantine count as green and go under `Known deviations`.

## Starting the reviewer

- **The harness has subagents**: spawn the reviewer subagent with the brief as its whole prompt. Claude Code ships one, `change-reviewer`; use it by name, never another agent type, and never override its tools or model.
- **No subagent**: emit a 🚦 block holding the second-session preamble from `pr-reviewer` `references/working-tree-mode.md`, then the brief, and ask the human to paste both into a new session; continue when the findings come back.

The reviewer follows `pr-reviewer` `references/working-tree-mode.md`, which owns the checks and the findings format.

## Review brief

Facts only:

```
## Review brief
- Task: <ticket key | the user's request, verbatim>
- Approved scope: <the Phase 4 proposal as approved, plus every human decision since>
- Changed files: <output of `git status --porcelain --untracked-files=all`>
- Verify evidence: <each Phase 7 command and its result line>
- Known deviations: <skipped or quarantined tests with the reason, skipped steps, or "none">
```

Never add the author's reasoning, a self-assessment or an argument that the change is correct: a reviewer handed a conclusion returns it confirmed. With a ticket, pass the key only; the reviewer reads the ticket.

## Loop

1. Send the brief. The reviewer returns numbered findings (`F1`, `F2`, … each 🔴, 🟠 or 🟡) and a verdict.
2. Answer every finding with one ledger line:

    ```
    F<n> fixed — <what changed, path:line>
    F<n> disputed — <evidence: command output, contract quote, live response, human decision>
    F<n> deferred — <reason>        (🟡 only)
    ```

3. Apply the fixes. A fix inside the approved scope needs no new approval. Re-run Phase 7 on what changed.
4. Continue the same reviewer (the same subagent or the same second session, never a fresh one) with the ledger and the new verify evidence. It closes fixed findings and rules on disputes.
5. Repeat until `Verdict: CLEAN` (no open 🔴 or 🟠) or round 3 ends.

## Rules

- The author is the only writer; the reviewer never edits.
- A finding is fixed or disputed with evidence: never ignored, and never "fixed" by suppression (a raised timeout, a loosened schema, a silent skip).
- A dispute is evidence, not rank: a live response or a human decision can outweigh the reviewer, and a rule quote can outweigh the author.
- 🟡 findings do not block. Fix the cheap ones; list the rest in the report.

## Go to the human

Pause the loop with a 🚦 block when:

- a fix needs a change outside the approved scope;
- the reviewer lets a disputed finding stand and the author still disagrees: escalate at once with both positions, do not spend rounds on it;
- round 3 ends with a 🔴 or 🟠 open.

## Reviewer cannot run

Subagent missing, model unavailable, an error, or no human to start a second session: report ⛔ "review not run" with the reason and ask how to proceed. Never present the change as reviewed, and never review it yourself instead.

## Ledger in the report

The Phase 9 report carries the review as its own block, led by 🛡️: verdict, rounds used, findings per tier and how each ended (fixed, withdrawn, open), deferred 🟡 items and the reviewer's confidence.
