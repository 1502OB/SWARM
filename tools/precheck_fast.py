"""Deterministic fast path of the script-checker gate for LOW-RISK Revit .cs tasks (2026-12-11 speed pass).

    python tools/precheck_fast.py <task.json> [--script <main.cs>] [--cleanup <cleanup.cs>] [--expected <e.json>]
                                  [--replace] [--check-only]
    python tools/precheck_fast.py --task-id <TASK-ID> [--project-folder <dir>] [--replace] [--check-only]

--task-id (O96 / A72, 2026-12-14; WA17 re-versioned tasks up to v21): finds <task>.task.json itself and prechecks the
HIGHEST version script in swarm/scripts/ (<task>.cs or <task>.v<n>.cs; probes <task>.vprobe.cs are skipped) with its
matching cleanup (<task>.v<n>.cleanup[.v<m>].cs for that version; else the newest cleanup of an earlier version, e.g.
<task>.cleanup.cs) and <manifests>/<task>.expected.json. task.json is looked up in: --project-folder (a project folder,
its manifests folder, absolute or "swarm/<name>" / "<name>"), else the active-project registry entry for the task
prefix (tools/project_pointer.py / claude/hooks/projects.py: <project_folder>/manifests), else the one
swarm/*/manifests/<task>.task.json (several = error), else swarm/manifests. It first prints one line
"chose: <script> (v<n>) cleanup: <file|none> task: <task.json>", then the usual output line.

Runs in-process what script-checker's step 1 runs (tools/revit_cs_check.py: the bridge-exact compile of the script AND
its cleanup, the L1-L16 contract lint, the G1-G4 gotcha rules) and, only when everything is clean AND the task is
low-risk, writes <task>.precheck.json in exactly script-checker's format (same `toolchain`, per-script `sha256`, and
top-level `bound` from revit_cs_check.bound_for, so writers' --reuse-precheck accepts it unchanged) plus
"checker": "precheck_fast". Anything else is left to script-checker (the LLM review of the script against the task).

Exit 0 = PASS written (prints one JSON line), 3 = "needs script-checker: <why>" (nothing written; a toolchain problem
is reported the same way), 2 = <task>.precheck.json already exists (never overwritten; --replace first copies it to
<task>.precheck.v<n>.json, O64) or bad input. --check-only decides without writing (exit 0/3).

Scripts: swarm/scripts/<task-id>[.v<n>].cs (highest version) and <task-id>[.v<n>].cleanup[.v<n>].cs (highest), or
--script / --cleanup. expected.json: <manifests>/<task-id>.expected.json next to the task.json (or --expected).

LOW-RISK RULE (all must hold; otherwise exit 3):
 R1  task.json app == "revit" and the task is one of
       read-only class: operation is read-only / export-* (export-sheet, export-sheets, export-pdf, ...), or
       edit class:      operation starts with set- / edit- / rename- / update- / fill- / retext- / relabel-
                        (parameter, text and schedule-text edits on named targets)
 R2  no high-risk word in operation or change (case-insensitive): delete, remove, purge, demolish, create, place,
     draw, route/reroute, move, copy, duplicate, mirror, rotate, resize, split, join, connect, tee, reload,
     load family, family, transfer, system type, pipe type, routing, units, shared parameter/type, template,
     workset, standards, geometry, model-wide / project-wide / all sheets / all views / every sheet / every view / whole model
 R3  the script code (comments and strings blanked) makes no delete / create / move / copy / family / type-change /
     system-type / units call (DELETE_CREATE_RE below); a read-only-class script makes no model change at all
     (revit_cs_check.WRITE_RE)
 R4  the main script's line 1 is the marker `// <task-id> ...` (the writer passes it as expectMarker)
 R5  no run or debug history for the task (<task>.write.log.md, <task>.debug*.json): retries go to script-checker
 R6  an edit-class task has its expected.json (the verifier needs it)
 R7  revit_cs_check: every file compiles; no lint errors and NO lint warnings at all (G0-G4 included); no gotcha
     waiver (a waiver needs script-checker to accept its reason); compile warnings only CS0618/CS0612 (obsolete API);
     transactionMode declared in the header
"""
import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model_index  # noqa: E402
import revit_cs_check as rc  # noqa: E402

CHECKER = "precheck_fast"

READ_ONLY_OP_RE = re.compile(r"^(read[-_ ]?only|export([-_ ][\w-]+)?)$", re.I)
EDIT_OP_RE = re.compile(r"^(set|edit|rename|update|fill|retext|relabel)[-_ ]", re.I)
RISK_WORDS_RE = re.compile(
    r"\b(delet\w*|remov\w*|purg\w*|demolish\w*|creat\w*|plac\w*|draw\w*|drawn|re-?rout\w*|rout\w*|mov\w*|cop(y|ies|ied)|"
    r"duplicat\w*|mirror\w*|rotat\w*|resiz\w*|split\w*|join\w*|connect\w*|disconnect\w*|tees?|re-?load\w*|load(ed|ing)?[- ]famil\w*|loadfamily|"
    r"famil(y|ies)|transfer\w*|system[- ]types?|pipe[- ]types?|routing|units?|shared[- ](param\w*|types?)|"
    r"templates?|worksets?|standards|geometry|model[- ]wide|project[- ]wide|whole model|all (sheets|views)|"
    r"every (sheet|view))\b", re.I)
DELETE_CREATE_RE = re.compile(
    r"\.\s*Delete\s*\(|\bDocument\s*\.\s*Delete\b|\.\s*Create\s*\.\s*New\w*\s*\(|\b\w+\s*\.\s*Create\w*\s*\(|"
    r"\bNew[A-Z]\w*Instance\s*\(|\bElementTransformUtils\b|\.\s*(Move|Rotate|Mirror|Duplicate|CopyElements)\s*\(|"
    r"\bLocation\w*\s*\.\s*(Move|Rotate)\b|\.\s*(LoadFamily\w*|EditFamily|ChangeTypeId|SetSystemType)\s*\(|"
    r"RBS_PIPING_SYSTEM_TYPE_PARAM|\bSetUnits\s*\(|\bRoutingPreference|\bBreakCurve\s*\(|\.\s*ConnectTo\s*\(")
OK_COMPILE_WARN = {"CS0618", "CS0612"}
VERSION_RE = r"(?:\.v(\d+)([a-z]?))?"


class NeedsChecker(Exception):
    """Not decidable here: the task goes to script-checker."""


def _version(match, *groups):
    for g in groups:
        if match.group(g):
            return (int(match.group(g)), match.group(g + 1) or "")
    return (1, "")


def discover_scripts(task_id, ext="cs", folder=None):
    """(main, cleanup, unrecognised) newest versions of scripts/<task>[.v<n>].<ext> and its cleanup; Paths or None."""
    folder = Path(folder or model_index.SWARM / "scripts")
    tid = re.escape(task_id)
    main_re = re.compile(rf"^{tid}{VERSION_RE}\.{ext}$", re.I)
    clean_re = re.compile(rf"^{tid}{VERSION_RE}\.cleanup{VERSION_RE}\.{ext}$", re.I)
    mains, cleans, other = [], [], []
    for path in folder.glob(f"{task_id}.*{ext}") if folder.is_dir() else ():
        if not path.name.lower().endswith("." + ext) or path.name.lower().endswith(f".vprobe.{ext}"):
            continue  # verify probes (<task>.vprobe.cs) are not the run script
        m = main_re.match(path.name)
        c = clean_re.match(path.name)
        if m:
            mains.append((_version(m, 1), path))
        elif c:
            cleans.append((_version(c, 3, 1), path))
        else:
            other.append(path)
    pick = lambda rows: max(rows, key=lambda r: r[0])[1] if rows else None  # noqa: E731
    return pick(mains), pick(cleans), other


def latest_for_task(task_id, ext="cs", folder=None):
    """--task-id pick: the highest-version main script and the cleanup matching that version.
    {"main", "version", "cleanup", "cleanup_rule", "other"}; main None when there is no script."""
    folder = Path(folder or model_index.SWARM / "scripts")
    tid = re.escape(task_id)
    main_re = re.compile(rf"^{tid}{VERSION_RE}\.{ext}$", re.I)
    clean_re = re.compile(rf"^{tid}{VERSION_RE}\.cleanup{VERSION_RE}\.{ext}$", re.I)
    mains, cleans = [], []
    main, _, other = discover_scripts(task_id, ext, folder)
    for path in folder.glob(f"{task_id}.*{ext}") if folder.is_dir() else ():
        m, c = main_re.match(path.name), clean_re.match(path.name)
        if m:
            mains.append((_version(m, 1), path))
        elif c:  # (version of the main it belongs to, its own cleanup version)
            cleans.append((_version(c, 1), _version(c, 3), path))
    out = {"main": main, "version": None, "cleanup": None, "cleanup_rule": "none", "other": other}
    if main is None:
        return out
    version = max(mains, key=lambda r: r[0])[0]
    out["version"] = version
    same = [r for r in cleans if r[0] == version]
    earlier = [r for r in cleans if r[0] < version]
    if same:
        out["cleanup"], out["cleanup_rule"] = max(same, key=lambda r: r[1])[2], "same version"
    elif earlier:
        out["cleanup"], out["cleanup_rule"] = max(earlier, key=lambda r: (r[0], r[1]))[2], "newest earlier version"
    return out


def _version_text(version):
    return f"v{version[0]}{version[1]}" if version else "v?"


def find_task_json(task_id, project_folder=None):
    """Path of <task>.task.json (lookup order in the module docstring); ValueError naming what was searched."""
    swarm = Path(model_index.SWARM)
    name = f"{task_id}.task.json"
    searched = []

    def in_folder(folder):
        for cand in (folder / "manifests" / name, folder / name):
            searched.append(cand.as_posix())
            if cand.is_file():
                return cand
        return None

    if project_folder:
        given = Path(project_folder)
        bases = [given] if given.is_absolute() else [swarm.parent / given, swarm / given, Path.cwd() / given]
        for base in bases:
            hit = in_folder(base)
            if hit:
                return hit
        raise ValueError(f"no {name} under --project-folder {project_folder} (searched {searched})")
    try:
        if str(swarm / "claude" / "hooks") not in sys.path:
            sys.path.insert(0, str(swarm / "claude" / "hooks"))
        import projects  # noqa: E402 - the registry module (claude/hooks/projects.py)
        entry = projects.for_task_id(task_id)
    except (ImportError, OSError, ValueError):
        entry = None
    if entry and entry.get("project_folder"):
        folder = Path(entry["project_folder"])
        hit = in_folder(folder if folder.is_absolute() else swarm.parent / folder)
        if hit:
            return hit
    hits = sorted(swarm.glob(f"*/manifests/{name}"))
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        raise ValueError(f"{name} is in several projects {[h.as_posix() for h in hits][:4]}: pass --project-folder")
    hit = in_folder(swarm)
    if hit:
        return hit
    raise ValueError(f"no {name} found (registry entry for prefix {task_id.split('-', 1)[0]!r}, "
                     f"swarm/*/manifests, swarm/manifests): pass --project-folder")


def risk_problem(task, codes):
    """None if the task is low-risk (R1-R3), else why not. codes = {path: source text}."""
    if task.get("app") != "revit":
        return f"app {task.get('app')!r} is not revit"
    op = str(task.get("operation") or "").strip()
    read_only = bool(READ_ONLY_OP_RE.match(op))
    if not read_only and not EDIT_OP_RE.match(op):
        return f"operation {op!r} is not a low-risk class (read-only/export-* or set-/edit-/rename-/... edits)"
    for field in ("operation", "change"):
        hit = RISK_WORDS_RE.search(str(task.get(field) or ""))
        if hit:
            return f"task.json {field} mentions '{hit.group(0)}' (delete/create/move/model-wide/shared-type work)"
    for path, code in codes.items():
        blanked = rc.blank(code)
        hit = DELETE_CREATE_RE.search(blanked)
        if hit:
            return f"{Path(path).name} line {rc.line_of(code, hit.start())}: `{hit.group(0).strip()}` (delete/create/move/type call)"
        if read_only and ".cleanup." not in Path(path).name.lower():
            hit = rc.WRITE_RE.search(blanked)
            if hit and not hit.group(0).startswith("new"):
                return f"read-only task but {Path(path).name} line {rc.line_of(code, hit.start())} changes the model"
    return None


def evidence_problem(rows):
    """None if every revit_cs_check row is spotless (R7), else why not."""
    for row in rows:
        name = Path(row["file"]).name
        comp, lint = row["compile"], row["lint"]
        if comp["errors"]:
            e = comp["errors"][0]
            return f"{name} compile error {e['id']} line {e['line']}: {e['message'][:120]}"
        if lint["errors"]:
            e = lint["errors"][0]
            return f"{name} lint error {e['rule']} line {e['line']}"
        if lint["warnings"]:
            w = lint["warnings"][0]
            return f"{name} lint warning {w['rule']} line {w['line']} (script-checker decides warnings)"
        if lint.get("waivers"):
            w = lint["waivers"][0]
            return f"{name} carries a gotcha waiver {w['rule']} (script-checker judges the reason)"
        bad = [w for w in comp["warnings"] if w["id"] not in OK_COMPILE_WARN]
        if bad:
            return f"{name} compile warning {bad[0]['id']} line {bad[0]['line']}"
        if not row.get("transaction_mode_declared"):
            return f"{name} header does not declare transactionMode"
    return None


def precheck_record(task, rows, bound, read_only, expected_exists):
    """The precheck.json script-checker would write for a clean, low-risk task (precheck.schema.json)."""
    toolchains = {row["toolchain"] for row in rows}
    if len(toolchains) != 1:
        raise NeedsChecker("toolchain changed during the check")
    scripts = [{"path": row["file"], "sha256": row["sha256"], "compile": "PASS", "compile_errors": [],
                "lint_errors": [], "warnings": row["compile"]["warnings"], "transaction_mode": row["transaction_mode"]}
               for row in rows]
    findings = [{"severity": "minor", "file": row["file"], "line": w["line"], "rule": w["id"],
                 "what": f"{w['message']} ({w.get('why', 'compiler warning')})", "fix": "optional"}
                for row in rows for w in row["compile"]["warnings"]]
    return {"run_id": task["run_id"], "task_id": task["task_id"], "status": "PASS",
            "checked_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "toolchain": toolchains.pop(), "bound": bound, "scripts": scripts, "findings": findings,
            "dryrun_readonly": "not_applicable" if read_only else "yes",
            "expected_covered": "partial" if expected_exists else "no_expected",
            "checker": CHECKER,
            "notes": ("precheck_fast: deterministic gate only (bridge-exact compile, L1-L16 lint and G1-G4 clean, no "
                      "warnings; low-risk rule R1-R7 in tools/precheck_fast.py). Not an LLM review: expected.json "
                      "coverage and target resolution were not reviewed (expected_covered partial); dryrun_readonly "
                      "from the lint (L4/L5 clean).")}


def next_version_path(precheck_path):
    n = 1
    while True:
        candidate = precheck_path.with_name(precheck_path.name.replace(".precheck.json", f".precheck.v{n}.json"))
        if not candidate.exists():
            return candidate
        n += 1


NO_CLEANUP = object()  # --task-id chose "no cleanup": do not fall back to discovery


def decide(task_path, script=None, cleanup=None, expected=None):
    """(record, precheck_path) for a PASS; raises NeedsChecker with the reason otherwise."""
    task_path = Path(task_path)
    task = json.loads(task_path.read_text(encoding="utf-8-sig"))
    task_id, run_id = task.get("task_id"), task.get("run_id")
    if not task_id or not run_id:
        raise ValueError("task.json needs task_id and run_id")
    man = task_path.resolve().parent
    if task.get("app") != "revit":
        raise NeedsChecker(f"app {task.get('app')!r}: precheck_fast covers Revit .cs tasks only")
    history = [p.name for p in (man / f"{task_id}.write.log.md",) if p.exists()]
    history += [p.name for p in man.glob(f"{task_id}.debug*.json")]
    if history:
        raise NeedsChecker(f"task has run/debug history ({', '.join(sorted(history)[:3])}): retries get the full review")
    found_main, found_clean, other = discover_scripts(task_id)
    main = Path(script) if script else found_main
    clean = None if cleanup is NO_CLEANUP else Path(cleanup) if cleanup else found_clean
    if main is None or not main.is_file():
        raise NeedsChecker(f"no script scripts/{task_id}[.v<n>].cs")
    if not script and other:
        raise NeedsChecker(f"unrecognised script names {[p.name for p in other][:3]}: say which file runs")
    paths = [str(main)] + ([str(clean)] if clean else [])
    for p in paths:
        if not Path(p).is_file():
            raise ValueError(f"no such script {p}")
    sources = {p: rc.read_source(p) for p in paths}
    first = sources[str(main)][1].split("\n", 1)[0].strip()
    if not re.match(rf"//\s*{re.escape(task_id)}\b", first):
        raise NeedsChecker(f"line 1 of {main.name} is not the marker '// {task_id} v<n>' (R4)")
    problem = risk_problem(task, {p: code for p, (_, code) in sources.items()})
    if problem:
        raise NeedsChecker(problem)
    expected_path = Path(expected) if expected else man / f"{task_id}.expected.json"
    read_only = bool(READ_ONLY_OP_RE.match(str(task.get("operation") or "").strip()))
    if not read_only and not expected_path.is_file():
        raise NeedsChecker(f"no expected.json ({expected_path.name}) for an edit task (R6)")
    bound = rc.bound_for(task_path, expected_path)
    try:
        rows = rc.check(paths, sources, bound=bound)
    except SystemExit as error:  # revit_cs_check reports a missing toolchain / host failure this way
        raise NeedsChecker(f"revit_cs_check unavailable ({str(error)[:160]})") from None
    problem = evidence_problem(rows)
    if problem:
        raise NeedsChecker(problem)
    # The files must not have changed while compiling (the writer re-hashes them).
    for p, (digest, _) in sources.items():
        if rc.read_source(p)[0] != digest:  # prelude scripts: sha of the combined text, as the writer computes it
            raise NeedsChecker(f"{Path(p).name} changed during the check")
    if rc.bound_for(task_path, expected_path) != bound:
        raise NeedsChecker("task.json or expected.json changed during the check")
    return precheck_record(task, rows, bound, read_only, expected_path.is_file()), man / f"{task_id}.precheck.json"


def run(task_path, script=None, cleanup=None, expected=None, replace=False, check_only=False):
    """(exit code, result dict). Never raises for a NeedsChecker case."""
    task_path = Path(task_path)
    try:
        task = json.loads(task_path.read_text(encoding="utf-8-sig"))
        target = task_path.resolve().parent / f"{task.get('task_id')}.precheck.json"
    except (OSError, ValueError) as error:
        return 2, {"status": "ERROR", "reason": f"bad task.json: {error}"}
    if target.exists() and not replace and not check_only:
        return 2, {"status": "EXISTS", "precheck": target.as_posix(),
                   "reason": "precheck.json exists; never overwritten (pass --replace to keep it as .v<n> and write)"}
    try:
        record, target = decide(task_path, script, cleanup, expected)
    except NeedsChecker as why:
        return 3, {"status": "NEEDS_CHECKER", "reason": f"needs script-checker: {why}"}
    except (OSError, ValueError, KeyError, TypeError) as error:
        return 2, {"status": "ERROR", "reason": str(error)}
    if check_only:
        return 0, {"status": "PASS", "written": None, "checker": CHECKER}
    kept = None
    if target.exists():
        kept = next_version_path(target)
        shutil.copy2(target, kept)
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(target)
    out = {"status": "PASS", "written": target.as_posix(), "checker": CHECKER,
           "scripts": [Path(s["path"]).name for s in record["scripts"]]}
    if kept:
        out["previous_kept"] = kept.as_posix()
    return 0, out


def run_task_id(task_id, project_folder=None, replace=False, check_only=False):
    """(exit code, result dict, chose line) for --task-id: the task.json and the highest script version are found here."""
    try:
        task_path = find_task_json(task_id, project_folder)
    except ValueError as error:
        return 2, {"status": "ERROR", "reason": str(error)}, f"chose: nothing (task.json not found for {task_id})"
    pick = latest_for_task(task_id)
    clean = pick["cleanup"]
    chose = (f"chose: {pick['main'].name if pick['main'] else 'no script'} ({_version_text(pick['version'])}) "
             f"cleanup: {clean.name + ' (' + pick['cleanup_rule'] + ')' if clean else 'none'} task: {task_path.as_posix()}")
    if pick["main"] is None:
        return 3, {"status": "NEEDS_CHECKER", "reason": f"needs script-checker: no script scripts/{task_id}[.v<n>].cs"}, chose
    if pick["other"]:
        return 3, {"status": "NEEDS_CHECKER", "reason": f"needs script-checker: unrecognised script names "
                   f"{[p.name for p in pick['other']][:3]}: say which file runs (--script)"}, chose
    code, out = run(task_path, str(pick["main"]), str(clean) if clean else NO_CLEANUP, None, replace, check_only)
    out["chose"] = {"script": pick["main"].name, "version": _version_text(pick["version"]),
                    "cleanup": clean.name if clean else None, "task": task_path.as_posix()}
    return code, out, chose


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("task", type=Path, nargs="?")
    parser.add_argument("--task-id", help="find the task.json and precheck the highest script version (O96)")
    parser.add_argument("--project-folder", help="with --task-id: the project (or its manifests) folder")
    parser.add_argument("--script")
    parser.add_argument("--cleanup")
    parser.add_argument("--expected")
    parser.add_argument("--replace", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args(argv)
    if bool(args.task) == bool(args.task_id):
        parser.error("give either <task.json> or --task-id")
    if args.task_id:
        if args.script or args.cleanup or args.expected:
            parser.error("--task-id picks the script, cleanup and expected.json itself; use <task.json> with --script")
        code, out, chose = run_task_id(args.task_id, args.project_folder, args.replace, args.check_only)
        print(chose)
    else:
        if args.project_folder:
            parser.error("--project-folder needs --task-id")
        code, out = run(args.task, args.script, args.cleanup, args.expected, args.replace, args.check_only)
    print(out["reason"] if code == 3 else json.dumps(out))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
