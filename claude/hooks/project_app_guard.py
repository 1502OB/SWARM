"""PreToolUse guard: only call the apps the active projects use.

Reads the active-project registry (hooks/projects.py): <SWARM>/manifests/active/<task_prefix>.json, one per running
project (2026-12-11, so several projects can run at once), plus the legacy <SWARM>/manifests/project.json. A Revit or
AutoCAD MCP call is blocked (exit 2) only when NO active project lists that app in "apps". With no registry entry
and no project.json, every call is allowed, so older runs keep working.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from projects import active_dir, active_projects, legacy_path  # noqa: E402

APPS = {"mcp__revit-mcp__": "revit", "mcp__autocad-mcp__": "autocad"}


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        sys.stderr.write("BLOCKED by project_app_guard: could not parse hook input\n")
        sys.exit(2)
    tool = payload.get("tool_name", "")
    app = next((a for p, a in APPS.items() if tool.startswith(p)), None)
    if app is None:
        sys.exit(0)
    legacy = legacy_path()
    if legacy.exists():
        try:
            json.loads(legacy.read_text(encoding="utf-8-sig"))
        except Exception as e:  # noqa: BLE001
            sys.stderr.write(f"BLOCKED by project_app_guard: {legacy.as_posix()} is not valid JSON ({e})\n")
            sys.exit(2)
    projects = active_projects()
    if not projects:
        sys.exit(0)
    using = [p for p in projects if app in [str(a).lower() for a in p.get("apps", []) or []]]
    if not using:
        listed = ", ".join(f"{p.get('task_prefix') or p.get('project_number')}={p.get('apps')}" for p in projects)
        sys.stderr.write(f"BLOCKED by project_app_guard: no active project uses {app} ({listed}; registry "
                         f"{active_dir().as_posix()}/). Do not query {app}; report it as not applicable, or the orchestrator "
                         f"registers its project with tools/project_pointer.py register.\n")
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
