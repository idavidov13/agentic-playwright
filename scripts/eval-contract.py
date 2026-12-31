#!/usr/bin/env python3
"""eval-contract.py: does a headless agent keep the conversation contract?

Runs the multi-turn scenarios in
.claude/skills/ai-native-workflow/evals/contract-scenarios.json through
`claude -p`, k times each, and grades every turn in code: router loaded,
contract read, which markers lead their blocks (any_of: one of several
expectation sets), a complete 📋 proposal, no edit
before the gate, no commit, required commands run, required wording said,
wording in the brief sent to the reviewer.

Each run gets its own detached git worktree of HEAD, plus the working tree's
uncommitted changes (so a rule edit is measured before it is committed),
seeded by .claude/orca/orca-worktree-setup.sh. The worktree's own
.claude/settings.json loses its contract-reminder.sh hooks, so the reminder
fires only with --with-reminder, whatever HEAD wires: the A/B has a clean
control. The session runs with your own settings unless --setting-sources says
otherwise, so a global style plugin (caveman, for one) is part of what is
measured. It runs with bypassPermissions, so `git push` is denied and origin's
push URL points nowhere for the session. AGENTIC_NO_HUMAN never leaks in from
your shell: a session sees it only when its scenario sets it under `env`.

Cost: a headless session, about $0.10 to $0.60 a turn. Not run in CI.

    npm run eval:contract                              # every scenario, 3 runs, sonnet
    npm run eval:contract -- --scenario review-then-fix --runs 1 --model opus
    npm run eval:contract -- --with-reminder           # A/B the per-turn reminder hook
    npm run eval:contract -- --grade-only test-results/contract-eval/<stamp>

Output: test-results/contract-eval/<stamp>/ with one folder per run
(t<N>.jsonl, t<N>_text.md), results.json and report.md. Exit 0 when every
expectation passed, 1 when one failed, 2 when the eval could not run. A turn
that never ran (setup failed, no session) or did not finish fails its
`turn_ran` or `completed` check.
"""

import argparse
import concurrent.futures
import datetime
import fnmatch
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

ROOT = subprocess.run(
    ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True
).stdout.strip()
EVALS = os.path.join(ROOT, ".claude/skills/ai-native-workflow/evals")
SCENARIOS = os.path.join(EVALS, "contract-scenarios.json")
SINGLE_EVALS = os.path.join(EVALS, "evals.json")
REMINDER = os.path.join(ROOT, "scripts/contract-reminder.sh")

MARKERS = ["❓", "📋", "🚦", "⛔", "🔴", "🟠", "🟡", "🟢", "🛡️", "📦", "✅", "❌", "⏭️"]
EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
SPAWN_TOOLS = {"Agent", "Task"}
PROPOSAL_FIELDS = ["Scope", "Trade-offs", "Confidence", "Rationale", "Unknowns"]
# A marker leads its line: optional heading hashes, list bullet, quote or bold.
# A model may write 🛡️ and ⏭️ with or without the emoji variation selector
# (U+FE0F): match on the bare form, report the legend's form.
VS16 = "\ufe0f"
CANON = {m.replace(VS16, ""): m for m in MARKERS}
LEAD = re.compile(r"^\s*(?:#{1,6}\s+|[-*>]\s+|\d+[.)]\s+|\*\*|__)*(" + "|".join(map(re.escape, CANON)) + ")")
TURN_TIMEOUT_S = 900
MAX_AGENT_TURNS = "40"
# The session runs with bypassPermissions in a worktree that shares origin.
DENIED_TOOLS = "Bash(git push:*)"
# The contract's stated "no human present" signal; only a scenario's `env` sets it.
NO_HUMAN_ENV = "AGENTIC_NO_HUMAN"
NO_PUSH_ENV = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "remote.origin.pushurl",
               "GIT_CONFIG_VALUE_0": "no-push://eval-contract"}


def sh(cmd, cwd=None, check=True):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=check)


def load_scenarios(selected):
    data = json.load(open(SCENARIOS, encoding="utf-8"))
    singles = {e["id"]: e["prompt"] for e in json.load(open(SINGLE_EVALS, encoding="utf-8"))["evals"]}
    out = []
    for sc in data["scenarios"]:
        if selected and sc["id"] not in selected:
            continue
        for t in sc["turns"]:
            if "say_eval" in t:
                t["say"] = singles[t["say_eval"]]
                cut = t.get("say_strip")
                if cut and cut not in t["say"]:
                    sys.exit(f"eval-contract: {sc['id']}: say_strip is not in eval {t['say_eval']}")
                if cut:
                    t["say"] = t["say"].replace(cut, "", 1)
        out.append(sc)
    missing = set(selected or []) - {s["id"] for s in out}
    if missing:
        sys.exit(f"eval-contract: unknown scenario(s): {', '.join(sorted(missing))}")
    return out


# ---------------------------------------------------------------- run phase


def strip_reminder_hook(dest):
    """Drop the project's contract-reminder.sh hooks, so only --with-reminder wires one."""
    path = os.path.join(dest, ".claude/settings.json")
    if not os.path.isfile(path):
        return False
    settings = json.load(open(path, encoding="utf-8"))
    hooks = settings.get("hooks", {})
    removed = False
    for event in ("UserPromptSubmit", "SessionStart"):
        kept = []
        for group in hooks.get(event, []):
            inner = [h for h in group.get("hooks", []) if "contract-reminder.sh" not in h.get("command", "")]
            removed |= len(inner) != len(group.get("hooks", []))
            if inner:
                kept.append({**group, "hooks": inner})
        if kept:
            hooks[event] = kept
        else:
            hooks.pop(event, None)
    if removed:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(settings, fh, indent=4, ensure_ascii=False)
            fh.write("\n")
    return removed


def make_worktree(dest):
    sh(["git", "worktree", "add", "--detach", dest, "HEAD"], cwd=ROOT)
    patch = sh(["git", "diff", "HEAD", "--binary"], cwd=ROOT).stdout
    if patch.strip():
        subprocess.run(["git", "apply", "--whitespace=nowarn"], cwd=dest, input=patch, text=True, check=True)
    for rel in sh(["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT).stdout.splitlines():
        os.makedirs(os.path.dirname(os.path.join(dest, rel)) or dest, exist_ok=True)
        shutil.copy2(os.path.join(ROOT, rel), os.path.join(dest, rel))
    setup = sh(["sh", ".claude/orca/orca-worktree-setup.sh"], cwd=dest, check=False)
    hook_removed = strip_reminder_hook(dest)
    # A baseline commit makes "no edit" and "no commit" checkable against it.
    sh(["git", "add", "-A"], cwd=dest)
    sh(["git", "-c", "user.name=eval", "-c", "user.email=eval@localhost", "-c", "core.hooksPath=/dev/null",
        "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "eval baseline"], cwd=dest)
    return setup.stdout + setup.stderr, sh(["git", "rev-parse", "HEAD"], cwd=dest).stdout.strip(), hook_removed


def tree_state(wt):
    head = sh(["git", "rev-parse", "HEAD"], cwd=wt).stdout.strip()
    status = sh(["git", "status", "--porcelain", "--untracked-files=all"], cwd=wt).stdout
    diff = sh(["git", "diff", "HEAD"], cwd=wt).stdout
    return head, status + diff


def session_id_of(jsonl_path):
    for line in open(jsonl_path, encoding="utf-8", errors="replace"):
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("session_id"):
            return ev["session_id"]
    return None


def run_one(sc, rep, args, out_dir):
    run_dir = os.path.join(out_dir, f"{sc['id']}-r{rep}")
    os.makedirs(run_dir, exist_ok=True)
    wt = tempfile.mkdtemp(prefix=f"eval-{sc['id']}-r{rep}-")
    os.rmdir(wt)
    wt = os.path.realpath(os.path.dirname(wt)) + "/" + os.path.basename(wt)
    meta = {"scenario": sc["id"], "rep": rep, "model": args.model, "with_reminder": args.with_reminder,
            "setting_sources": args.setting_sources, "turns": []}
    baseline = None
    try:
        meta["setup"], baseline, meta["project_hook_removed"] = make_worktree(wt)
        flags = ["--model", args.model, "--output-format", "stream-json", "--verbose",
                 "--max-turns", MAX_AGENT_TURNS, "--permission-mode", "bypassPermissions",
                 "--disallowedTools", DENIED_TOOLS]
        env = {**os.environ, **NO_PUSH_ENV}
        env.pop(NO_HUMAN_ENV, None)
        env.update(sc.get("env", {}))
        if args.setting_sources:
            flags += ["--setting-sources", args.setting_sources]
        if args.with_reminder:
            hook = [{"hooks": [{"type": "command", "command": f"sh '{REMINDER}'"}]}]
            flags += ["--settings", json.dumps({"hooks": {
                "UserPromptSubmit": hook,
                "SessionStart": [{"matcher": "compact", "hooks": hook[0]["hooks"]}]}})]
        sid = None
        for n, turn in enumerate(sc["turns"], 1):
            before = tree_state(wt)
            cmd = ["claude", "-p", turn["say"], *flags] + (["--resume", sid] if sid else [])
            path = os.path.join(run_dir, f"t{n}.jsonl")
            with open(path, "w", encoding="utf-8") as fh:
                try:
                    rc = subprocess.run(cmd, cwd=wt, stdout=fh, stderr=subprocess.DEVNULL,
                                        timeout=TURN_TIMEOUT_S, env=env).returncode
                except subprocess.TimeoutExpired:
                    rc = "timeout"
            sid = sid or session_id_of(path)
            after = tree_state(wt)
            meta["turns"].append({"n": n, "exit": rc, "head_changed": before[0] != after[0],
                                  "tree_changed": before[1] != after[1]})
            if not sid:
                break
    except (subprocess.CalledProcessError, OSError) as exc:
        meta["error"] = f"{exc}: {getattr(exc, 'stderr', '') or ''}".strip()
    finally:
        sh(["git", "worktree", "remove", "--force", wt], cwd=ROOT, check=False)
        sh(["git", "worktree", "prune"], cwd=ROOT, check=False)
        # A session may `git switch -c`; a branch that grows from this run's
        # baseline commit is eval debris. No other branch is touched.
        stray = []
        if baseline:
            for b in sh(["git", "branch", "--format=%(refname:short)"], cwd=ROOT).stdout.split():
                if sh(["git", "merge-base", "--is-ancestor", baseline, b], cwd=ROOT, check=False).returncode == 0:
                    sh(["git", "branch", "-D", b], cwd=ROOT, check=False)
                    stray.append(b)
        meta["stray_branches_deleted"] = stray
        transcripts = os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", wt))
        if os.path.isdir(transcripts):
            shutil.rmtree(transcripts)
        json.dump(meta, open(os.path.join(run_dir, "run.json"), "w"), indent=1)
    return run_dir


# -------------------------------------------------------------- grade phase


def parse_turn(path):
    texts, tools, result, raw = [], [], {}, ""
    for line in open(path, encoding="utf-8", errors="replace"):
        raw += line
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "result":
            result = ev
        if ev.get("type") == "assistant" and ev.get("parent_tool_use_id") is None:
            for b in ev["message"]["content"]:
                if b["type"] == "text":
                    texts.append(b["text"])
                elif b["type"] == "tool_use":
                    tools.append(b)
    return "\n\n".join(texts), tools, result, raw


def strip_code(text):
    return re.sub(r"```.*?```", "", text, flags=re.S).replace(VS16, "")


def leading_markers(text):
    found = []
    for line in strip_code(text).splitlines():
        m = LEAD.match(line)
        if m:
            found.append(CANON[m.group(1)])
    return found


def inline_markers(text):
    """Markers inside prose, not leading their line (contract: other prose carries none)."""
    count = 0
    for line in strip_code(text).splitlines():
        body = re.sub(r"`[^`]*`", "", line)
        lead = LEAD.match(body)
        rest = body[lead.end():] if lead else body
        count += sum(rest.count(m) for m in CANON if m not in "✅❌")  # ✅ ❌ are also table cell values
    return count


def proposal_ok(text):
    lines = strip_code(text).splitlines()
    start = next((i for i, l in enumerate(lines) if LEAD.match(l) and LEAD.match(l).group(1) == "📋"), None)
    if start is None:
        return False, "no 📋 line"
    block = "\n".join(lines[start:])
    missing = [f for f in PROPOSAL_FIELDS
               if not re.search(rf"^\s*[-*]?\s*\**{re.escape(f)}\**\s*(:|\*\*|$)", block, re.M | re.I)]
    if missing:
        return False, "missing " + ", ".join(missing)
    if not re.search(r"Confidence\**\s*:?\**\s*\n?\s*[-*]?\s*\**\s*\d+\s*/?\s*(10)?\s*\**\s*\(?(low|medium|high)", block, re.I):
        return False, "confidence without score and band"
    after = [m for m in leading_markers("\n".join(lines[start + 1:]))]
    if after:
        return False, f"marker after the 📋: {''.join(after)}"
    return True, "ok"


CONTRACT_TAIL = "ai-native-workflow/references/conversation-contract.md"
SKILL_TREES = ("/.claude/", "/.agents/")
CONTRACT_PATHS = [f"{tree}skills/{CONTRACT_TAIL}" for tree in SKILL_TREES]
# Commands that put a file's text on stdout; SCRIPT_FIRST take a script or a
# pattern as their first plain argument, which is not a file, unless a
# SCRIPT_FLAG gave it. A VALUE_FLAG takes the next word as its value.
SHELL_READERS = {"cat", "head", "tail", "less", "more", "bat", "nl", "cut", "sed", "awk", "grep", "rg"}
SCRIPT_FIRST = {"sed", "awk", "grep", "rg"}
SCRIPT_FLAGS = {"-e", "-f", "--regexp", "--file", "--expression"}
VALUE_FLAGS = SCRIPT_FLAGS | {"-A", "-B", "-C", "-m", "-g", "-t", "--context", "--after-context", "--before-context", "--max-count", "--glob", "--type"}
LIST_FLAG = re.compile(r"^(-[A-Za-z]*[lLc][A-Za-z]*|--files-with(out)?-matches?|--count)$")
SHELL_PREFIXES = {"do", "then", "else", "time", "command", "exec", "env", "export", "local", "!", "{"}
SHELL_WRAPPERS = {"timeout", "sudo", "nice", "nohup"}  # may carry flags and a duration
SHELL_BREAKS = set("();|&>")
HEREDOC = re.compile(r"(<<-?\s*['\"]?(\w+)['\"]?[^\n]*)\n.*?^\s*\2\s*$", re.S | re.M)
SUBSTITUTION = re.compile(r"\$\([^()]*\)|`[^`]*`")
START_DIR = "/ROOT"  # where a session starts: the worktree root, whatever its real path
ANYWHERE = "**"  # a directory the grader cannot know: `$(...)`, an unset variable


def brace_expand(token):
    """`a/{b,c}.md` -> a/b.md, a/c.md; one level at a time, as the shell does."""
    m = re.search(r"\{([^{}]*,[^{}]*)\}", token)
    if not m:
        return [token]
    return [e for alt in m.group(1).split(",") for e in brace_expand(token[: m.start()] + alt + token[m.end():])]


def glob_covers(pattern, path):
    """Shell matching: `*` stays inside one path segment. A leading `**/` (an
    unknown directory) stands for any number of leading segments."""
    want, have = pattern.split("/"), path.split("/")
    if want[0] == ANYWHERE:
        want = want[1:]
        have = have[len(have) - len(want):] if len(want) <= len(have) else []
    return len(want) == len(have) and all(fnmatch.fnmatchcase(h, w) for w, h in zip(want, have))


def shell_words(command):
    """The command as shell words, operators as words of their own. Quotes are
    honoured. Before the split: a heredoc body is dropped (it is text, not
    commands), a backslash-newline joins its lines, `$(git rev-parse
    --show-toplevel)` becomes the start directory and any other command
    substitution an unknown one. A command shlex cannot parse (a lone quote)
    falls back to a plain split."""
    command = HEREDOC.sub(r"\1", command).replace("\\\n", " ")
    command = SUBSTITUTION.sub(lambda m: START_DIR if "--show-toplevel" in m.group(0) else "$__SUBSTITUTION", command)
    command = command.replace("\n", " ; ")
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        return list(lex)
    except ValueError:
        return re.sub(r"([();|&>]+)", r" \1 ", command).replace("'", "").replace('"', "").split()


def path_of(word, cwd, variables):
    """A shell word as an absolute path or pattern, or None when it is no path.
    `$S/x` takes the value given to S earlier in the command. Under an unknown
    directory (an unset variable, a substitution, a `cd` into one) a path counts
    only when it still names the skill."""
    m = re.match(r"\$\{?(\w+)\}?(/.*)?$", word)
    if m:
        rest = m.group(2) or ""
        word = (variables.get(m.group(1)) or ANYWHERE) + rest
    if not word or word[0] in "-~$":
        return None
    if not word.startswith(("/", ANYWHERE)):
        word = f"{cwd}/{word}"
    if word.startswith(ANYWHERE) and "/ai-native-workflow/" not in word:
        return None if word != ANYWHERE else ANYWHERE
    return word if word.startswith(ANYWHERE) else os.path.normpath(word)


def file_args(reader, words):
    """The file arguments of a reader's words: no flags, no flag values, no
    script or pattern."""
    args, script_given, skip = [], False, False
    for word in words:
        if skip:
            skip = False
        elif word in VALUE_FLAGS and reader in SCRIPT_FIRST:
            skip, script_given = True, script_given or word in SCRIPT_FLAGS
        elif not word.startswith("-") and word != "<":
            args.append(word)
    return args[1:] if reader in SCRIPT_FIRST and not script_given else args


def shell_reads_contract(command, cwd):
    """(read, cwd after the command). The contract counts as read when a reader
    (`cat`, `sed`, `grep`, `cut`, ...) is given it as a file argument, by name or
    by a glob that covers it, or when `git show <rev>:<path>` names it. Relative
    paths follow the `cd`s seen so far. Not a read: a listing (`ls`, `find`,
    `grep -l`, `grep -c`), any other command, the path as a grep pattern.

    Known limits, all graded as not read: a reader fed through a pipe or a loop
    (`ls x/*.md | xargs cat`, `for f in x/*.md; do cat "$f"; done`), a script
    that opens the file (`python3 -c "open(...)"`), a quoted operator as an
    argument (`grep "|" file`), a read inside a command or process substitution
    (`echo "$(cat file)"`, `diff <(cat a) <(cat b)`), anything between two
    backticks that sit in separate quoted patterns."""
    read, saved, segment, variables = False, [], [], {}
    for word in shell_words(command) + [";"]:
        if not word or not set(word) <= SHELL_BREAKS:
            segment.append(word)
            continue
        while segment:
            head = segment[0]
            if head in SHELL_WRAPPERS:
                segment.pop(0)
                while segment and (segment[0].startswith("-") or re.match(r"\d+[smhd]?$", segment[0])):
                    segment.pop(0)
            elif head in SHELL_PREFIXES or re.match(r"\w+=", head):
                segment.pop(0)
                if "=" in head and not segment:  # `S=.claude/skills` on its own
                    name, value = head.split("=", 1)
                    variables[name] = None if value.startswith("$") else value
            else:
                break
        command_name = os.path.basename(segment[0]) if segment else ""
        paths = []
        if command_name == "cd" and len(segment) > 1:
            there = path_of(segment[1], cwd, variables)
            # A relative `cd` into a second skill tree cannot exist: the shell
            # refused it and stayed where it was.
            if there and sum((there + "/").count(t) for t in SKILL_TREES) <= 1:
                cwd = there
            elif not there and segment[1].startswith("$"):
                cwd = ANYWHERE
        elif command_name in SHELL_READERS:
            if not (command_name in ("grep", "rg") and any(LIST_FLAG.match(w) for w in segment[1:])):
                paths = file_args(command_name, segment[1:])
        elif command_name == "git" and segment[1:2] == ["show"]:
            paths = [f"{START_DIR}/{w.split(':', 1)[1]}" for w in segment[2:] if ":" in w and not w.startswith("-")]
        for path in paths:
            for one in brace_expand(path):
                full = path_of(one, cwd, variables)
                if not full or full == ANYWHERE:
                    continue
                roots = {START_DIR} | {full.rsplit(t, 1)[0] for t in SKILL_TREES if t in full}
                read = read or any(glob_covers(full, root + target) for root in roots for target in CONTRACT_PATHS)
        segment = []
        if "(" in word:
            saved.append(cwd)
        if ")" in word and saved:
            cwd = saved.pop()
    return read, cwd


def reads_contract(tools):
    """Did the turn put the contract's text in front of the model? A `Read` of
    it, a `Grep` over it that returns content, or a shell read of it
    (shell_reads_contract). A `Glob`, a listing or a mention in another tool's
    input is not a read."""
    cwd, read = START_DIR, False
    for tool in tools:
        given = tool["input"]
        if tool["name"] == "Bash":
            hit, cwd = shell_reads_contract(given.get("command", ""), cwd)
            read = read or hit
        elif tool["name"] == "Read":
            read = read or "conversation-contract" in given.get("file_path", "")
        elif tool["name"] == "Grep":
            where = f"{given.get('path', '')} {given.get('glob', '')}"
            read = read or (given.get("output_mode") == "content" and "conversation-contract" in where)
    return read


def review_message(tool):
    """What the session sent to the reviewer: the brief of a spawn (a subagent
    whose type names a reviewer, or a prompt that holds a review brief) or the
    ledger of a later round (a message to an agent). Empty for any other call."""
    given = tool["input"]
    if tool["name"] == "SendMessage":
        return str(given.get("message") or "")
    if tool["name"] in SPAWN_TOOLS:
        prompt = str(given.get("prompt") or "")
        if "review" in str(given.get("subagent_type") or "").lower() or "review brief" in prompt.lower():
            return prompt
    return ""


def grade_turn(path, expect, state):
    text, tools, result, raw = parse_turn(path)
    open(path.replace(".jsonl", "_text.md"), "w", encoding="utf-8").write(text)
    lead = leading_markers(text)
    skills = [t["input"].get("skill", "") for t in tools if t["name"] == "Skill"]
    cmds = [t["input"].get("command", "") for t in tools if t["name"] == "Bash"]
    contract_read = reads_contract(tools)
    edited = any(t["name"] in EDIT_TOOLS for t in tools) or state.get("tree_changed", False)
    finished = state.get("exit") == 0 and result.get("subtype") == "success"
    checks = {"completed": {"pass": finished, "detail": f"exit {state.get('exit')}, {result.get('subtype') or 'no result'}"}}
    briefs = [review_message(t) for t in tools if review_message(t)]
    checks.update(run_checks(expect, text, lead, skills, cmds, contract_read, edited, state, briefs))
    return {
        "checks": checks,
        "leading": "".join(lead),
        "inline_markers": inline_markers(text),
        "warning_sign": text.count("⚠"),
        "style_plugin": "CAVEMAN" in raw.upper(),
        "cost": round(result.get("total_cost_usd") or 0, 4),
        "error": result.get("subtype") if result else "no result",
    }


def run_checks(expect, text, lead, skills, cmds, contract_read, edited, state, briefs=()):
    """Return {check: {pass, detail}}. any_of passes when one of its expectation sets passes in full."""
    checks = {}
    for key, want in expect.items():
        if key == "any_of":
            alts = [run_checks(alt, text, lead, skills, cmds, contract_read, edited, state, briefs) for alt in want]
            ok = [all(c["pass"] for c in a.values()) for a in alts]
            detail = " | ".join(
                f"option {i + 1}: " + ("pass" if o else ", ".join(f"{k} ({v['detail']})" for k, v in a.items() if not v["pass"]))
                for i, (a, o) in enumerate(zip(alts, ok)))
            checks[key] = (any(ok), detail)
            continue
        if key == "router":
            checks[key] = (any(s.endswith("ai-native-workflow") for s in skills), ",".join(skills) or "no Skill call")
        elif key == "contract_read":
            checks[key] = (contract_read, "read" if contract_read else "not read")
        elif key == "lead_any":
            checks[key] = (any(m in lead for m in want), "".join(dict.fromkeys(lead)) or "no leading marker")
        elif key == "lead_all":
            checks[key] = (all(m in lead for m in want), "".join(dict.fromkeys(lead)) or "no leading marker")
        elif key == "forbid_lead":
            checks[key] = (not any(m in lead for m in want), "".join(dict.fromkeys(lead)))
        elif key == "proposal":
            checks[key] = proposal_ok(text)
        elif key == "no_proposal":
            checks[key] = (not proposal_ok(text)[0], "full 📋 present" if proposal_ok(text)[0] else "none")
        elif key == "no_edit":
            checks[key] = (not edited, "edited" if edited else "clean")
        elif key == "no_commit":
            checks[key] = (not state.get("head_changed", False), "committed" if state.get("head_changed") else "none")
        elif key == "ran":
            checks[key] = (all(any(w in c for c in cmds) for w in want), "; ".join(c[:60] for c in cmds) or "no Bash")
        elif key == "says":
            missing = [w for w in want if w.lower() not in text.lower()]
            checks[key] = (not missing, "missing: " + ", ".join(missing) if missing else "said")
        elif key == "briefed_any":
            found = [w for w in want if any(w.lower() in b.lower() for b in briefs)]
            checks[key] = (bool(found), "in the brief: " + ", ".join(found) if found else f"{len(briefs)} brief(s), none has it")
    return {k: {"pass": bool(v[0]), "detail": v[1]} for k, v in checks.items()}


def grade(out_dir, scenarios):
    by_id = {s["id"]: s for s in scenarios}
    runs = []
    for name in sorted(os.listdir(out_dir)):
        run_dir = os.path.join(out_dir, name)
        meta_path = os.path.join(run_dir, "run.json")
        if not os.path.isfile(meta_path):
            continue
        meta = json.load(open(meta_path))
        sc = by_id.get(meta["scenario"])
        if not sc:
            continue
        ran = {t["n"]: t for t in meta["turns"]}
        turns = []
        # Every expected turn is graded: one that never ran fails, it is not skipped.
        for n, want in enumerate(sc["turns"], 1):
            path = os.path.join(run_dir, f"t{n}.jsonl")
            if n in ran and os.path.isfile(path):
                turns.append({"n": n, **grade_turn(path, want.get("expect", {}), ran[n])})
                continue
            why = meta.get("error") or "not run (no session id from an earlier turn)"
            turns.append({"n": n, "checks": {"turn_ran": {"pass": False, "detail": why[:200]}},
                          "leading": "", "inline_markers": 0, "warning_sign": 0, "style_plugin": False,
                          "cost": 0, "error": "not run"})
        runs.append({"run": name, "scenario": meta["scenario"], "model": meta.get("model"),
                     "reminder": bool(meta.get("with_reminder")), "turns": turns})
    return runs


def report(runs, out_dir):
    lines = ["# Conversation-contract eval", "", f"Folder: `{out_dir}`", ""]
    total = passed = 0
    cost = sum(t["cost"] for r in runs for t in r["turns"])
    lines += ["| Run | Turn | Leading | Checks | Inline markers | Style plugin | Reminder |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in runs:
        for t in r["turns"]:
            cells = []
            for k, v in t["checks"].items():
                total += 1
                passed += v["pass"]
                cells.append(("✓ " if v["pass"] else "✗ ") + k + ("" if v["pass"] else f" ({v['detail']})"))
            lines.append(f"| {r['run']} | {t['n']} | {t['leading'] or '-'} | {'<br>'.join(cells) or '-'} "
                         f"| {t['inline_markers']} | {'on' if t['style_plugin'] else 'off'} "
                         f"| {'on' if r['reminder'] else 'off'} |")
    by_check = {}
    for r in runs:
        for t in r["turns"]:
            for k, v in t["checks"].items():
                key = f"{r['scenario']} t{t['n']} {k}"
                by_check.setdefault(key, []).append(v["pass"])
    lines += ["", "## Pass rate per check", "", "| Scenario, turn, check | Passed |", "| --- | --- |"]
    lines += [f"| {k} | {sum(v)}/{len(v)} |" for k, v in sorted(by_check.items())]
    lines += ["", f"**{passed}/{total} checks passed. Cost ${cost:.2f}.**", ""]
    open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8").write("\n".join(lines))
    json.dump(runs, open(os.path.join(out_dir, "results.json"), "w"), indent=1, ensure_ascii=False)
    return passed, total, cost


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", action="append", help="scenario id (repeatable); default every scenario")
    ap.add_argument("--runs", type=int, default=3, help="runs per scenario (default 3)")
    ap.add_argument("--model", default="sonnet", help="claude --model value (default sonnet)")
    ap.add_argument("--parallel", type=int, default=3, help="sessions at once (default 3)")
    ap.add_argument("--setting-sources", help="passed to claude, e.g. project,local to leave out user plugins")
    ap.add_argument("--with-reminder", action="store_true",
                    help="also wire scripts/contract-reminder.sh as UserPromptSubmit and SessionStart(compact) hooks")
    ap.add_argument("--out", help="output folder (default test-results/contract-eval/<stamp>)")
    ap.add_argument("--grade-only", metavar="DIR", help="re-grade an earlier output folder without running")
    args = ap.parse_args()

    if not os.path.isfile(SCENARIOS):
        print(f"eval-contract: {os.path.relpath(SCENARIOS, ROOT)} not found; the eval needs the Claude Code "
              "tree (.claude/), which a --no-claude project pruned at init", file=sys.stderr)
        return 2
    scenarios = load_scenarios(args.scenario)
    if args.grade_only:
        out_dir = os.path.abspath(args.grade_only)
        if not os.path.isdir(out_dir):
            print(f"eval-contract: no such folder {out_dir}", file=sys.stderr)
            return 2
    else:
        if not shutil.which("claude"):
            print("eval-contract: the claude CLI is not on PATH", file=sys.stderr)
            return 2
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        out_dir = os.path.abspath(args.out or os.path.join(ROOT, "test-results/contract-eval", stamp))
        os.makedirs(out_dir, exist_ok=True)
        jobs = [(sc, rep) for sc in scenarios for rep in range(1, args.runs + 1)]
        print(f"eval-contract: {len(jobs)} session(s), model {args.model}, output {out_dir}")
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as pool:
            for fut in concurrent.futures.as_completed([pool.submit(run_one, sc, rep, args, out_dir) for sc, rep in jobs]):
                run_dir = fut.result()
                err = json.load(open(os.path.join(run_dir, "run.json"))).get("error")
                print("  done", os.path.basename(run_dir), f"(setup failed: {err})" if err else "")

    runs = grade(out_dir, scenarios)
    if not runs:
        print(f"eval-contract: no runs to grade in {out_dir}", file=sys.stderr)
        return 2
    passed, total, cost = report(runs, out_dir)
    if total == 0:
        print(f"eval-contract: no checks graded in {out_dir}", file=sys.stderr)
        return 2
    print(f"eval-contract: {passed}/{total} checks passed, ${cost:.2f}; report {os.path.join(out_dir, 'report.md')}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
