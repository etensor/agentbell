#!/usr/bin/python3
"""Wire agentbell into every installed agent. `install.py --uninstall` reverts.

Only entries that mention agentbell are ever added or removed. Each file that
changes is first copied to ~/.local/state/agentbell/backups/<time>/.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
HOME = os.path.expanduser("~")
BIN = f"{HOME}/.local/bin/agentbell"
BACKUP = f"{HOME}/.local/state/agentbell/backups/{time.strftime('%Y%m%d-%H%M%S')}"
REMOVE = "--uninstall" in sys.argv


def write(path, text):
    old = open(path).read() if os.path.exists(path) else None
    if old == text:
        return print(f"  unchanged  {path}")
    if old is not None:
        dst = BACKUP + path
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(path, dst)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    print(f"  updated    {path}")


def edit_json(path, change):
    data = json.load(open(path)) if os.path.exists(path) else {}
    change(data)
    write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def cmd(agent, kind):
    if kind == "resume":  # runs after every tool call: skip Python unless a call is open
        return f'[ ! -e "$XDG_RUNTIME_DIR/agentbell/$GHOSTTY_SURFACE_ID.json" ] || {BIN} hook {agent} resume'
    return f"{BIN} hook {agent} {kind}"


def claude_style(agent, events, timeout=10):
    """Claude Code and Codex share a hooks schema. Ours always go last: Codex
    stores its trust per position, so earlier entries must not move."""
    def change(data):
        hooks = data.setdefault("hooks", {})
        for event in list(hooks):
            hooks[event] = [g for g in hooks[event] if "agentbell" not in json.dumps(g)]
            if not hooks[event]:
                del hooks[event]
        for event, matcher, kind in [] if REMOVE else events:
            group = {"matcher": matcher} if matcher else {}
            hooks.setdefault(event, []).append(group | {"hooks": [{"type": "command", "command": cmd(agent, kind), "timeout": timeout}]})
    return change


def agy_hooks(data):
    data.pop("agentbell", None)
    if not REMOVE:
        data["agentbell"] = {"PreInvocation": [{"type": "command", "timeout": 10,
                                                "command": cmd("agy", "clear")}],
                             "Stop": [{"type": "command", "command": cmd("agy", "done"), "timeout": 10}]}


def agy_title(data):
    # Keep whatever title command was there (Orca's) running after ours.
    mark = f'p=$(cat); printf %s "$p" | {BIN} agy-title; printf %s "$p" | '
    title = data.get("title") or {}
    old = title.get("command", "")
    old = old[len(mark):] if old.startswith(mark) else old
    if REMOVE:
        if old in ("", "cat >/dev/null"):
            data.pop("title", None)
        else:
            data["title"] = title | {"command": old}
    else:
        data["title"] = {"type": "command"} | title | {"command": mark + (old or "cat >/dev/null")}


def copilot():
    path = f"{HOME}/.copilot/hooks/agentbell.json"
    if REMOVE:
        if os.path.exists(path):
            os.unlink(path)
        return
    def h(kind, **kw):
        return [{"type": "command", "bash": cmd("copilot", kind), "timeoutSec": 10} | kw]
    write(path, json.dumps({"version": 1, "hooks": {
        "userPromptSubmitted": h("clear"), "agentStop": h("done"), "sessionEnd": h("clear"), "postToolUse": h("resume"),
        "notification": h("input", matcher="permission_prompt|elicitation_dialog")}}, indent=2) + "\n")


def hermes():
    link, path = f"{HOME}/.hermes/plugins/agentbell", f"{HOME}/.hermes/config.yaml"
    if not os.path.exists(path):
        return print(f"  ! hermes: no {path} yet; start Hermes once, then run this again")
    if os.path.islink(link):
        os.unlink(link)
    if not REMOVE:
        os.makedirs(os.path.dirname(link), exist_ok=True)
        os.symlink(f"{HERE}/hermes-plugin", link)
    # Line edits, so the rest of the YAML keeps its exact formatting.
    text = open(path).read()
    text = re.sub(r"^ +- (agentbell|GHOSTTY_SURFACE_ID)\n", "", text, flags=re.M)
    if not REMOVE:
        for anchor, item in ((r"^plugins:\n  enabled:\n", "agentbell"), (r"^  client_env_passthrough:\n", "GHOSTTY_SURFACE_ID")):
            text, n = re.subn(f"({anchor})", rf"\g<1>    - {item}\n", text, count=1, flags=re.M)
            if not n:
                print(f"  ! hermes: add '{item}' by hand; its list was not found in {path}")
    write(path, text)


def desktop():
    app = f"{HOME}/.local/share/applications/agentbell-next.desktop"
    if REMOVE:
        if os.path.exists(app):
            os.unlink(app)
    else:
        write(app, f"[Desktop Entry]\nType=Application\nName=Go to waiting agent\nComment=Jump to the Ghostty tab whose agent is waiting for you\n"
                   f"Exec={BIN} next\nIcon=com.mitchellh.ghostty\nNoDisplay=true\nStartupNotify=true\nX-KDE-Shortcuts=Meta+Shift+N\n")
    if shutil.which("kbuildsycoca6"):
        subprocess.run(["kbuildsycoca6"], stderr=subprocess.DEVNULL)


ASK = "AskUserQuestion|ExitPlanMode"
STEPS = {
    "claude": lambda: edit_json(f"{HOME}/.claude/settings.json", claude_style("claude", [
        ("UserPromptSubmit", None, "clear"), ("Stop", None, "done"), ("StopFailure", None, "failed"), ("SessionEnd", None, "clear"),
        ("PermissionRequest", "*", "input"), ("PreToolUse", ASK, "input"), ("Notification", "elicitation_dialog", "input"),
        ("PostToolUse", "*", "resume"), ("PostToolUseFailure", "*", "resume")])),
    "codex": lambda: edit_json(f"{HOME}/.codex/hooks.json", claude_style("codex", [
        ("UserPromptSubmit", None, "clear"), ("Stop", None, "done"), ("PermissionRequest", None, "input"), ("PostToolUse", None, "resume")])),
    "agy": lambda: (edit_json(f"{HOME}/.gemini/config/hooks.json", agy_hooks),
                    edit_json(f"{HOME}/.gemini/antigravity-cli/settings.json", agy_title)),
    "copilot": copilot,
    "hermes": hermes,
}

if __name__ == "__main__":
    os.makedirs(os.path.dirname(BIN), exist_ok=True)
    if os.path.islink(BIN):
        os.unlink(BIN)
    if not REMOVE:
        os.symlink(f"{HERE}/agentbell", BIN)
    for name, step in STEPS.items():
        if shutil.which(name):
            print(name)
            step()
    print("desktop")
    desktop()
    print(f"Backups: {BACKUP}" if os.path.isdir(BACKUP) else "Nothing needed a backup.")
