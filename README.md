# agentbell

Coding agents running in Ghostty tabs call you on KDE Plasma, and wait for you.

Inside Ghostty:

| | Tab title | Split background |
|---|---|---|
| Needs you | 🔴 | dark red |
| Failed (Claude, agy) | ❌ | dark orange |
| Done | 🟢 | dark green |
| Working | 🔵 (agy, Hermes); Claude and Codex animate their own | |

- A tab you have not visited since it rang also gets a pulsing yellow glow, and its split a yellow border
  (`~/.config/ghostty/tabs.css`).
- Marks only show while you are elsewhere. Visiting clears them within a second or two; an unanswered question turns red
  again if you leave.
- To name a tab, use the agent's own `/rename`: the emoji stays in front of it. A name set with Ghostty's
  "Change Tab Title" hides the emoji, though tint and glow still work. agentbell learns such a name at your next prompt.

`agentbell watch` is a live panel for a small split: every agent with its state, folder, branch and time.
Enter or a click jumps there, `n` goes to the next one waiting, `x` dismisses, `q` quits.

On the desktop:

- Popups that stay, with sound. "Needs you" repeats every 2 min, 3 times. "Done" is skipped while Ghostty is the active window.
- Click the popup, or press **Meta+Shift+N**, to land on the exact tab and split. Questions come first, then the longest wait.

Commands: `agentbell watch | list | next | clear | test [done|failed|input]`

## Install

`./install.py` wires Claude Code, Codex, Antigravity (agy), Copilot and Hermes. It is safe to re-run, for example
after Orca or Herdr rewrites the hook files. `./install.py --uninstall` removes only agentbell's entries. Changed files
are backed up in `~/.local/state/agentbell/backups/`.

- Codex asks you to trust the new hooks the next time it starts.
- Hermes needs `hermes gateway restart` to load the plugin.
- Panes inside Herdr or Orca are skipped; those have their own alerts.

## Settings

Optional, in `~/.config/agentbell/config.toml` (defaults shown):

```toml
sound = true
sound_done = "completion-success"   # names from /usr/share/sounds/ocean/stereo
sound_input = "dialog-question"
done_timeout = 0                    # seconds, 0 = stays
popup = true                        # false = only the marks inside Ghostty
popup_done_in_ghostty = false
mark_input = "🔴"
mark_done = "🟢"
mark_failed = "❌"
mark_working = "🔵"
tint_input = "#3a1218"              # "" = no tint
tint_done = "#0f2a1c"
tint_failed = "#3a2410"
remind_every = 120                  # seconds, 0 = never
remind_max = 3
```

## How it finds the tab

Ghostty sets `GHOSTTY_SURFACE_ID` in every terminal and exposes a `present-surface` D-Bus action. The hook reads the id
from the agent process that ran it, and the popup's activation token lets KWin raise the window.

## License

MIT
