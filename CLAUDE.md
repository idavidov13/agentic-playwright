@AGENTS.md

## Claude Code only

- `.claude/skills/` is the canonical skill tree; every other skill tree is generated from it. Edit a skill here only.
- `.claude/settings.json` wires the hooks. **PreToolUse `enforce_constitution.py`** (Write, Edit, MultiEdit) blocks a mechanical Constitution violation before the file is written and names the rule; fix the content, never the hook.
- **UserPromptSubmit** and **SessionStart** (matcher `compact`) run `scripts/contract-reminder.sh`, so the conversation contract is restated every turn and after a compaction, next to any style plugin's own reminder.
- Status line: `.claude/settings.local.json` runs `python3 .claude/scripts/status_line.py` (per user; README "Claude Code Custom Status Line").
- `.claude/scripts/`, `.claude/agents/`, `.claude/settings.json`, `.claude/settings.local.json` and `.playwright-cli/` are protected paths: the hook refuses an agent write there, so describe the change to the human, who applies it.
- `.claude/agents/change-reviewer.md` is the reviewer of workflow Phase 8 (`ai-native-workflow`, `references/review-loop.md`): spawn it by name with the review brief, never another agent type, never with a tool or model override. No hook guards its shell or the connector (MCP) tools it keeps; its read-only limits are its tool list and its prompt.
- A new `*.page.ts` or `*.component.ts` file under `pages/` needs a fresh `playwright-cli` exploration marker (`.playwright-cli/.last-explored`, touched by `scripts/playwright-cli.sh`, 240 minutes max); explore first, then write.
- A git worktree without `env/.env.dev` or `node_modules`: run `sh .claude/orca/orca-worktree-setup.sh` (seeds it from the main checkout; README "Git Worktrees (Orca)"). It never copies `.playwright-cli/`; explore again in the worktree.
