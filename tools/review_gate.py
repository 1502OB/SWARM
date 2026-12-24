"""Two-seat review of high-risk Revit scripts (Jeremy, 2026-12-23; LESSONS J26). The gate itself is in
claude/hooks/run_stops.py: writer_guard holds the REAL run until both reviews cover the exact bytes being sent.

    python ~/swarm/tools/review_gate.py risk <script.cs> [...]          which scripts need the two reviews, and why
    python ~/swarm/tools/review_gate.py finish <review.json> <script.cs>
        the reviewer's last step: checks the review (schema, crash rule J28) and stamps the script's fingerprint
    python ~/swarm/tools/review_gate.py resolve <review.json> --finding <n> --by scout|debugger|verifier|jeremy
        --evidence "<file, probe result or his words>"                  close finding n (1 = first)
    python ~/swarm/tools/review_gate.py carry <review.json> <new script.cs>
        a small edit keeps its review: at most 25 changed lines, no new kind of risk, nothing left open
    python ~/swarm/tools/review_gate.py status <manifests> <task>

Exit 0 = ok, 1 = not accepted (reasons on stdout), 2 = bad arguments or unreadable file.
"""
import argparse
import difflib
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SWARM = TOOLS.parent
for _p in (str(TOOLS), str(SWARM), str(SWARM / "claude" / "hooks")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import crash_rule  # noqa: E402
import run_stops  # noqa: E402
from validate import check as schema_check  # noqa: E402

SCHEMA = SWARM / "schemas" / "review.schema.json"
MAX_CARRY_LINES = 25


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path, data):
    Path(path).write_text(json.dumps(data, indent=1), encoding="utf-8", newline="\n")


def fingerprint(script):
    """The sha the writer sends: revit_cs_check's combined text for a prelude script, else the file's bytes."""
    import revit_cs_check
    return revit_cs_check.read_source(str(script))[0]


def source(script):
    return Path(script).read_text(encoding="utf-8-sig")


def review_errors(data):
    errors = []
    schema_check(data, read(SCHEMA), "$", errors)
    if errors:
        return errors
    verdict, findings = data["verdict"], data["findings"]
    if verdict == "RUN" and findings:
        errors.append("$.verdict: RUN with findings; a finding holds the run (FIX or PROBE), other remarks go to noticed")
    if verdict != "RUN" and not findings:
        errors.append(f"$.findings: {verdict} needs at least one finding")
    return errors + crash_rule.problem(data["noticed"], "$.noticed")


def finish(review, script):
    data = read(review)
    errors = review_errors(data)
    name = Path(review).name
    for seat in run_stops.SEATS:
        if name.endswith(f".{seat}.json") and data.get("seat") != seat:
            errors.append(f"$.seat: {data.get('seat')!r} does not match the file name ({seat})")
    if errors:
        return errors
    data.update(script=Path(script).resolve().as_posix(), sha256=fingerprint(script))
    save(review, data)
    return []


def resolve(review, number, by, evidence):
    data = read(review)
    findings = data.get("findings") or []
    if not 1 <= number <= len(findings):
        return [f"no finding {number} (the review has {len(findings)})"]
    if len(evidence.split()) < 2:
        return ["--evidence must name the file, the probe result or Jeremy's words"]
    findings[number - 1]["resolved"] = {"by": by, "evidence": evidence}
    save(review, data)
    return []


def changed_lines(old, new):
    return sum(1 for ln in difflib.ndiff(old.splitlines(), new.splitlines())
               if ln[:2] in ("+ ", "- ") and ln[2:].strip() and not ln[2:].lstrip().startswith("//"))


def carry(review, script):
    data = read(review)
    if not data.get("sha256") or not data.get("script"):
        return ["the review was never finished"]
    last = (data.get("carried") or [{"script": data["script"], "sha256": data["sha256"]}])[-1]
    try:
        if fingerprint(last["script"]) != last["sha256"]:
            return [f"{last['script']} changed after its review, so there is nothing to compare with"]
        old, new = source(last["script"]), source(script)
        first = source(data["script"])
    except OSError as e:
        return [f"cannot compare: {e}"]
    errors = []
    left = [f for f in data.get("findings") or [] if not f.get("resolved")]
    if left:
        errors.append(f"{len(left)} finding(s) still open: resolve them or send the reviewer again")
    fresh = sorted(set(run_stops.high_risk(new)) - set(run_stops.high_risk(first)))
    if fresh:
        errors.append(f"new kind of risk since the review: {', '.join(fresh)}")
    # Measured from the reviewed script, not from the last carried one, so small edits cannot add up unseen.
    count = max(changed_lines(first, new), changed_lines(old, new))
    if count > MAX_CARRY_LINES:
        errors.append(f"{count} changed lines since the review (limit {MAX_CARRY_LINES})")
    if errors:
        return errors
    data.setdefault("carried", []).append({"script": Path(script).resolve().as_posix(),
                                           "sha256": fingerprint(script), "changed_lines": count})
    save(review, data)
    return []


def status(manifests, task):
    out = {}
    for seat in run_stops.SEATS:
        path = Path(manifests) / f"{task}.{seat}.json"
        if not path.is_file():
            out[seat] = "missing"
            continue
        data = read(path)
        left = [i for i, f in enumerate(data.get("findings") or [], 1) if not f.get("resolved")]
        out[seat] = {"verdict": data.get("verdict"), "finished": bool(data.get("sha256")), "open_findings": left,
                     "script": Path((data.get("carried") or [data])[-1].get("script") or "?").name}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("risk")
    p.add_argument("scripts", nargs="+")
    for name in ("finish", "carry"):
        p = sub.add_parser(name)
        p.add_argument("review")
        p.add_argument("script")
    p = sub.add_parser("resolve")
    p.add_argument("review")
    p.add_argument("--finding", type=int, required=True)
    p.add_argument("--by", choices=("scout", "debugger", "verifier", "jeremy"), required=True)
    p.add_argument("--evidence", required=True)
    p = sub.add_parser("status")
    p.add_argument("manifests")
    p.add_argument("task")
    args = parser.parse_args(argv)
    try:
        if args.command == "risk":
            for s in args.scripts:
                risks = run_stops.high_risk(source(s))
                print(f"{'REVIEW' if risks else 'no review'}  {Path(s).name}" + (f"  ({', '.join(risks)})" if risks else ""))
            return 0
        if args.command == "status":
            print(json.dumps(status(args.manifests, args.task)))
            return 0
        errors = {"finish": lambda: finish(args.review, args.script),
                  "carry": lambda: carry(args.review, args.script),
                  "resolve": lambda: resolve(args.review, args.finding, args.by, args.evidence)}[args.command]()
    except (OSError, ValueError) as e:
        print(f"ERROR {e}")
        return 2
    if errors:
        print(f"NOT ACCEPTED {Path(args.review).name}:")
        for e in errors:
            print("  " + e)
        return 1
    print(f"OK {args.command} {Path(args.review).name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
