"""`agentbell watch`: every agent in a Ghostty tab, live, in one small split."""
import curses
import os
import time

HELP = "↵ jump  n next  x dismiss  q quit"
SHELL_IDLE = 20  # a working agent animates, so its terminal keeps getting output


def branch(cwd):
    """Current branch, read straight from .git (works in worktrees too)."""
    while cwd and cwd != "/":
        git = os.path.join(cwd, ".git")
        try:
            if os.path.isfile(git):
                with open(git) as f:
                    git = os.path.join(cwd, f.read().partition("gitdir:")[2].strip())
            with open(os.path.join(git, "HEAD")) as f:
                head = f.read().strip()
            return head.rpartition("refs/heads/")[2] if head.startswith("ref:") else head[:7]
        except OSError:
            cwd = os.path.dirname(cwd)
    return ""


def find_agents(ab):
    """{surface: (agent, pid, tty)}: the oldest agent process in each tab."""
    found = {}
    for pid in sorted(map(int, filter(str.isdigit, os.listdir("/proc")))):
        argv = ab.cmdline(pid)
        agent = argv and next((a for a in ab.NAMES if ab.is_agent(pid, a, argv)), None)
        st = agent and ab.stat(pid)
        if not (st and st[1]):
            continue
        env = ab.environ(pid)
        surface = env.get("GHOSTTY_SURFACE_ID")
        if surface and env.get("HERDR_ENV") != "1" and not env.get("ORCA_PANE_KEY"):
            found.setdefault(surface, (agent, pid, st[1]))
    return found


def rows(ab, agents):
    out = []
    for surface, (agent, pid, tty) in agents.items():
        if not ab.stat(pid):
            continue
        try:
            cwd = os.readlink(f"/proc/{pid}/cwd")
            quiet = time.time() - os.stat(tty).st_mtime
        except OSError:
            continue
        call, last = ab.load(ab.path_for(surface)), ab.load(ab.path_for(surface) + ".last") or {}
        if call:
            status, info = call["kind"], call
        else:
            # Interrupting an agent fires no hook, so silence means idle.
            status = "working" if last.get("status") == "working" and quiet < SHELL_IDLE else "idle"
            info = last
        out.append({"surface": surface, "agent": ab.NAMES[agent], "status": status, "since": info.get("since"),
                    "folder": os.path.basename(cwd) or "/", "branch": branch(cwd),
                    "title": info.get("title") or "", "text": info.get("text") or ""})
    order = ["input", "failed", "done", "working", "idle"]
    return sorted(out, key=lambda r: (order.index(r["status"]), r["since"] or 0))


LABEL = {"input": "needs you", "failed": "failed", "done": "done", "working": "working", "idle": "idle"}


def draw(ab, scr, items, selected, marks, colors):
    """Two lines per agent, so that it fits a narrow split."""
    scr.erase()
    height, width = scr.getmaxyx()

    def put(y, x, text, attr=0):
        if 0 <= y < height and x < width - 1:
            try:
                scr.addnstr(y, x, text, width - 1 - x, attr)
            except curses.error:
                pass

    counts = "  ".join(f"{marks[k]} {n}" for k in LABEL if (n := sum(r["status"] == k for r in items)))
    put(0, 1, counts or "No agents running in Ghostty tabs.", curses.A_BOLD)
    per_page = max(1, (height - 3) // 3)
    top = max(0, selected - per_page + 1)
    where = {}
    for i, r in enumerate(items[top:top + per_page], top):
        y = 2 + (i - top) * 3
        where[y] = where[y + 1] = i
        color = colors[r["status"]]
        if i == selected:
            put(y, 0, "▌", color)
            put(y + 1, 0, "▌", color)
        state = LABEL[r["status"]] + (f" {ab.ago(r['since'])}" if r["since"] else "")
        place = r["folder"] + (f" ⎇ {r['branch']}" if r["branch"] else "")
        put(y, 1, marks[r["status"]])
        put(y, 4, f"{r['agent']}  {place}"[:max(0, width - len(state) - 7)], curses.A_BOLD if i == selected else 0)
        put(y, max(4, width - len(state) - 2), state, color)
        detail = r["text"] if r["status"] in ("input", "failed") else r["title"] or r["text"]
        if detail.startswith(r["agent"] + " · "):
            detail = r["text"]
        put(y + 1, 4, " ".join(detail.split()), curses.A_DIM)
    put(height - 1, 1, HELP, curses.A_DIM)
    scr.refresh()
    return where


def loop(scr, ab):
    curses.curs_set(0)
    curses.use_default_colors()
    curses.mousemask(curses.BUTTON1_PRESSED | curses.BUTTON1_CLICKED)
    curses.mouseinterval(0)
    colors = {}
    for n, (k, c) in enumerate({"input": curses.COLOR_RED, "failed": curses.COLOR_YELLOW, "done": curses.COLOR_GREEN,
                                "working": curses.COLOR_BLUE}.items(), 1):
        curses.init_pair(n, c, -1)
        colors[k] = curses.color_pair(n)
    colors["idle"] = curses.A_DIM
    cfg = ab.config()
    marks = {k: cfg.get("mark_" + k, "⚪") for k in LABEL}
    scr.timeout(1000)
    current, scanned, agents = None, 0, {}

    def jump(row):
        ab.present(row["surface"])
        if row["status"] in ("done", "failed"):
            with ab.Lock():
                ab.drop(row["surface"])

    while True:
        if time.time() - scanned > 2:
            agents, scanned = find_agents(ab), time.time()
        items = rows(ab, agents)
        # Follow the agent, not the position: the order changes with the state.
        selected = next((i for i, r in enumerate(items) if r["surface"] == current), 0)
        where = draw(ab, scr, items, selected, marks, colors)
        key = scr.getch()
        if key == ord("q"):
            return 0
        if not items or key == -1:
            continue
        if key == curses.KEY_MOUSE:
            try:
                _, _, y, _, _ = curses.getmouse()
            except curses.error:
                continue
            if y in where:
                current = items[where[y]]["surface"]
                jump(items[where[y]])
        elif key in (curses.KEY_DOWN, ord("j"), curses.KEY_UP, ord("k")):
            step = 1 if key in (curses.KEY_DOWN, ord("j")) else -1
            current = items[max(0, min(len(items) - 1, selected + step))]["surface"]
        elif key in (10, 13, curses.KEY_ENTER):
            current = items[selected]["surface"]
            jump(items[selected])
        elif key == ord("n") and items[0]["status"] in ("input", "failed", "done"):
            current = items[0]["surface"]
            jump(items[0])
        elif key == ord("x"):
            with ab.Lock():
                ab.drop(items[selected]["surface"])


def main(ab):
    os.environ.setdefault("ESCDELAY", "25")
    try:
        return curses.wrapper(loop, ab)
    except KeyboardInterrupt:
        return 0
