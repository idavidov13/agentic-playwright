# Review loop

Phase 8 of `ai-native-workflow`. After Phase 7 is green, a reviewer with a fresh context checks the uncommitted change before anything is reported as done. The **author** is the session that applied the change. The **reviewer** never saw that session.

## When it runs

Every non-trivial task that changed files, and a user's request to review uncommitted work (the request is the `Task`; a field with nothing to record reads `not provided`). Skipped when:

- the work was direct mode;
- nothing changed on disk (exploration, an answer, a rejected proposal);
- the agent is itself a subagent: the top-level session reviews the combined result once.

Phase 7 red is fixed first (`debugging`); red work is never sent for review. A `test.skip` with `// FIXME` (`pending <bug>` included, until the commit) and an approved quarantine count as green and go under `Known deviations`.

On a user's request, who reviews depends on who wrote the change. A session that wrote any of it hands off as below. A session that wrote none of it is a fresh context already: it spawns the shipped reviewer subagent, or where the harness ships none reviews per `pr-reviewer` `references/working-tree-mode.md` itself, with no second session.

## Starting the reviewer

- **The harness ships the reviewer subagent** (Claude Code: `change-reviewer`): spawn it by name with the brief as its whole prompt; never another agent type, and never override its tools or model.
- **Any other harness**, even one with generic subagents (a generic subagent keeps its write tools and reads `AGENTS.md` as an author): emit a 🚦 block holding the preamble below, then the brief, and ask the human to paste both into a new session; continue when the findings come back.

The human may run the review as a second session in another harness or on another model: it finds what a copy of the author misses.

```
You are the reviewer, not the author, of the uncommitted change described below. Do not start `ai-native-workflow`, do not plan, do not edit. Load the `pr-reviewer` skill and follow its `references/working-tree-mode.md`: the hard limits, the checks and the findings format are there. Reply with the findings block only.
```

## Review brief

Facts only:

```
## Review brief
- Task: <ticket key | the user's request, verbatim>
- Approved scope: <the Phase 4 proposal as approved, plus every human decision since>
- Changed files: <`git status --porcelain --untracked-files=all`, minus the baseline lines>
- Pre-existing changes: <the baseline lines, `also changed` on a path this task touched too, and the baseline id; or "none">
- Verify evidence: <each Phase 7 command and its result line>
- Known deviations: <skipped or quarantined tests with the reason, skipped steps, or "none">
```

Never add the author's reasoning, a self-assessment or an argument that the change is correct: a reviewer handed a conclusion returns it confirmed. With a ticket, pass the key only; the reviewer reads the ticket.

The baseline is the `git status` output recorded at approval (`references/conversation-contract.md`, "Human-gate outcomes"): uncommitted work from before this task. The baseline id is what `git stash create` printed then: a commit of the tracked changes that touches no ref and no file, so the reviewer can diff against it; untracked files are not in it. No baseline was recorded, or a compaction dropped it: say so in the field, never rebuild it, and the reviewer reviews everything uncommitted.

## Loop

1. Send the brief. The reviewer returns numbered findings (`F1`, `F2`, … each 🔴, 🟠 or 🟡) and a verdict. This first review is round 1.
2. Answer every finding with one ledger line:

    ```
    F<n> fixed — <what changed, path:line>
    F<n> disputed — <evidence: command output, contract quote, live response, human decision>
    F<n> deferred — <reason>        (🟡 only)
    ```

3. Apply the fixes. A fix inside the approved scope needs no new approval. Re-run Phase 7 on what changed.
4. Continue the same reviewer, never a fresh one (the same subagent by its id or name, or the same second session), with the ledger and the new verify evidence. It closes fixed findings and rules on disputes.
5. Repeat until `Verdict: CLEAN` (no open 🔴 or 🟠) or round 3 ends: two fix cycles at most.

## Rules

- The author is the only writer; the reviewer never edits.
- A finding is fixed or disputed with evidence: never ignored, and never "fixed" by suppression (a raised timeout, a loosened schema, a silent skip).
- A dispute is evidence, not rank: a live response or a human decision can outweigh the reviewer, and a rule quote can outweigh the author.
- 🟡 findings do not block. Fix the cheap ones; list the rest in the report.
- An edit after the final verdict is unreviewed: re-run Phase 7, then add the ledger line `after the verdict, not re-reviewed — <what, path:line>`.

## Go to the human

Pause the loop with a 🚦 block when:

- a fix needs a change outside the approved scope;
- the reviewer lets a disputed finding stand and the author still disagrees: escalate at once with both positions;
- round 3 ends with a 🔴 or 🟠 open;
- the change touches the reviewer's own rules (`AGENTS.md`, `pr-reviewer/**`, this skill's `SKILL.md` and `references/**`, the reviewer subagent's file): the reviewer raises it 🔴 and no ledger line closes it. Finish the other findings, then show the human that diff; the report lists the finding as open until they confirm.

## Reviewer cannot run

Subagent missing, model unavailable, an error, or no human to start a second session: report ⛔ "review not run" with the reason and ask how to proceed. Never present the change as reviewed, and, as its author, never review it yourself.

## Ledger in the report

The report carries the review as its own block, led by 🛡️: verdict, rounds used, findings per tier and how each ended (fixed, withdrawn, open), deferred 🟡 items, edits after the verdict and the reviewer's confidence.
