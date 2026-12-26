"""Forward Hermes turn and approval events to agentbell."""
import json
import os
import shutil
import subprocess

try:
    # The shared gateway runs every session, so its own environment names no
    # tab. GHOSTTY_SURFACE_ID reaches us via terminal.client_env_passthrough.
    from agent.session_client_env import bound_client_env
except ImportError:
    def bound_client_env():
        return os.environ

BIN = shutil.which("agentbell") or os.path.expanduser("~/.local/bin/agentbell")


def _send(kind, text="", working=False):
    env = bound_client_env() or {}
    surface = env.get("GHOSTTY_SURFACE_ID")
    if not surface or env.get("ORCA_AGENT_PANE") or env.get("HERDR_ENV") == "1":
        return
    try:
        subprocess.run([BIN, "hook", "hermes", kind, "--surface", surface],
                       input=json.dumps({"message": str(text or "")[:400], "working": working}),
                       text=True, timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        pass


def _local(kw):
    return kw.get("platform") in (None, "", "cli", "tui")


def register(ctx):
    ctx.register_hook("pre_llm_call", lambda **kw: _send("clear", working=True) if _local(kw) else None)
    ctx.register_hook("post_llm_call", lambda **kw: _send("done", kw.get("assistant_response")) if _local(kw) else None)
    ctx.register_hook("pre_approval_request", lambda **kw: _send("input", kw.get("command") or kw.get("description")))
    ctx.register_hook("post_approval_response", lambda **kw: _send("resume", working=True))
    ctx.register_hook("on_human_input_request", lambda **kw: _send("input", kw.get("prompt")))
    ctx.register_hook("on_human_input_resolved", lambda **kw: _send("resume", working=True))
    ctx.register_hook("on_session_finalize", lambda **kw: _send("clear") if _local(kw) else None)
