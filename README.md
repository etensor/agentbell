# agentbell

**Your coding agents call you when they need you. And they wait.**

![Tabs with coloured dots, a split tinted red because Claude has a question, and a panel listing every agent](docs/preview.svg)

If you run a few coding agents at once in [Ghostty](https://ghostty.org), you know the routine: one of
them asked a question ten minutes ago, the notification lasted three seconds, and you've been waiting
for something that was waiting for you.

agentbell makes that hard to miss. The tab shows what its agent is doing, the split changes colour,
a popup stays until you deal with it, and one key takes you to the exact tab.

It works with **Claude Code, Codex, Antigravity, Copilot CLI and Hermes**, on **Linux with KDE Plasma**.

<sub>The picture is a drawing of the interface, not a screenshot.</sub>

## What you see

| | Tab | Split |
|---|---|---|
| Needs you | 🔴 | dark red |
| Failed (Claude and Antigravity) | ❌ | dark orange |
| Done | 🟢 | dark green |
| Working | 🔵, or the agent's own spinner | |

- **Only where you're not looking.** The tab in front of you never changes colour. Visit another one and its
  colour clears; leave a question unanswered and it comes back.
- **Meta+Shift+N** jumps to whoever needs you. Questions come first, then the longest wait.
- **Popups stay**, and a question reminds you every two minutes, three times. Answer in the terminal and
  they close by themselves.

## See everyone at once

```sh
agentbell watch
```

Run it in a small split. It lists every agent with its state, folder, git branch and how long it has been that
way. Press Enter or click to jump there.

## Try it

You need Ghostty 1.4 on KDE Plasma 6, Python 3.11 or newer with PyGObject, and
[kdotool](https://github.com/jinliu/kdotool).

```sh
git clone https://github.com/etensor/agentbell
cd agentbell && ./install.py
agentbell test input      # then look at another tab
```

The installer adds hooks to the agents you have, keeps a backup of every file it changes, and
`./install.py --uninstall` takes its hooks out again. Keep the folder where it is.

- **Codex** asks you to trust the new hooks the next time it starts.
- **Hermes** needs `hermes gateway restart`.

For the yellow glow on waiting tabs, add this to your Ghostty config, with the path to your clone:

```
bell-features = attention,title,border
gtk-custom-css = /path/to/agentbell/ghostty-tabs.css
```

## The details

<details>
<summary><b>Commands</b></summary>

| | |
|---|---|
| `agentbell watch` | the live panel: `n` next one waiting, `x` dismiss, `q` quit |
| `agentbell list` | who is waiting |
| `agentbell next` | jump to them (what Meta+Shift+N runs) |
| `agentbell clear` | dismiss every call |
| `agentbell test [done\|failed\|input]` | try it on the current tab |

</details>

<details>
<summary><b>Settings</b></summary>

Optional, in `~/.config/agentbell/config.toml`. These are the defaults:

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

</details>

<details>
<summary><b>Naming your tabs</b></summary>

Use the agent's own `/rename` and the dot stays in front of the name. A name set with Ghostty's "Change Tab Title"
covers everything an agent sends, so the dot can't show there. The colours still work, and agentbell learns
that name the next time you send a prompt in the tab.

</details>

<details>
<summary><b>How it knows which tab is which</b></summary>

Ghostty gives every terminal a `GHOSTTY_SURFACE_ID` and has a D-Bus action, `present-surface`, that focuses it. The hook
reads the id from the agent process that ran it, so a click lands on the right split.

Ghostty doesn't say which tab you're looking at. So agentbell hides a few zero-width characters in the tab title
and checks whether they turn up in the title of the active window.

</details>

<details>
<summary><b>Known limits</b></summary>

- It leans on each agent's hooks, so an agent update can break something. Running `./install.py` again fixes
  hooks that another tool overwrote.
- After you interrupt an agent, the panel can say "working" for about 20 seconds, because no agent reports that.
- KDE may refuse to raise a different Ghostty *window* from the panel. Tabs and splits in the same window are fine.
- Panes inside Herdr or Orca are skipped, since those have their own alerts.

</details>

## How it was made

I missed one question too many. On a Mac there's [cmux](https://github.com/manaflow-ai/cmux) for this; on Linux I had nothing that
felt right, so I built it with help from Claude, trying each version and sending back whatever annoyed me.

It's young and a bit niche. If it's your niche too, [tell me how it goes](https://github.com/etensor/agentbell/issues).

MIT licensed.
