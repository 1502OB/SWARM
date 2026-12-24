"""Jeremy's hard stops: see where a task stands, and record his go (2026-12-23, LESSONS J27).

    python ~/swarm/tools/stops.py status [<task> | <PREFIX>]
    python ~/swarm/tools/stops.py approve-version <task> --words "<Jeremy's words>"    one more live version
    python ~/swarm/tools/stops.py approve-sync <PREFIX> --words "<Jeremy's words>"     one sync with unverified writes

Only the orchestrator runs the approve commands, and only after Jeremy said so in chat or on the tracker; --words
quotes him. The stops themselves are in claude/hooks/run_stops.py (writer_guard and orchestrator_guard call it).
One JSON line back; exit 2 on bad arguments.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "claude" / "hooks"))
import run_stops  # noqa: E402


def status(name=None):
    if name and "-" in name:
        key = name.upper()
        ran = len(run_stops.versions_run(key))
        limit = run_stops.version_limit(key)
        return {"task": key, "live_versions": ran, "limit": limit, "stopped": ran >= limit}
    writes = run_stops.recent_writes()
    rows = {}
    for prefix, folders in sorted(writes.items()):
        if name and prefix != name.upper():
            continue
        rows[prefix] = [f"{t}: {w}" for t, w in run_stops.gaps_for(prefix, folders)]
    keys = {r.get("key") for r in run_stops._rows(run_stops.locks() / "live_versions.jsonl")}
    stopped = sorted(k for k in keys if k and len(run_stops.versions_run(k)) >= run_stops.version_limit(k)
                     and (not name or k.startswith(name.upper() + "-")))
    return {"unverified_since_last_sync": rows, "at_version_limit": stopped}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("status")
    s.add_argument("name", nargs="?")
    for command, what in (("approve-version", "task"), ("approve-sync", "prefix")):
        p = sub.add_parser(command)
        p.add_argument(what)
        p.add_argument("--words", required=True)
    args = parser.parse_args(argv)
    if args.command == "status":
        print(json.dumps(status(args.name)))
        return 0
    if len(args.words.split()) < 1 or not args.words.strip():
        parser.exit(2, "--words must quote what Jeremy said\n")
    if args.command == "approve-version":
        if "-" not in args.task:
            parser.exit(2, f"{args.task!r} is not a task id\n")
        limit = run_stops.approve_version(args.task, args.words)
        print(json.dumps({"task": args.task.upper(), "live_versions": len(run_stops.versions_run(args.task.upper())),
                          "limit": limit}))
        return 0
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{1,5}", args.prefix):
        parser.exit(2, f"{args.prefix!r} is not a task prefix\n")
    run_stops.approve_sync(args.prefix, args.words)
    print(json.dumps({"prefix": args.prefix.upper(), "approved": "one sync"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
