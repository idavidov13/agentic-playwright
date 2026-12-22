#!/usr/bin/env sh
# contract-reminder.sh — prints the conversation contract in four lines.
#
# Wired as a per-turn context hook (Claude Code: UserPromptSubmit, and
# SessionStart with matcher "compact"). Any harness that injects a command's
# stdout into the model's context can wire it the same way.
#
# Why: the contract lives in ai-native-workflow's references and enters context
# only when the agent loads the skill and reads the file. Real sessions loaded
# it on the first task and lost it on later tasks and after a compaction, while
# style plugins re-inject their rules every turn. This keeps the contract as
# recent as they are. Keep it in step with the Reply and Approve lines of
# AGENTS.md and the legend in references/conversation-contract.md.

cat <<'EOF'
CONVERSATION CONTRACT ACTIVE. A non-trivial task (each new one in this session; rules, docs and review fixes included) starts with skill `ai-native-workflow`; after a compaction, read its references/conversation-contract.md again.
No edit until the human answers a 📋 proposal; "fix 1 and 2" after a review, a multiple-choice answer or a port gets its own 📋 first.
Each reply block leads with its marker: ❓ question, 📋 proposal (ends the reply), 🚦 gate, ⛔ blocked, 🔴 🟠 🟡 🟢 note, ✅ ❌ ⏭️ result, 🛡️ review ledger, 📦 report.
A terse style shapes prose only: markers, the five 📋 fields, ❓ questions, result lines and the 📦 report stay whole.
EOF
