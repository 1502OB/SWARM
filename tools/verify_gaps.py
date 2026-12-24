"""List write tasks that have no verify.json newer than their write.json (LESSONS O100). Run before every sync.

    python ~/swarm/tools/verify_gaps.py <manifests folder> <TASK PREFIX> [--since YYYY-MM-DDTHH:MM]

A task counts when <task>.write.json says "success". Read-only export tasks (IMG, PDF, VIS, EXP in the id, or an id
ending in "pub") are skipped. Since 2026-12-23 the sync itself is held on a gap (claude/hooks/run_stops.py, J27);
this command shows the list beforehand. PASS_API_ONLY and FAIL results are printed as they are: this checks that a verify ran,
not that it passed. Exit 1 when there is a gap or an unreadable file, 2 on bad arguments. Read-only.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

EXPORT_RE = re.compile(r"-(IMG|PDF|\w*VIS|EXP)\b|pub$")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def scan(folder, prefix, since=0.0):
    """(tasks checked, [(task, problem)])."""
    n, gaps = 0, []
    for w in sorted(Path(folder).glob(f"{prefix}-*.write.json"), key=lambda p: p.stat().st_mtime):
        task, written = w.name[:-len(".write.json")], w.stat().st_mtime
        if written < since or EXPORT_RE.search(task):
            continue
        try:
            status = load(w).get("status")
        except (ValueError, AttributeError):
            gaps.append((task, "write.json is not readable JSON"))
            continue
        if status != "success":
            continue
        n += 1
        v = w.with_name(task + ".verify.json")
        if not v.exists():
            gaps.append((task, "no verify.json"))
        elif v.stat().st_mtime < written:
            gaps.append((task, "verify.json is older than the last write"))
        else:
            try:
                load(v)
            except ValueError:
                gaps.append((task, "verify.json is not readable JSON"))
    return n, gaps


def main(argv):
    args, since = list(argv), 0.0
    if "--since" in args:
        i = args.index("--since")
        try:
            since = datetime.fromisoformat(args[i + 1]).timestamp()
        except (IndexError, ValueError):
            print("bad --since value")
            return 2
        del args[i:i + 2]
    if len(args) != 2 or not Path(args[0]).is_dir():
        print(__doc__.strip())
        return 2
    n, gaps = scan(args[0], args[1], since)
    for task, problem in gaps:
        print(f"GAP {task}: {problem}")
    print(f"{n} successful writes checked, {len(gaps)} gaps")
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
