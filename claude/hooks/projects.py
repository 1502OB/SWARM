"""Active-project registry, so several swarm runs (different projects) can work at once (2026-12-11).

Before: every session shared ONE pointer, <SWARM>/manifests/project.json. A second session overwrote it and the
first session's agents were blocked (project_app_guard) or checked against the wrong project (check_task, run_queue).

Now: each running project registers its own entry <SWARM>/manifests/active/<task_prefix>.json (same fields as
project.json plus "expires_at", epoch seconds). Entries are written with tools/project_pointer.py (register / touch /
release); nothing overwrites another project's entry. Readers:

    active_projects()      every unexpired registry entry, plus the legacy project.json if its project is not already
                           registered (older runs keep working)
    for_task_id(task_id)   the entry whose task_prefix is the task id's first segment ("B17-GAS-T1" -> "B17")
    apps_in_use()          union of "apps" over active_projects()

Imported by the hooks (installed in ~/.claude/hooks) and by swarm tools (sys.path -> <SWARM>/claude/hooks).
Python json only (UTF-8, BOM tolerated on read).
"""
import json
import os
import re
import time
from pathlib import Path

try:
    from paths import SWARM
except ImportError:  # pragma: no cover - imported from a tool without the hooks dir on sys.path
    SWARM = Path(os.path.abspath(Path.home() / "swarm"))

DEFAULT_TTL_H = 24


def manifests_dir():
    """Resolved per call (tests patch projects.SWARM or set SWARM_MANIFESTS_DIR)."""
    return Path(os.environ.get("SWARM_MANIFESTS_DIR") or str(SWARM / "manifests"))


def active_dir():
    return manifests_dir() / "active"


def legacy_path():
    return manifests_dir() / "project.json"


PREFIX_RE = re.compile(r"^[A-Z][A-Z0-9]{1,5}$")


def _load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def entry_path(prefix):
    if not PREFIX_RE.match(str(prefix or "")):
        raise ValueError(f"task_prefix {prefix!r} must match {PREFIX_RE.pattern}")
    return active_dir() / f"{prefix}.json"


def registered(now=None):
    """Unexpired registry entries, keyed by task_prefix."""
    now = time.time() if now is None else now
    out = {}
    folder = active_dir()
    if not folder.is_dir():
        return out
    for path in sorted(folder.glob("*.json")):
        data = _load(path)
        if not data:
            continue
        expires = data.get("expires_at")
        if not isinstance(expires, (int, float)):
            expires = path.stat().st_mtime + DEFAULT_TTL_H * 3600
        if expires < now:
            continue
        prefix = data.get("task_prefix") or path.stem
        out[prefix] = dict(data, _source=path.as_posix())
    return out


def legacy():
    path = legacy_path()
    data = _load(path) if path.exists() else None
    return dict(data, _source=path.as_posix()) if data else None


def active_projects(now=None):
    """Registry entries plus the legacy pointer (if its project/prefix is not registered)."""
    entries = registered(now)
    old = legacy()
    if old:
        numbers = {e.get("project_number") for e in entries.values()}
        if old.get("task_prefix") not in entries and old.get("project_number") not in numbers:
            entries[old.get("task_prefix") or "_legacy"] = old
    return list(entries.values())


def prefix_of(task_id):
    return str(task_id or "").split("-", 1)[0]


def for_task_id(task_id, now=None):
    prefix = prefix_of(task_id)
    for entry in active_projects(now):
        if entry.get("task_prefix") == prefix:
            return entry
    return None


def write_entry(data, ttl_h=DEFAULT_TTL_H, source=None, now=None):
    """Write/refresh <active>/<task_prefix>.json (atomic, UTF-8 no BOM); returns its path."""
    now = time.time() if now is None else now
    path = entry_path(data.get("task_prefix"))
    entry = {k: v for k, v in data.items() if not str(k).startswith("_")}
    entry.update(registered_at=now, expires_at=now + ttl_h * 3600)
    if source:
        entry["source"] = str(source)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(entry, indent=1), encoding="utf-8", newline="\n")
    tmp.replace(path)
    return path


def apps_in_use(now=None):
    apps = set()
    for entry in active_projects(now):
        apps.update(str(a).lower() for a in entry.get("apps", []) or [])
    return apps
