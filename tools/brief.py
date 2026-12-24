"""Render the ready-to-send agent brief for one queue stage: task FACTS only (the agent definition carries the procedure).

    python tools/brief.py <queue.json> <stage-id> [--write | --out <path>]

Prints the brief (or, with --write, writes <project>/manifests/briefs/<stage>.<attempt>.md and prints its path).
`run_queue.py <q> next` calls write_brief() for every stage it starts. Templates: templates/briefs/<agent>.md with
{{placeholders}} (see FIELDS below); an agent without a template (orchestrator, human) gets no brief.

Facts: run id, task id, stage/attempt/lane/kind, <PROJECT> expanded, task_prefix, the input files that exist
(<manifests>/<task-id>.* and scripts/<task-id>.*), the task.json operation line and the newest script's line-1 marker
and line-2 parameter header quoted verbatim (O72), pre_warnings from the previous write in this run (R145/R154),
scout facts from the model index limited to the task's lookup_scopes, the earlier debug/write/verify files of a
retried task, and the notice board facts that match the task and its newest script (tools/board.py, O105).
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board  # noqa: E402
import model_index  # noqa: E402
import run_queue  # noqa: E402

TEMPLATES = Path(__file__).resolve().parent.parent / "templates" / "briefs"
FIELDS = ("run_id", "task_id", "stage", "attempt", "lane", "agent", "mode", "mode_rule", "project", "manifests",
          "task_prefix", "facts")
MODE_RULES = {
    "dryrun+write": "Combined stage (one agent): run the dry run with the script's dryrun params; then, ONLY if every "
                    "GO condition holds (dry-run report matches every expected.json item, the post-dry-run probe finds "
                    "nothing stayed, no NO_GO / NO_OP / ROLLBACK line, counts as expected), run the real write in "
                    "this same session with the script's write params and a new request marker. Any GO condition "
                    "missed: stop after the dry run, write.json status failed with the NO_GO values, no write. Log "
                    "both calls in one write.log.md; write.json describes the last call.",
    "dryrun": "Dry run only (plus the post-dry-run probe): never run the real write in this stage.",
    "write": "Real write: the dry run passed in its own stage; re-check the GO values it reported before the call.",
    "export": "Export only: read-only script, no model or drawing change, never save or sync.",
    "publish": "Publish only: no drawing change, never save.",
}
BOARD_AGENTS = ("scripter-revit", "scripter-acad", "script-checker", "script-debugger", "revit-scout", "acad-scout",
                "review-code", "review-design")
MAX_FILES = 40
MAX_ENTRIES = 30
HISTORY_KINDS = re.compile(r"\.(debug(\.c\d+)?|write(\.attempt\d+)?|verify|chatgpt|precheck(\.v\d+)?|review-code|review-design)\.json$|"
                           r"\.write\.log\.md$")


def project_dir(queue):
    return run_queue.manifests_dir(queue).parent


def task_prefix(queue, task_id):
    copy = run_queue.project_copy_path(queue.get("project"))
    try:
        prefix = model_index.load_json(copy).get("task_prefix") if copy and copy.is_file() else None
    except (OSError, ValueError):
        prefix = None
    own = task_id.split("-")[0]  # the registry and check_task key on the task id's prefix
    return own if prefix in (None, own) else f"{own} (project copy: {prefix})"


def input_files(manifests, task_id):
    rows = []
    for folder in (manifests, run_queue.SWARM / "scripts"):
        if folder.is_dir():
            rows += sorted(p for p in folder.glob(f"{task_id}.*") if p.is_file())
    return rows


def script_header(task_id, app):
    """(path, line 1, line 2) of the newest main script, verbatim."""
    import precheck_fast
    main = precheck_fast.discover_scripts(task_id, "lsp" if app == "acad" else "cs", run_queue.SWARM / "scripts")[0]
    if main is None:
        return None
    lines = main.read_text(encoding="utf-8-sig", errors="replace").splitlines()[:2]
    return main, *(lines + ["", ""])[:2]


def pre_warnings(queue, name, manifests):
    """'<n> from <file>' = post_warnings of the latest finished writer stage on the same lane in this run."""
    stage = queue["stages"][name]
    best = None
    for other, row in queue["stages"].items():
        if other == name or row["lane"] != stage["lane"] or row["status"] != "pass":
            continue
        if run_queue.stage_agent(queue, other, row) not in run_queue.WRITERS.values():
            continue
        finished = max((a.get("finished_at", 0) for a in row["attempts"]), default=0)
        if best is None or finished > best[0]:
            best = (finished, row["task"])
    if best is None:
        return "unknown: no earlier write in this run (use the SYNC A scout-warnings count)"
    path = manifests / f"{best[1]}.write.json"
    try:
        data = model_index.load_json(path)
        if data.get("run_id") == queue["run_id"] and isinstance(data.get("post_warnings"), int):
            return f"{data['post_warnings']} from {path.name} (previous write in this run)"
    except (OSError, ValueError):
        pass
    return f"unknown: {path.name} has no post_warnings for this run (read the count live)"


def scout_facts(queue, task):
    app = task.get("app")
    document_id = task.get("document_id") or (queue.get("project") or {}).get(f"{app}_document_id")
    scopes = task.get("lookup_scopes") or []
    if app not in model_index.APPS or not document_id:
        return ["(no model index: no app/document_id)"]
    if not scopes:
        return ["(task.json has no lookup_scopes: nothing cached is scoped to this task)"]
    data = model_index.read_index(app, document_id, queue["run_id"])
    found = model_index.lookup_scopes(data["scopes"], scopes)
    lines = []
    for scope, row in sorted(found.items()):
        entries = row["entries"]
        shown = json.dumps(entries[:MAX_ENTRIES], separators=(",", ":"))
        more = f" (+{len(entries) - MAX_ENTRIES} more)" if len(entries) > MAX_ENTRIES else ""
        lines.append(f"{scope} complete={str(row['complete']).lower()}: {shown}{more}")
    missing = [s for s in scopes if not any(k == model_index.scope_key(s) or k.startswith(model_index.scope_key(s) + ":")
                                            for k in found)]
    if missing:
        lines.append(f"not cached (or invalidated): {', '.join(missing)}")
    return lines


def facts(queue, name):
    stage = queue["stages"][name]
    task_id = stage["task"]
    manifests = project_dir(queue) / "manifests"
    agent = run_queue.stage_agent(queue, name, stage)
    task_path = manifests / f"{task_id}.task.json"
    try:
        task = model_index.load_json(task_path) if task_path.is_file() else None
    except (OSError, ValueError):
        task = None
    out = []
    files = input_files(manifests, task_id)
    out.append("Input files that exist now:" if files else "Input files: none found for this task id yet")
    out += [f"- {p.as_posix()}" for p in files[:MAX_FILES]]
    if len(files) > MAX_FILES:
        out.append(f"- (+{len(files) - MAX_FILES} more: {manifests.as_posix()}/{task_id}.*)")
    if task is not None:
        out.append("task.json (verbatim):")
        out.append(f'  "operation": {json.dumps(task.get("operation"))}')
        for key in ("params", "mode", "run_flags", "flags"):
            if key in task:
                out.append(f'  "{key}": {json.dumps(task[key])}')
        if task.get("target_ids"):
            out.append(f'  "target_ids": {json.dumps(task["target_ids"])[:600]}')
    app = (task or {}).get("app") or run_queue.task_app(queue, stage)
    header = script_header(task_id, app) if app in ("revit", "acad") else None
    if header:
        path, line1, line2 = header
        out.append(f"Newest script {path.name} lines 1-2 (verbatim; params and mode word come from here, O72):")
        out += [f"  {line1}", f"  {line2}"]
    if agent in run_queue.WRITERS.values() or agent == "verifier":
        out.append(f"pre_warnings: {pre_warnings(queue, name, manifests)}")
    if task is not None and agent in ("revit-writer", "acad-writer", "verifier", "revit-scout", "acad-scout"):
        out.append("Scout facts (model index, this task's lookup_scopes only):")
        out += [f"  {line}" for line in scout_facts(queue, task)]
    if agent in BOARD_AGENTS:
        known = board.notes([p for p in (task_path, header[0] if header else None) if p and p.is_file()])
        if known:
            out.append("Notice board (confirmed facts that match this task; use them):")
            out += [f"  {line}" for line in known]
    retried = len(stage["attempts"]) > 1 or (queue.get("debug") or {}).get(task_id)
    if retried:
        prior = [p for p in files if HISTORY_KINDS.search(p.name)]
        cycles = (queue.get("debug") or {}).get(task_id) or []
        out.append(f"RETRY: attempt {len(stage['attempts'])}, debug failures {len(cycles)}"
                   + (f", last cause: {cycles[-1]['cause']}" if cycles else ""))
        out += [f"  prior: {p.as_posix()}" for p in prior] or ["  prior: (no debug/write/verify files found)"]
    return "\n".join(out)


def values(queue, name):
    stage = queue["stages"][name]
    kind = run_queue.stage_kind(name, stage)
    return {"run_id": queue["run_id"], "task_id": stage["task"], "stage": name,
            "attempt": str(max(len(stage["attempts"]), 1)), "lane": stage["lane"],
            "agent": run_queue.stage_agent(queue, name, stage) or "", "mode": kind or "n/a",
            "mode_rule": MODE_RULES.get(kind, ""),
            "project": project_dir(queue).as_posix(), "manifests": (project_dir(queue) / "manifests").as_posix(),
            "task_prefix": task_prefix(queue, stage["task"]), "facts": facts(queue, name)}


def template_for(agent):
    path = TEMPLATES / f"{agent}.md"
    return path.read_text(encoding="utf-8") if agent and path.is_file() else None


def render(queue, name):
    """The brief text, or None when the stage's agent has no template."""
    stage = queue["stages"][name]
    text = template_for(run_queue.stage_agent(queue, name, stage))
    if text is None:
        return None
    data = values(queue, name)
    return re.sub(r"\{\{(\w+)\}\}", lambda m: data.get(m.group(1), m.group(0)), text).rstrip() + "\n"


def brief_path(queue, name):
    attempt = max(len(queue["stages"][name]["attempts"]), 1)
    return project_dir(queue) / "manifests" / "briefs" / f"{name}.{attempt}.md"


def write_brief(queue, name, out=None):
    """Write the brief; returns its path, or None when the agent has no template."""
    text = render(queue, name)
    if text is None:
        return None
    path = Path(out) if out else brief_path(queue, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("queue", type=Path)
    parser.add_argument("stage")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true")
    group.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        queue = model_index.load_json(args.queue)
        if args.stage not in queue["stages"]:
            raise ValueError(f"unknown stage {args.stage}")
        if args.write or args.out:
            path = write_brief(queue, args.stage, args.out)
            print(json.dumps({"stage": args.stage, "brief": path.as_posix() if path else None}))
        else:
            text = render(queue, args.stage)
            print(text if text is not None else f"(no brief template for agent "
                                                 f"{run_queue.stage_agent(queue, args.stage, queue['stages'][args.stage])})")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
