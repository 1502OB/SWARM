"""PostToolUse hook on Write|Edit: posts confirmed facts to the persistent notice board (2026-12-23, LESSONS O105).

Fires for <project>/manifests/<task-id>.facts.json (any agent) and <task-id>.debug.json / .debug.c<n>.json (the
debugger's lesson). Wired in ~/swarm/.claude/settings.json. It never blocks: a fact that cannot be posted is reported
back to the agent with the reason, so it can fix the file. The board itself is tools/board.py.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import SWARM, fwd  # noqa: E402

WATCH = re.compile(r"/manifests/[A-Za-z0-9][\w.-]*\.(?:facts|debug|debug\.c\d+)\.json$", re.IGNORECASE)


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        return
    ti = payload.get("tool_input") or {}
    path = fwd(str(ti.get("file_path") or (payload.get("tool_response") or {}).get("filePath") or ""))
    if not WATCH.search(path) or not Path(path).is_file():
        return
    try:
        sys.path.insert(0, fwd(SWARM / "tools"))
        import board
        rows = board.ingest(path)
        repeats = {i for i, what in rows if what == "repeat"}
        lint = [f["id"] for f in board.lint_candidates() if f["id"] in repeats]
    except Exception as e:  # noqa: BLE001 - never stop work because of the board
        rows, lint = [(None, f"notice board could not read {Path(path).name}: {e}")], []
    if not rows:
        return
    text = "Notice board: " + "; ".join(f"{what} {i}" if i else what for i, what in rows)
    if lint:
        text += f". Known fact missed again, propose an automatic check for: {', '.join(lint)}"
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}))


if __name__ == "__main__":
    main()
