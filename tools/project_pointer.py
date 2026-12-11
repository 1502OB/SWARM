"""Active-project registry for concurrent swarm runs (2026-12-11). See claude/hooks/projects.py.

    python tools/project_pointer.py register <project.json> [--ttl-hours 24] [--legacy]
        Writes swarm/manifests/active/<task_prefix>.json from a project pointer (normally
        <project_folder>/manifests/project.json, written at Step 0). Refuses if that prefix is registered to another
        project number. --legacy also writes swarm/manifests/project.json, but ONLY when it is absent, expired-free
        (no other active project) or already this project's: it never overwrites another live project's pointer.
    python tools/project_pointer.py touch <task_prefix> [--ttl-hours 24]      extend the entry (long runs)
    python tools/project_pointer.py release <task_prefix>                     remove the entry at the end of the run
    python tools/project_pointer.py list                                      active projects (registry + legacy)
    python tools/project_pointer.py which <task-id>                           the project a task id belongs to

Exit 0 ok, 2 refused / not found. Output is one JSON object. Python json only (no BOM).
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from swarm_paths import SWARM  # noqa: E402

sys.path.insert(0, str(SWARM / "claude" / "hooks"))
import projects  # noqa: E402

REQUIRED = ("project_number", "project_folder", "task_prefix", "apps", "run_id")


def _save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8", newline="\n")
    tmp.replace(path)


def register(src, ttl_h, legacy):
    data = json.loads(Path(src).read_text(encoding="utf-8-sig"))
    missing = [k for k in REQUIRED if not data.get(k)]
    if missing:
        return 2, {"error": f"{src}: missing {missing}"}
    path = projects.entry_path(data["task_prefix"])
    current = projects.registered().get(data["task_prefix"])
    if current and current.get("project_number") != data["project_number"]:
        return 2, {"error": f"task_prefix {data['task_prefix']} is registered to project "
                            f"{current.get('project_number')} ({current.get('_source')}); pick another prefix"}
    path = projects.write_entry(data, ttl_h, source=Path(src).as_posix())
    out = {"registered": path.as_posix(), "task_prefix": data["task_prefix"], "run_id": data["run_id"],
           "apps": data["apps"], "expires_in_h": ttl_h}
    if legacy:
        old = projects.legacy()
        others = [e for e in projects.registered().values() if e.get("project_number") != data["project_number"]]
        if old is None or old.get("project_number") == data["project_number"] or not others:
            _save(projects.legacy_path(), {k: v for k, v in data.items() if not k.startswith("_")})
            out["legacy_written"] = projects.legacy_path().as_posix()
        else:
            out["legacy_skipped"] = (f"project.json belongs to {old.get('project_number')} and other projects are "
                                     f"active; left unchanged (readers use the registry)")
    return 0, out


def touch(prefix, ttl_h):
    path = projects.entry_path(prefix)
    if not path.exists():
        return 2, {"error": f"{path.as_posix()} not registered"}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    data["expires_at"] = time.time() + ttl_h * 3600
    _save(path, data)
    return 0, {"touched": path.as_posix(), "expires_in_h": ttl_h}


def release(prefix):
    path = projects.entry_path(prefix)
    if not path.exists():
        return 0, {"released": None, "note": f"{prefix} was not registered"}
    path.unlink()
    return 0, {"released": path.as_posix()}


def listing():
    rows = []
    for e in projects.active_projects():
        rows.append({k: e.get(k) for k in ("task_prefix", "project_number", "run_id", "apps", "revit_document",
                                           "acad_document", "_source")}
                    | {"expires_in_h": round((e["expires_at"] - time.time()) / 3600, 1)
                       if isinstance(e.get("expires_at"), (int, float)) else None})
    return 0, {"active": rows}


def which(task_id):
    e = projects.for_task_id(task_id)
    if not e:
        return 2, {"error": f"no active project has task_prefix {projects.prefix_of(task_id)!r}"}
    return 0, {k: v for k, v in e.items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("register"); r.add_argument("src"); r.add_argument("--ttl-hours", type=float, default=24)
    r.add_argument("--legacy", action="store_true")
    t = sub.add_parser("touch"); t.add_argument("prefix"); t.add_argument("--ttl-hours", type=float, default=24)
    sub.add_parser("release").add_argument("prefix")
    sub.add_parser("list")
    sub.add_parser("which").add_argument("task_id")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "register":
            code, out = register(a.src, a.ttl_hours, a.legacy)
        elif a.cmd == "touch":
            code, out = touch(a.prefix, a.ttl_hours)
        elif a.cmd == "release":
            code, out = release(a.prefix)
        elif a.cmd == "list":
            code, out = listing()
        else:
            code, out = which(a.task_id)
    except (OSError, ValueError) as e:
        code, out = 2, {"error": str(e)}
    print(json.dumps(out, indent=1, default=str))
    return code


if __name__ == "__main__":
    sys.exit(main())
