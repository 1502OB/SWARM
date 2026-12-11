"""Record CAD MCP duration metadata without storing prompts, source code or tool responses."""
import hashlib
import json
import math
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import SWARM  # noqa: E402
from projects import active_projects  # noqa: E402

TOOLS = {"mcp__revit-mcp__": "revit", "mcp__autocad-mcp__": "acad"}
EVENTS = {"PostToolUse": "ok", "PostToolUseFailure": "error"}


def record(payload, now):
    tool = payload.get("tool_name", "")
    app = next((name for prefix, name in TOOLS.items() if tool.startswith(prefix)), None)
    status = EVENTS.get(payload.get("hook_event_name"))
    duration = payload.get("duration_ms")
    call_id = payload.get("tool_use_id")
    if not app or not status or not call_id or not isinstance(duration, (float, int)) or duration < 0:
        return
    if not math.isfinite(duration):
        return
    # 2026-12-11: several projects can be active (hooks/projects.py). The call is logged under every active run that
    # uses this app; with more than one, the row says so ("shared_with") so run_queue report can discount it.
    app_name = "autocad" if app == "acad" else app
    runs = [p.get("run_id", "") for p in active_projects()
            if app_name in [str(a).lower() for a in p.get("apps", []) or []]]
    runs = [r for r in runs if re.fullmatch(r"[0-9]{8}-[A-Za-z0-9_-]+", r or "")]
    digest = hashlib.sha256(str(call_id).encode("utf-8")).hexdigest()
    for run_id in runs:
        folder = SWARM / "logs" / f"{run_id}.bridge"
        folder.mkdir(parents=True, exist_ok=True)
        row = {"app": app, "tool": tool, "status": status, "duration_ms": duration, "finished_at": now}
        if len(runs) > 1:
            row["shared_with"] = [r for r in runs if r != run_id]
        path = folder / (digest + ".json")
        try:
            with path.open("x", encoding="utf-8") as stream:
                json.dump(row, stream)
        except FileExistsError:
            pass


if __name__ == "__main__":
    finished_at = time.time()
    try:
        record(json.load(sys.stdin), finished_at)
    except (OSError, ValueError, TypeError, AttributeError):
        pass  # Timing is best effort and never blocks a model operation.
