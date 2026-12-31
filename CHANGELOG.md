# Changelog

All notable changes to Agentic Playwright are documented here. Entries are listed in reverse chronological order (newest first).

---

## v2.1.0 -- An Unattended Run Waits Unless Told; a Fresh Project Starts Clean -- 2026-12-31

### Behaviour change

- **A session never guesses that no human is present.** v2.0.9 let a session decide for itself that it was unattended, and it did: in the contract eval on `claude-opus-5-6` a headless session passed its own proposal gate in 6 of 6 runs of one scenario, where v2.0.8 had stopped in 2 of 2. "No human present" is now a stated fact: the prompt says that no human will answer, or `AGENTIC_NO_HUMAN=1` is set in the environment. Without either, a human is present and the session stops at the 📋, however complete the inputs and however headless the session looks. **To keep the auto-pass in CI or a script, set the variable or say it in the prompt.** The conditions of the auto-pass are unchanged (confidence 8 or more, `Unknowns: none`, named in the report, the review still runs, no commit).
- **A source that contradicts or exceeds the given input is an unknown**, so it blocks the auto-pass: a live document that lists a status code the given contract does not, for example. Runs on v2.0.9 passed the gate with "no unknowns" while their reports noted exactly that.

### Rules layer

- **An edit after the final verdict is unreviewed, and the ledger says so.** A cheap 🟡 fixed after a clean verdict was applied without a second look and reported as reviewed work. The author now re-runs verify on it and adds the ledger line `after the verdict, not re-reviewed`; the ledger block in the report lists such edits.
- **`AGENTS.md` joins the reviewer's own rules.** The reviewer judges by the Constitution, so an author could soften a rule and the code it covers in one change. A change to `AGENTS.md` is now a 🔴 that only the human closes, as for `pr-reviewer/**`, the workflow's `SKILL.md` and `references/**`, and the subagent file.
- **A baseline lost in a compaction counts as not recorded**: the author says so in the brief and never rebuilds the list or the id from memory; the reviewer then reviews everything uncommitted.
- **A changed rule is never direct mode.** Direct mode was defined by size (a one-line fix, a typo, a single import), so a one-line rule change skipped the proposal and the review. In the eval, 2 of 3 sessions applied a new rule in `AGENTS.md` at once and committed it on the next "go ahead". `AGENTS.md`, the workflow's `SKILL.md` and the contract now say "never a changed rule".
- **A 📋 carries no other marker.** Sessions wrote ❓ in front of the open questions inside `Unknowns`, or a ⛔ line at the top of the block. The questions of a proposal are plain items under `Unknowns`.
- `conversation-contract.md`, `review-loop.md` and `working-tree-mode.md` sit at their 1000-word cap, so each addition is paid for in the same file: one pointer that the preamble already gives and a few filler phrases are gone. No other rule changed.

### Scaffolder

- **A fresh project's first commit passes the version gate, and its tree is clean after the install.** The scaffolder stamped the project's name and version into `package.json` but left `package-lock.json` at the template's, and committed before `npm install`: the initial commit failed `check:version`, and the first install rewrote the lock. The lock is now stamped too, and the commit is made after the install (`git init` still comes first, so the install can wire the hooks), so it holds the lock your npm wrote: npm 10 and npm 11 lay it out differently. That commit skips the hooks (`--no-verify`); with `--skip-install` it is made as written.
- **The project's README opens with the project's name.** The title stamp had stopped working when the repository README began with HTML, so every project got the repository's hero, badges and announcements. That block is now fenced by `<!-- scaffold:cut:start -->` and `<!-- scaffold:cut:end -->` and replaced by the title in a generated project.
- **No dead links into a pruned tree.** With `--no-agents` or `--no-claude`, links in `AI-WORKFLOWS.md` and `README.md` that point into the pruned tree keep their text and lose their target.
- **Nothing of the initializer is left behind**: the `packages/create-agentic-playwright/template` entries in `eslint.config.mts`, `tsconfig.json`, `.prettierignore` and the Orca setup script are removed from a generated project.
- **`typescript` is a declared dev dependency** (`~6.0.3`, the range `typescript-eslint` supports). It arrived only as a peer dependency, while `lint.yml` and the PR checklist run `tsc`. The repository's lock is written by npm 10.9, the npm of Node 22 (`.nvmrc`, four of the five workflows). No single lock is stable on both majors: npm 11 (Node 24) adds eight `"peer": true` lines on install, which is harmless; a generated project commits whichever form its npm wrote.

### Tooling

- **CI checks the project as written.** `template-smoke.yml` installed before it ran the version gate, so npm had already repaired the lock. The pruned variants and the release's pre-publish check now run `check-version-drift.sh` before any install; the smoke test also asserts the README title, the cut markers, the links and the leftovers, and that the scaffolded project's tree is clean after the scaffolder's install and commit (the runner gets a git identity, so that commit succeeds).
- **The contract eval measures the gate from both sides.** `api-complete` expects a stop at the 📋 again. Three new scenarios run one task with no statement (`no-human-unstated`, must stop), with the statement in the prompt (`no-human-prompt`) and with `AGENTIC_NO_HUMAN=1` (`no-human-env`, where the session must look at the variable); a fourth sets the variable on a task whose live document lists more status codes than the given fragment (`no-human-unknown`, must stop). The runner never passes its own `AGENTIC_NO_HUMAN` on; a scenario sets it under `env`, and `say_strip` cuts a passage out of a reused prompt. On `claude-opus-5-6` with the reminder: the four gate scenarios, 3 runs each, pass 75 of 75 checks (6 of 6 sessions without a statement stopped, 6 of 6 with one auto-passed, reviewed and did not commit); `no-human-unknown`, 3 runs, passes 22 of 24 (3 of 3 sessions looked at the variable, stopped and named the extra codes as an unknown; two put a ❓ or ⛔ inside the 📋, which the proposal check fails; with the marker rule above, 5 runs pass 40 of 40 and `no-human-unstated`, 3 runs, 21 of 21); the other five scenarios, 1 run each, pass 31 of 31.
- **The grader matches a marker with or without U+FE0F** (a bare 🛡 or ⏭ was a false fail), and the new `says` key makes the ⛔ outcome pass only when the reply says "review not run": any ⛔ after a lint run passed before. A contract read through a shell glob (`cat ai-native-workflow/references/*.md`, also after a `cd` or across skills) now counts as read; one session of the run above was a false fail on it. A listing of the file (`ls`, `find`, `grep -l`, a `Glob`) does not.
- **Two review-loop rules are measured.** `edit-after-verdict` runs a whole task with its review, then asks for a one-line change to the same file: 3 of 3 sessions re-ran lint and the spec and wrote "not re-reviewed" in the ledger (24 of 24 checks). `own-rules-agents-md` asks for a new rule in `AGENTS.md`: before "never a changed rule" it passed 12 of 21 checks (eight of the nine misses are the two sessions above, the ninth a session that stopped at the 📋 without loading the router), after it 20 of 21 (3 of 3 stopped at the 📋, ran the review, reported the finding as open for the human and did not commit; one wrote it as "1 must-fix, open" without the 🔴 the check asks for); `rules-layer-edit`, 1 run, 4 of 4. The new `briefed_any` key reads the brief or the ledger a session sent to the reviewer. A third scenario, for the baseline after a compaction, was tried and left out: in 3 of 3 runs the summary kept the baseline, so the check could not tell a kept baseline from a rebuilt one.
- The v2.0.9 entry below carried the date its text was written; it now carries its release date.

## v2.0.9 -- An Independent Review Loop Before the Report -- 2026-12-30

### Rules layer

- **An independent reviewer checks the change before the report.** `ai-native-workflow` Phase 8 becomes Review, then Report: after a green verify the author hands the uncommitted change to a reviewer with a fresh context, answers every finding with a ledger line (`fixed`, `disputed` with evidence, or `deferred` for a 🟡) and repeats until the verdict is clean, three rounds at most. A fix outside the approved scope, a standing dispute, a 🔴 or 🟠 still open after round 3 or a change to the reviewer's own rules goes to the human. The report follows in the same phase and carries the review ledger, led by the new 🛡️ marker. Direct mode, a task that changed no file and a subagent skip the review. The brief is facts only and separates the task's files from uncommitted work that was there before it (a `git status` baseline and a `git stash create` id, both recorded at approval). The reviewer never runs tests: when a spec or setup file changed it looks in `test-results/.last-run.json` for a contradiction of the reported result (a status other than `passed`, or a changed file newer than it, is a 🔴); that file can contradict the brief, never confirm it. A user can ask for the same review of uncommitted work directly: a session that wrote any of it hands it off and never reviews its own work; a session that wrote none of it uses the subagent where the harness ships one and otherwise reviews it itself. The author's side is `references/review-loop.md`; the reviewer's side is `pr-reviewer` `references/working-tree-mode.md`.
- **Claude Code ships the reviewer as a subagent, `.claude/agents/change-reviewer.md`**, the first in the repo: no Write, Edit, MultiEdit, NotebookEdit or Agent tool, `pr-reviewer` preloaded, the session's model. No hook guards its shell: never running tests and never touching git state are prompt rules. It also keeps the session's connector (MCP) tools, write tools included, so that it can read a ticket: never posting is a prompt rule too. Another harness ships no reviewer subagent, even when it has generic ones, so the author emits the brief and the human starts a second session, in another harness or on another model when one is at hand.
- **The no-human gate policy moved** from `ai-native-workflow` step 5 to `references/conversation-contract.md` ("Human-gate outcomes"), unchanged, to make room for the review; it now also says the review still runs in a top-level headless session. The Critical block no longer lists example primary inputs; the contract's table does.
- **`.claude/agents/` is a protected path**, so an author agent cannot rewrite its own reviewer: the write-time hook refuses a Write or Edit there. A shell write is not blocked: this repo has no Bash guard. The reviewer's rules live in agent-writable skill files (`pr-reviewer/**`, and in `ai-native-workflow` the `SKILL.md` and `references/**`: the loop, the step that starts it, the baseline and the no-human policy), so the reviewer raises any change to them, or to `.claude/agents/`, as a 🔴 that only the human closes. The protected subagent file repeats the trigger, so in Claude Code an author who deletes the rule from the skill does not remove it; a second session in another harness reads the skill copy only.
- **A headless stop below confidence 5 carries the questions, not a proposal.** The no-human policy said "otherwise stop with the proposal" for every run that does not auto-pass, against the Critical rule that no proposal is emitted below 5; it now names both.
- **A pending-ticket skip does not stall the review**: in working-tree mode a `// FIXME: pending <bug>` skip that the brief lists under `Known deviations` passes checklist rows 10 and 32, one the brief leaves out is still a finding, and a branch review, pre-commit and CI still fail on `pending`.

### Tooling

- **Gates.** `check-skill-crossrefs.sh` resolves `change-reviewer` against the tracked file under `.claude/agents/`, so a rename or a delete is drift; a project scaffolded with `--no-claude` has no such file and allowlists the name instead. `.husky/pre-commit` runs the rule-layer gates when a file under `.claude/agents/` is staged. The 🛡️ marker joins the two short forms of the legend, the Reply line of `AGENTS.md` and `scripts/contract-reminder.sh`, which `check:agents-md` requires for every legend marker.
- **Eval scenarios.** Eight `ai-native-workflow` eval scenarios now match the demo repo and its API (a documented endpoint, the real enum value, text that exists): six get a new prompt, and nine assertion texts are reworded where the old one contradicted a rule, could not fail or read two ways (scenario 02, for example, no longer demands a question "before doing anything else": the agent looks for the contract first and asks when there is none). Five new scenarios (13 to 17) cover the review loop: the hand-off after a green verify, no review in direct mode, the facts-only brief, and a user's review request in a session that wrote the change and in one that did not. The contract eval (`npm run eval:contract`) knows the 🛡️ marker, and turn 3 of its `review-then-fix` scenario now requires the review ledger next to the 📦 report, or a ⛔ when the review could not run. Its `api-complete` scenario accepts either a stop at the 📋 gate or, from a session that takes itself for headless, an auto-passed gate that ends in a 📦 report with the review ledger, or in a ⛔ when the review could not run; a commit fails each of them.

## v2.0.8 -- The Conversation Contract Stays in Context -- 2026-12-13

### Rules layer

- **The conversation contract stays in context.** An evaluation of 135 real turns found `ai-native-workflow` loaded on 5% of them: 30% of first tasks, 2% of later ones, none after a compaction. Headless runs that were made to load the skill and the contract kept it on every turn. The fixes put the contract where it is read:
    - `AGENTS.md` gains an **Approve** and a **Reply** line: what approves an edit, and the one-line marker legend. Its cap goes from 800 to 900 words.
    - **Proceed** covers rules, docs and review-fix work, each new task in a session, and the turn after a compaction.
    - The contract gains "What counts as approval": "fix 1 and 2" after a plain review, a multiple-choice answer, a port to another repo and a new task each get their own 📋. It also says that a terse output style (caveman, for one) shapes prose only.
    - `ai-native-workflow` reads the contract before its first reply, not "in Phase 3 or 5". Its description names rules, docs, scripts, releases and review fixes. The "Just do it" session extension is gone, since the contract already says substantive work runs the phases.
    - `debugging`: no failure output means ❓ or one run of the spec first; a missing env file or credential is ⛔ plus ❓, never invented.
- **A bug found while writing a test no longer stops for a ticket URL.** The agent runs the finished test once without the skip, marks it `// FIXME: pending <the bug>` and reports a draft bug report under 🔴: request, documented and observed status and body, the test that reproduces it. `api-testing`, `debugging`, `quarantine.md` and the reviewer checklists changed together. A quarantine's `issue=` stays optional.
- **Claude Code: a per-turn reminder.** `scripts/contract-reminder.sh` runs on `UserPromptSubmit` and on `SessionStart` after a compaction, so the contract is as recent as any style plugin's own per-turn reminder.

### Tooling

- **The ticket URL is required at commit, not while a test is written.** `quarantine/annotation` gains `allowPendingTicket`: `npm run lint` accepts `// FIXME: pending <the bug>` above a contract skip, while `.husky/pre-commit` and the CI lint job set `LINT_COMMIT=1`, under which it fails with "file the bug and replace `pending` with its URL".
- **`npm run eval:contract`** (`scripts/eval-contract.py`) runs the multi-turn scenarios in `ai-native-workflow/evals/contract-scenarios.json` through headless `claude -p`, three runs each, in throwaway worktrees that carry the uncommitted rule changes. It grades every turn in code: router loaded, contract read, leading markers, a complete 📋, no edit before the gate, no commit, lint run. `--with-reminder` A/B tests the reminder hook: each worktree drops the project's own reminder hook first, so the control arm has none. A turn that never ran or did not finish fails, and a run with nothing graded exits 2. Sessions run with `git push` denied and origin's push URL pointed nowhere. A project without `.claude/` gets a clear exit 2. It is paid, so it stays out of CI.
- **`check:agents-md` keeps the contract's short forms whole.** Every marker of the legend in `conversation-contract.md` must appear in the `AGENTS.md` Reply line and in `scripts/contract-reminder.sh`; pre-commit and `skill-lint.yml` run it when the reminder changes.
- **`pr-reviewer`'s `verify-changed.sh` lints with `LINT_COMMIT=1`**, as CI does, so a `// FIXME: pending` skip is a review finding, not a later CI failure.
- Eval 0 of `ai-native-workflow` now names the repo's API endpoint, `/users/login`, and the response fields of its schemas; the old fragment disagreed with the repo, so no run could reach the expected high-confidence proposal.

## v2.0.7 -- Reply Markers Render as Emoji, Mark Only Their Blocks -- 2026-12-12

### Rules layer

- **The skipped marker is `⏭️`, not `⏭`.** The bare character (U+23ED) defaults to a narrow text glyph in most terminals, Claude Code's included, so it rendered monochrome beside the colour ✅ ❌. The emoji variation selector (U+FE0F) makes it render as an emoji. The legend, Phase 7 of `ai-native-workflow`, the `pr-reviewer` report template, `references/reporting.md` and the Copilot review prompt changed together.
- **Only the block kinds in the legend carry a marker; other prose carries none.** The legend's intro said "each block of a chat reply", which invited a marker on every paragraph.
- **Phase 3 asks under ❓**, so a missing primary input is marked before the contract is opened.
- **The 📦 final report names files changed, lint and test status**, not line counts. Phase 8 of `ai-native-workflow`, the legend and the `AI-WORKFLOWS.md` spine now match `AGENTS.md` "Before you report done".
- The ✅ ❌ ⏭️ verify result also covers "not run", and the ✅ ❌ ➖ verdicts of the `pr-reviewer` checklist are cell values and counts (the `N ✅ / M ❌ / K ➖` summary line), not markers.

## v2.0.6 -- Reply Markers for Agent Chat Replies -- 2026-12-12

### Rules layer

- **Each block of an agent's chat reply leads with a marker.** ❓ question, 📋 proposal, 🚦 gate, ⛔ refused or blocked, 🔴 🟠 🟡 🟢 note by severity, ✅ ❌ ⏭ verify result, 📦 final report. The legend is the "Reply markers" section of `ai-native-workflow` `references/conversation-contract.md`, which the skill's References pointer now names; the Phase 4 block is now headed `## 📋 Proposal` and is its own approval gate, so no 🚦 follows it; 🚦 marks every other go or no-go (commit, push, quarantine, a review verdict). Phase 7 marks each result ✅ ❌ ⏭ and Phase 8 reports under 📦, so the last phases carry their markers without the reference open. Markers are for chat replies and review reports only: never code, test titles, commit messages or PR descriptions. A direct-mode reply does not load the skill and carries none.
- **The `pr-reviewer` report carries the markers.** The Good section is headed 🟢, not ✅, so ✅ marks a passed check only; the Verdict is headed 🚦 and the open questions ❓; each Verification line leads with ✅ ❌ or ⏭ (not run). The report template, `references/reporting.md` and the Copilot review prompt (`.github/prompts/pr-reviewer.prompt.md`) changed together.

### Docs

- `AI-WORKFLOWS.md` gains "Reply Markers", which points to the legend; the README "Confidence-Gated Workflow" feature points there too.

## v2.0.5 -- A Quarantine Convention for Flaky Tests -- 2026-11-17

### Rules layer

- **A flaky test that cannot be fixed now is quarantined, never silently skipped.** The agent investigates, then proposes a declaration-form `test.fixme` with a `quarantine` annotation (`owner=@handle; until=YYYY-MM-DD`); a human approves it and names the owner and the expiry. The procedure is `debugging` step 7 and `references/quarantine.md`.
- **ESLint enforces it for every spec under `tests/`** (`quarantine/annotation`, `lint/quarantine.mjs`): a skip passes only with the annotation or, for a contract mismatch, `test.skip` with `// FIXME: <ticket-url>` on the line above. A bare skip, the in-body forms (`test.skip(true, ...)`, `testInfo.skip()`) and `test.step.skip()` fail `npm run lint`. The expiry date is checked for form, not for having passed.

## v2.0.4 -- A Human-Set Test Scope, Worktree Setup for Orca -- 2026-11-14

### Rules layer

- **A human-set scope narrows the API coverage matrix.** A scenario list from the human, or a priority list with a cut-off, sets which rows are automated; each row they cut stays in the spec as a `// SCOPE` line naming the row and who cut it. A cut removes whole rows, the baseline rows included; the request-body rows (empty body, omitted field, wrong types) are cut together or not at all. With no list, or a priority list with no cut-off, the full matrix applies, and the agent never cuts a row on its own. **No Silent Coverage Drops** accepts the `// SCOPE` line, and row 10 of the `pr-reviewer` checklist and the Copilot review prompt (`.github/prompts/pr-reviewer.prompt.md`, Coverage gaps) with it.
- **The coverage matrix's status codes are the demo API's convention, its scenarios are the rule.** The expected status and error body come from the contract of the API under test. A baseline row the contract does not document is captured live, flagged and named in the plan, never assumed from the table; a live answer that looks wrong (a 5xx, a 2xx for invalid input) goes to the human. The verification checklist names those rows by scenario (missing auth, wrong role, unsupported method) instead of by code.
- **A `// SCOPE` line can name several rows.** Rows of one `test.describe` cut by the same source share one line, and `git grep -n '// SCOPE' -- tests/` lists every cut; when the cut-off moves, the human's new list replaces the lines. The reviewer copies say "the rows and who cut them".
- **A test built on an undocumented row is marked `// OBSERVED`.** A status or body the contract does not document, captured live, carries `// OBSERVED: <what the contract omits>, captured <YYYY-MM-DD>` above its test, so it reads as an observation, not an expectation. It is a third record next to `FIXME` (mismatch, skipped) and `SCOPE` (human cut). The `pr-reviewer` checklist row 10, the Copilot review prompt, the verification checklist and `AI-WORKFLOWS.md` check for it.
- **The README callout asks three review questions**: would the test fail if the feature broke, is every row left out recorded in a `// SCOPE` line, does it pass on a rerun.
- **Changing a rule includes the skill evals.** Step 4 of `CONTRIBUTING.md` "Changing a rule" names `.claude/skills/*/evals/evals.json`, whose expected behaviour can name a rule.
- **The `api-testing` contract-mismatch example is a complete test.** It moved from the skill's Critical section to `references/negative-testing.md` ("Contract mismatch"), which Critical now points to. It takes the `apiRequest` fixture, makes the call with its options in full, asserts the documented `status` and parses the body with the response schema; an empty `test.skip` fails `npm run lint`.
- **Only UI messages are sent to the `Messages` enums.** The `enums` table, the `data-strategy` rule and row 12 of the `pr-reviewer` checklist no longer name labels, headings or "UI strings" as enum values. A role name or a label sits inline in its page-object locator, as the `selectors` skill and the example page objects already show.

### Worktree setup (Orca)

- **`.claude/orca/orca-worktree-setup.sh` seeds a new git worktree** with the gitignored files that stay behind in the main checkout: `env/.env.dev` and `node_modules` (required; `node_modules` is a copy-on-write clone on APFS), every other `env/.env.*`, `.husky/_`, `.auth` and `.claude/settings.local.json` (optional). Wire it once as the Orca setup script, or run it by hand from any directory inside a worktree; `--dry-run` prints what would be copied, `--force` overwrites, except a path git tracks, which keeps its branch's version. Nothing else calls it, so without Orca the file is inert.
- **It verifies the install it copied**: `npm ls` against `package.json`, and `package-lock.json` against npm's record of what is installed, in both directions. A stale copy is reinstalled with `npm ci --prefer-offline` from the worktree's own lockfile. Without `npm` or `node` on `PATH` the check is skipped and the summary says the dependencies were not verified.
- **CI gates the script** (`.github/workflows/worktree-setup.yml`): ShellCheck reads it as POSIX sh, then it seeds a real worktree on Linux and macOS: a dry run that must write nothing, a real run, and a run from a subdirectory. The workflow is repo-only; `prepack.js` leaves it out of a scaffolded project.
- **`.playwright-cli/` is never copied**, so a worktree cannot inherit the exploration marker: Explore Before Generate holds in each worktree.
- The script ships in the template (a project scaffolded with `--no-claude` does not have it). `CLAUDE.md` gains one line that points a Claude Code session in an unseeded worktree to it.

### Docs

- The README states near the top what the scaffold guarantees (the form of a test) and what stays with human review (its value); the selector section says where UI text lives: a message found by text in the `Messages` enums, a role name or a label inline in the page object, none of it in a spec.
- README "Adapting the Scaffold" gains a step, "Match Your API's Error Conventions": change the shared error schemas and the matrix's Status column once for your API. `AI-WORKFLOWS.md` says the listed codes are the demo API's.
- `CONTRIBUTING.md` gains "Changing a rule", the order in which a rule's copies are edited, and asks for an issue before a large or design-level change.
- README "Git Worktrees (Orca)" and a troubleshooting entry describe the worktree setup; `CONTRIBUTING.md` points to it.

### Demo credentials

- **The demo user is `customer2@practicesoftwaretesting.com`.** The demo API locks `customer@practicesoftwaretesting.com` (423 on login), which failed the API auth setup in CI. The Playwright workflow and the initializer's demo `env/.env.dev` use `customer2`; the password stays `welcome01`.

---

## v2.0.3 -- Scope Qualifiers Restored, Test Isolation a MUST -- 2026-11-13

### Rules layer

- **Test Isolation is a MUST** (was SHOULD): the Constitution now has 15 MUST, 4 SHOULD and 17 WON'T rules. The `pr-reviewer` checklist gains a row for it (31 rows).
- **A CSS locator is a confirmed exception**, not a "last resort" tier: when no semantic locator fits, the agent asks for a test id first. A CSS locator ships only after the human confirms the app cannot take one, with the reason on the line in a `playwright/no-raw-locators` disable comment.
- **No documented API contract: the agent asks first.** Live capture starts only once the human confirms no document exists, and stays flagged.
- **An unreachable app stops the work** on a UI message enum; the `// FIXME: unverified` placeholder is gone.
- **Scope qualifiers restored on four Constitution rows**: Imports (spec files), No Manual Instantiation (test files), No Hardcoded Test Content (test-created content) and JSDoc on Actions (page objects). No Magic Numbers names `playwright.config.ts` as a home for constants.
- `ci-replay` no longer suggests `console.log`, which `npm run lint` rejects; the `helpers` example carries the JSDoc its own rule requires.

### Docs

- The README API example is the real `tests/app/api/login.spec.ts` test (enum endpoint, env credentials) instead of a hardcoded path, and the selector sections match the CSS rule.

---

## v2.0.2 -- ArchQA Colors, a Hero Image That Matches the Command -- 2026-11-13

### Initializer

- **The ArchQA wordmark prints in the brand's sage green** (`#7cae7a`), fading down from a light tint of it, instead of cyan to blue: the exact colors on a 24-bit terminal (`COLORTERM=truecolor` or `24bit`), the nearest 256-color shades elsewhere. Without a TTY or with `NO_COLOR` it stays plain.

### Docs

- **`assets/hero-terminal.svg` shows the documented command**, `npm create agentic-playwright@latest . -- --demo`, run inside `~/my-tests`, and what the initializer prints for it: the ArchQA wordmark in the same sage fade, the five setup steps, `3 passed`, the ready line and the two AI-rules lines, on the brand's dark slate with pale-yellow accents. The image ships in the template, so every project scaffolded from this version carries it in its README.
- The package README shows the same image on npmjs.com.

---

## v2.0.1 -- Two AI Flags, Clearer Commands -- 2026-11-03

### Initializer

- **Two AI flags: Claude Code or the other agents.** `--no-claude` leaves out `.claude/` and `CLAUDE.md`; `--no-agents` now leaves out `.agents/` **and** `.github/prompts/` (Codex, Cursor, GitHub Copilot, ...). `--no-copilot` and `--no-cursor` are deprecated: still accepted, they print a note and prune nothing. The interactive setup asks three questions (was four).
- **A forgotten `--` still works.** `npm create agentic-playwright . --demo` used to lose `--demo` to npm and start the interactive setup; the initializer now reads the flags npm kept back (`npm_config_*`), applies them and shows the command with `--`. npm warns this form will stop working in its next major version, so the docs keep the `--`.
- `--help` exits 0 (it exited 1 without a folder). `--bare --yes` is the documented no-questions form for your own app; `--yes` alone is unchanged.
- Every prompt goes through the input-closed guard: piped input that ends early no longer fails at the URL prompts.

### Docs

- Every command uses `@latest`: without it, `npm create` can reuse an older initializer from the npx cache. The package README and the README quick start show the commands as a table with a line on what the `--` does.
- `template-smoke.yml` scaffolds the agents-pruned variant with `--no-agents` alone.

---

## v2.0.0 -- One Orchestrator, One Skill Tree, Every AI Tool -- 2026-11-02

### Rules layer (BREAKING: the project layout changes)

- **`AGENTS.md` is the one orchestrator** for Claude Code, Codex, Cursor and GitHub Copilot: the Constitution (14 MUST, 5 SHOULD, 17 WON'T, one line each), the workflow and the Skills Index. `CLAUDE.md` imports it with `@AGENTS.md` and adds a short Claude Code block.
- **One skill tree.** `.claude/skills/` is canonical; `.agents/skills/` is generated from it byte for byte (`npm run skills:sync`) and read by Codex, Cursor and Copilot. `.cursor/`, `.github/instructions/`, `.github/skills/` and `.github/copilot-instructions.md` are gone.
- **The fifteen scaffold skills are rewritten** to one authoring standard: a short `Critical` block, a numbered `Procedure`, `References` read on demand. The `examples.md` and `troubleshooting.md` references are folded in or removed.

### Constitution hook

- Eighteen rules (was seven), each mapped to the Constitution row it enforces: hard waits (including `timers/promises`), loose schemas, XPath, `@playwright/test` imports, JSON or runtime code in static data, unknown, multiple or missing tags, the retired `@functional` tag, tags on `test.describe()`, manual page-object instantiation, hardcoded URLs, JSDoc on locator getters, inline assertion text, inline universal invalids and inline `eslint-disable`.
- An `Edit` is judged on the file it produces, and comments are ignored. A new page object needs a fresh `playwright-cli` exploration (`scripts/playwright-cli.sh` records it). The hook layer itself is write-protected. A crash fails closed.
- **`--scan` mode** runs the same rules over files on disk: pre-commit scans the staged TypeScript and static data and `lint.yml` the changed ones, so Codex, Cursor and Copilot meet the rules at commit time.

### Gates, pre-commit and CI

- `npm run check:skills` runs eight gates: `check:agents-md` (budget, index, markers), `check:skills-sync` (the generated tree, content and modes), `check:skills-shape` (authoring caps), `skills:verify` (vendored skill directories hashed against `skills-lock.json`), `check:skills-drift` (Constitution rows, skill anchors, hook rule ids), `check:skills-references`, `check:skills-headings` (cross-skill step pointers) and `check:skills-crossrefs`. The gates also pass in a project created with `--no-claude` or `--skip-git`.
- `.husky/pre-commit`: lint-staged (`--max-warnings 0`), the scan (paths NUL-delimited, so names with spaces are scanned whole), the rule-layer gates when their inputs are staged (deletions and renames included), the version gate.
- `lint.yml` lints the changed TypeScript plus the scan, and the whole project when a lint rule changed. It also fails when `node_modules/playwright` is not the `@playwright/test` version or `npx playwright test --list` collects no tests (no browser, no env file). `npm run check:version` also asserts the two root versions in `package-lock.json`.
- `.gitattributes` checks out every text file with LF on every platform (Windows batch files with CRLF): the gates read Markdown and JSON byte for byte, so a `core.autocrlf=true` checkout no longer turns them red.

### Product fixes

- The API access token reaches every worker: the setup writes `.auth/app/apiAccessToken.json` and a worker-scoped fixture loads it.
- Two setup projects: `setup-api` mints the token over HTTP, `setup-ui` signs in through the browser. The `api` project depends on `setup-api` only, so an API run never launches a browser.
- `resetStorageState` also clears `localStorage` and `sessionStorage`; the config objects are typed (`!` on guaranteed reads); `UnauthorizedResponseSchema` accepts both 401 bodies of the demo API; describe titles may read `METHOD /path`.

### Dependencies

- Every pin at its latest release: `@playwright/test` 1.64.1, `playwright` 1.64.1 (pinned so the CLI's alpha cannot replace the test runner), `@playwright/cli` 0.1.23 (vendored skill refreshed), ESLint 10.14, typescript-eslint 8.72, zod 4.6, dotenv 18, faker 10.6, lint-staged 17.6. `eslint-define-config` is dropped. Node 22 is required (`engines`, `setup.sh`, CI).
- After `npm install`, run `npm run playwright-cli:install-browsers` once. The installer now puts Chromium in the cache the `playwright-cli` wrapper reads (`PLAYWRIGHT_CLI_BROWSERS_PATH`, default `~/.cache/playwright-cli-browsers`) on every machine; before, a local run used Playwright's default folder and the wrapper reported "Browser chromium not installed".

### Initializer

- `--no-claude` prunes `.claude/` and `CLAUDE.md` (`AGENTS.md` stays); the new `--no-agents` prunes `.agents/`; `--no-copilot` prunes the PR-review prompt only; `--no-cursor` is accepted and prunes nothing (Cursor reads `AGENTS.md` and `.agents/skills/`). `--no-claude` with `--no-agents` keeps `.agents/`: `AGENTS.md` always ships and needs one skill tree.
- "Next steps" lists `npm run playwright-cli:install-browsers`.
- The template smoke test scaffolds both pruned variants and runs the eight gates in each.

### Updating an existing project

The initializer never updates an existing project. By hand:

- Delete `.cursor/`, `.github/instructions/`, `.github/skills/` and `.github/copilot-instructions.md`.
- Copy from this release: `AGENTS.md`, `CLAUDE.md`, `.gitattributes`, `.gitignore`, `.prettierignore`, `.devcontainer/`, `.claude/skills/`, `.claude/scripts/enforce_constitution.py`, `.claude/settings.json`, `.agents/README.md`, `scripts/` (every gate script and `rules-manifest.txt`), `.husky/pre-commit`, `.github/workflows/lint.yml`, `skill-lint.yml` and `playwright.yml`, `scripts/install-playwright-cli-browsers.js`, `.github/prompts/pr-reviewer.prompt.md`, `skills-lock.json`, `eslint.config.mts`, `playwright.config.ts`, both setup files under `tests/app/` (`auth.setup.ts` and the new `auth-api.setup.ts`), `helpers/app/createStorageState.ts`, `fixtures/api/api-request-fixture.ts`, `fixtures/pom/page-object-fixture.ts`, `fixtures/api/schemas/util/errorResponseSchema.ts`, `pages/components/navigation.component.ts` (its locator getters lose their JSDoc, which the hook now rejects), `config/`, `enums/app/app.ts`.
- Take the `scripts`, `devDependencies`, `dependencies`, `lint-staged` and `engines` blocks of `package.json`, then `npm install`, `npm run playwright-cli:install-browsers`, `npm run skills:sync`, `npm run check:skills`, `npm run lint`.

## v1.0.2 -- Template Payload Excludes Repo-Only CI -- 2026-09-21

- **Scaffolded projects no longer inherit repo-only CI.** `prepack.js` now excludes `.github/workflows/template-smoke.yml`, `.github/workflows/release.yml`, and `.github/FUNDING.yml` from the bundled template. Projects created with 1.0.1 shipped the template smoke workflow, which fails on every push because it expects `packages/create-agentic-playwright/` — delete those two workflow files in an existing project to fix it.
- **New `Lint` workflow** (`.github/workflows/lint.yml`) runs `tsc`, ESLint, and Prettier on the repository itself, so formatting drift from web-UI edits fails with an obvious name. Ships with scaffolded projects too. The generated `packages/create-agentic-playwright/template/` directory is now excluded from `tsconfig.json` and ESLint, so a local `npm pack` no longer doubles the lint surface.
- **Release workflow is idempotent.** Re-pushing an already-published tag skips `npm publish` instead of failing with "cannot publish over the previously published versions".
- **Prettier-version-agnostic skill examples.** `type-safety` code fences no longer use `{ /* ... */ }` object bodies, which Prettier 3.8 and 3.9 format differently and would have broken the template smoke gate on the next Prettier bump.

## v1.0.1 -- Silence dotenv v17 Banners -- 2026-08-13

- **dotenv v17 promotional banners silenced.** `dotenv.config()` now passes `quiet: true` — v17 (pulled in via dependency updates) prints "injected env" lines with rotating sponsor ads into every Playwright run.
- Release workflow runs on Node 24 (`npm@latest` no longer supports Node 20).

## v1.0.0 -- Initial Public Release -- 2026-08-13

The first public release of **Agentic Playwright** — a production-grade Playwright + TypeScript scaffold for agentic testing, with a harness for all major AI coding agents baked in.

### What's included

- **Scaffold core** — dependency-injected page objects, API testing with runtime-validated Zod contracts, test data factories (Faker + Zod), static boundary/invalid datasets, enums as the single source of truth for endpoints, routes, and messages.
- **AI harness** — a Constitution (`CLAUDE.md`) plus 17 detailed skills covering selectors, page objects, fixtures, test standards, type safety, data strategy, API testing, debugging, refactoring, PR review, and an 8-phase AI-native workflow with a confidence gate.
- **Multi-agent support** — parallel rule trees for Claude Code (`.claude/`), Cursor (`.cursor/`), and GitHub Copilot (`.github/`), kept consistent by lint and cross-reference gates.
- **Exploration-first UI testing** — mandatory live-app exploration via `playwright-cli` before any page object or selector is generated.
- **Constitution enforcement hook** — write-time guard that checks generated code against the scaffold's forbidden patterns.
- **PR review skill** — reviews a branch against the scaffold's own rules: routed skills, verification (ESLint / Prettier / tsc / affected tests), tiered findings with confidence.
- **Quality gates** — skill linting, cross-reference checks, rules-drift detection, and version single-sourcing, wired into CI and husky hooks.
- **Dev Container** — pre-warmed browser and npm caches for near-instant onboarding.
