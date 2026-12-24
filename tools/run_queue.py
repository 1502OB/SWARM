"""Plan and time the ready stages of a swarm run. The main session owns the queue and dispatches agents.

    python tools/run_queue.py <queue.json> init <plan.json> [--project-folder F] [--project-number N]
                                              [--revit-document-id ID] [--acad-document-id ID]
    python tools/run_queue.py <queue.json> init --from-table <REVISION_PLAN.md> [--dw] [--tasks ID,...]
                                              [--run-id ID] [--prefix P] [--app revit|acad] [same four overrides]
    python tools/run_queue.py <queue.json> project [same four overrides]   (show / correct the stored project)
    python tools/run_queue.py <queue.json> add <plan.json>
    python tools/run_queue.py <queue.json> ready
    python tools/run_queue.py <queue.json> start <stage-id>
    python tools/run_queue.py <queue.json> next [--finish <stage-id> <pass|fail|uncertain> [--scout <scout.json>]
                                              [--invalidate <scope> ...] [--invalidate-all]] [--max N]
                                              [--no-briefs] [--fast-precheck]
    python tools/run_queue.py <queue.json> finish <stage-id> <pass|fail|uncertain> [--scout <scout.json>]
                                              [--invalidate <scope> ...] [--invalidate-all]
    python tools/run_queue.py <queue.json> resolve <stage-id> <pass|fail>
    python tools/run_queue.py <queue.json> retry <stage-id> [--after <stage-id> ...]
    python tools/run_queue.py <queue.json> fail-cycle <task-id> --cause "<one line>" [--landed yes|no|maybe]
                                              [--approved-extra "<Jeremy's words>"]
    python tools/run_queue.py <queue.json> cycles
    python tools/run_queue.py <queue.json> report

init stores project_folder, project_number, revit_document_id and acad_document_id from swarm/manifests/project.json
(flags override), writes <project_folder>/manifests/project.json (the project's own copy) if it is missing, and
registers the run in the active-project registry swarm/manifests/active/<task_prefix>.json (claude/hooks/projects.py).
start re-checks that registry entry (2026-12-11, concurrent projects): if it is missing, expired or not this run's, it
re-registers it from the project's own copy with this run_id ("pointer_registered" in the output). It never writes
swarm/manifests/project.json and never touches another project's entry; with no own copy it refuses (exit 2).
finish does the model-index work (app = the stage lane, revit/acad only): --scout merges the scout's index_scopes,
--invalidate invalidates the named scopes (reason write), --invalidate-all and every `uncertain` outcome invalidate
the whole document (reason uncertain). Merge runs before invalidate. The attempt records it as "index".
next (2026-12-11) = finish (same validation and model-index work) + start every dispatchable stage (one per revit/acad
lane, same pointer check as start) + check_task.py for writer stages (exit 1/2/3 = left ready, listed in "blocked") +
a brief per started stage (tools/brief.py -> <project>/manifests/briefs/<stage>.<attempt>.md). One JSON line:
{"run_id","finished","started":[{"stage","task","lane","agent","kind"?,"check","brief"}],"blocked":[{...,"reason"}],
"waiting_on":[{"stage","task","lane","status"}],"human":[{"stage","task"}],"pending":n,"auto_passed"?:[...]}.
init --from-table (2026-12-14, O94) converts the plan's task table with tools/plan_table.py, writes the plan next to the
queue (<queue>.from-table.plan.json) and adds the converter summary ("table": skipped rows, unresolved holds) to the
output; review it like the plan_table.py output.
Finishing a script-*/debug-* stage of a Revit task with pass (2026-12-23, J26) reads the newest script: when it is
high-risk (claude/hooks/run_stops.py) the stages review-code-<task> and review-design-<task> are added and the task's
real write waits for them ("reviews" in the output). Send up to 10 ready review stages of one seat to ONE agent.
fail-cycle counts failures per task (dry-run-driven redesigns too) and prints the next step from DEBUG_LADDER;
--approved-extra also raises the live version limit by one (tools/stops.py, J27).
Exit 0 = ok, 2 = input/state error (nothing changed), 4 = fail-cycle says stop and ask Jeremy.
"""
import argparse
from collections import Counter
from graphlib import TopologicalSorter
import json
import re
import time
from pathlib import Path

import sys
import model_index
from model_index import SWARM, identity, load_json, save_json

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "claude" / "hooks"))
import projects  # noqa: E402
import run_stops  # noqa: E402

BRIDGES = {"revit", "acad"}
LANES = BRIDGES | {"offline", "tracker", "human"}
AGENT_LIMIT = 20
PROJECT_FIELDS = ("project_folder", "project_number", "revit_document_id", "acad_document_id")

DEBUG_LADDER = (
    {"failure": 1, "next": "debugger-c1", "model": "sonnet", "effort": "xhigh",
     "note": "script-debugger (sonnet), cycle 1: writes scripts/{task}.v<n>.* and manifests/{task}.debug.json"},
    {"failure": 2, "next": "debugger-c2", "model": "opus", "effort": "medium",
     "note": "script-debugger with model override opus, ChatGPT second opinion (mcp__chatgpt__chatgpt, logged in "
             "manifests/{task}.chatgpt.json), writes manifests/{task}.debug.c2.json"},
    {"failure": 3, "next": "stop-ask-jeremy", "model": None,
     "note": "ladder exhausted: stop and show Jeremy the causes; mark {task} FAIL unless he approves one more "
             "cycle (then re-run fail-cycle with --approved-extra \"<his words>\")"},
)
DEBUG_EXTRA = {"next": "debugger-extra", "model": "opus", "effort": "medium",
               "note": "Jeremy approved an extra cycle: script-debugger with model override opus, writes "
                       "manifests/{task}.debug.c{n}.json"}
DEBUG_LADDER_DOC = """Debug ladder: the single source of truth is DEBUG_LADDER, applied by `run_queue.py fail-cycle`.

Call fail-cycle on EVERY failure of a task: compile error, dry run failing its GO conditions or forcing a redesign,
writer failed/rolled_back, verifier FAIL. Failure 1 -> debugger-c1 (script-debugger, sonnet). Failure 2 ->
debugger-c2 (script-debugger with model override opus, ChatGPT second opinion, writes <task>.debug.c2.json).
Failure 3 and later -> stop-ask-jeremy (exit 4), unless --approved-extra records Jeremy's words for this failure
(then debugger-extra, opus, writes <task>.debug.c<n>.json). Given right after a stop, --approved-extra answers that
stop (same failure number, no new count). --landed yes|maybe adds "needs_jeremy_go": true:
Jeremy's go before any writer runs the next version.
"""


def new_queue(plan, now):
    stages = {}
    for entry in plan["stages"]:
        name, task, lane = (entry[key] for key in ("id", "task", "lane"))
        after = entry.get("after", [])
        if not all(isinstance(v, str) and v for v in (name, task, lane)):
            raise ValueError("stage id, task and lane must be nonempty strings")
        if name in stages or lane not in LANES:
            raise ValueError(f"duplicate stage or unknown lane: {name} ({lane})")
        if not isinstance(after, list) or any(not isinstance(d, str) for d in after):
            raise ValueError(f"{name}: after must be a list of stage IDs")
        stages[name] = {"task": task, "lane": lane, "after": after, "attempts": [], "status": "pending",
                        "ready_at": None}
        for key in ("agent", "kind"):  # optional (2026-12-11, `next`); absent = inferred from the stage id
            if key in entry:
                if not isinstance(entry[key], str) or not entry[key].strip():
                    raise ValueError(f"{name}: {key} must be a nonempty string")
                stages[name][key] = entry[key].strip()
    if not stages or not isinstance(plan["run_id"], str) or not plan["run_id"].strip():
        raise ValueError("plan needs a run ID and stages")
    missing = {d for stage in stages.values() for d in stage["after"] if d not in stages}
    if missing:
        raise ValueError(f"unknown dependencies: {', '.join(sorted(missing))}")
    TopologicalSorter({name: stage["after"] for name, stage in stages.items()}).prepare()
    queue = {"run_id": plan["run_id"], "stages": stages}
    mark_ready(queue, now)
    return queue


def mark_ready(queue, now):
    stages = queue["stages"]
    for stage in stages.values():
        if stage["status"] == "pending" and stage["ready_at"] is None and all(
                stages[dep]["status"] == "pass" for dep in stage["after"]):
            stage["ready_at"] = now


def available(queue, skip=()):
    stages = queue["stages"]
    busy = {stage["lane"] for stage in stages.values()
            if stage["status"] in ("running", "uncertain") and stage["lane"] != "offline"}
    slots = AGENT_LIMIT - sum(stage["lane"] in BRIDGES | {"offline"} and stage["status"] == "running"
                              for stage in stages.values())
    active_apps = {stage["lane"] for stage in stages.values()
                   if stage["lane"] in BRIDGES and stage["status"] in ("pending", "running", "uncertain")}
    for name, stage in sorted(stages.items(), key=lambda pair: pair[1]["lane"] not in BRIDGES):
        lane = stage["lane"]
        reserved = len(active_apps - busy) if lane == "offline" else 0
        if name in skip:
            continue
        if stage["status"] == "pending" and stage["ready_at"] is not None and lane not in busy and (
                slots > reserved or lane in {"human", "tracker"}):
            yield name, stage
            if lane != "offline":
                busy.add(lane)
            if lane in BRIDGES | {"offline"}:
                slots -= 1


def transition(queue, command, name, outcome, now, after=()):
    stages = queue["stages"]
    stage = stages[name]
    state = stage["status"]
    if command == "start" and name in dict(available(queue)):
        stage["status"] = "running"
        stage["attempts"].append({"ready_at": stage["ready_at"], "started_at": now})
    elif command == "finish" and state == "running":
        if outcome == "uncertain" and stage["lane"] not in BRIDGES:
            raise ValueError("only bridge stages can hold a lane for reconciliation")
        stage["status"] = outcome
        stage["attempts"][-1].update(finished_at=now, outcome=outcome)
    elif command == "resolve" and state == "uncertain":
        stage["status"] = outcome
        stage["attempts"][-1].update(resolved_at=now, resolution=outcome)
    elif command == "retry" and state == "fail":
        dependencies = list(dict.fromkeys([*stage["after"], *after]))
        if any(dep not in stages for dep in dependencies):
            raise ValueError("retry dependency is missing")
        graph = {item: row["after"] for item, row in stages.items()}
        graph[name] = dependencies
        TopologicalSorter(graph).prepare()
        stage.update(status="pending", ready_at=None, after=dependencies)
    else:
        raise ValueError(f"{name}: cannot {command} from {state}")
    mark_ready(queue, now)


# ---- project pointer (swarm/manifests/project.json is shared by every session)
def pointer_path():
    return SWARM / "manifests" / "project.json"


def project_copy_path(project):
    """<project_folder>/manifests/project.json; project_folder ("swarm/<name>") is relative to SWARM's parent."""
    folder = (project or {}).get("project_folder")
    return SWARM.parent / folder / "manifests" / "project.json" if folder else None


def same_folder(left, right):
    return bool(left) and identity(left).rstrip("/") == identity(right).rstrip("/")


def read_pointer():
    try:
        data = load_json(pointer_path())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def project_from_pointer(overrides):
    """The project for init: its own copy <project_folder>/manifests/project.json when --project-folder names one
    (2026-12-11: the shared pointer may belong to another live project), else swarm/manifests/project.json."""
    pointer = read_pointer()
    folder = overrides.get("project_folder")
    if folder:
        own = project_copy_path({"project_folder": folder})
        if own is not None and own.is_file():
            data = load_json(own)
            if isinstance(data, dict):
                pointer = data
    project = {key: pointer.get(key) for key in PROJECT_FIELDS}
    project.update({key: value for key, value in overrides.items() if value is not None})
    return project, pointer


def init_project_copy(project, pointer, run_id):
    """Write the project's own pointer copy if missing (only from a pointer that is this project's)."""
    path = project_copy_path(project)
    if path is None:
        return "no project_folder: start cannot restore the pointer"
    if path.is_file():
        return None
    if not path.parent.parent.is_dir():
        return f"project folder {path.parent.parent.as_posix()} not found: start cannot restore the pointer"
    if pointer.get("project_number") != project.get("project_number") or not same_folder(
            pointer.get("project_folder"), project.get("project_folder")):
        return "swarm/manifests/project.json belongs to another project: own copy not written"
    copy = dict(pointer, run_id=run_id)
    for key in ("revit_document_id", "acad_document_id"):
        if project.get(key) is not None:
            copy[key] = project[key]
    save_json(path, copy)
    return None


def _own_copy(queue, project):
    copy_path = project_copy_path(project)
    if copy_path is None or not copy_path.is_file():
        where = copy_path.as_posix() if copy_path else "<no project_folder>"
        raise ValueError(f"run {queue['run_id']} has no project copy at {where}: write it (Step 0), then "
                         f"tools/project_pointer.py register <that file>")
    own = load_json(copy_path)
    if own.get("project_number") != project["project_number"]:
        raise ValueError(f"{copy_path.as_posix()} is for project {own.get('project_number')}, not "
                         f"{project['project_number']}; fix the project copy by hand")
    if not own.get("task_prefix"):
        raise ValueError(f"{copy_path.as_posix()} has no task_prefix; the registry is keyed by it")
    return dict(own, run_id=queue["run_id"]), copy_path


def check_pointer(queue):
    """("unchecked"|"ok", None) or ("register", (own entry, source path)); raises when it cannot register.

    2026-12-11: the shared swarm/manifests/project.json is no longer restored (that knocked out other live
    projects). Each run keeps its own registry entry swarm/manifests/active/<task_prefix>.json alive instead."""
    project = queue.get("project")
    if not project or not project.get("project_number"):
        return "unchecked", None
    own, source = _own_copy(queue, project)
    entry = projects.registered().get(own["task_prefix"])
    if entry and entry.get("project_number") not in (None, project["project_number"]):
        raise ValueError(f"task_prefix {own['task_prefix']} is registered to project {entry.get('project_number')} "
                         f"({entry.get('_source')}); pick another prefix")
    if (entry and entry.get("run_id") == queue["run_id"]
            and same_folder(entry.get("project_folder"), project.get("project_folder"))):
        return "ok", None
    return "register", (own, source)


def restore_pointer(own, source):
    """Register (or refresh) this run's registry entry; returns its path. Never writes project.json."""
    return projects.write_entry(own, source=source.as_posix())


# ---- model index work folded into finish
def index_work(queue, stage, outcome, scout=None, scopes=(), invalidate_all=False):
    """Merge/invalidate the scoped model index for a finished stage; returns the record for the attempt or None."""
    app = stage["lane"]
    wanted = bool(scout or scopes or invalidate_all)
    if app not in BRIDGES:
        if wanted:
            raise ValueError("--scout/--invalidate apply only to revit/acad lane stages")
        return None
    if not (wanted or outcome == "uncertain"):
        return None
    document_id = (queue.get("project") or {}).get(f"{app}_document_id")
    if not document_id:
        if wanted:
            raise ValueError(f"queue has no {app}_document_id; set it with `project --{app}-document-id <id>`")
        return {"skipped": f"no {app}_document_id in the queue; nothing cached for it, nothing invalidated"}
    record = {"app": app, "document_id": document_id}
    if scout:
        path = Path(scout)
        merged = model_index.merge_index(app, document_id, queue["run_id"], load_json(path), path.stat().st_mtime_ns)
        record.update(scout=path.as_posix(), merged=sorted(merged["scopes"]))
    if invalidate_all or outcome == "uncertain":
        record.update(invalidate="document", reason="uncertain",
                      invalidated=model_index.invalidate(app, document_id, queue["run_id"], (), "uncertain"))
    elif scopes:
        record.update(invalidate=list(scopes), reason="write",
                      invalidated=model_index.invalidate(app, document_id, queue["run_id"], scopes, "write"))
    return record


def precheck_finish(queue, name, scout, scopes, invalidate_all):
    """Reject bad index arguments before anything is written."""
    stage = queue["stages"][name]
    if (scout or scopes or invalidate_all) and stage["lane"] not in BRIDGES:
        raise ValueError("--scout/--invalidate apply only to revit/acad lane stages")
    if (scout or scopes or invalidate_all) and not (queue.get("project") or {}).get(f"{stage['lane']}_document_id"):
        raise ValueError(f"queue has no {stage['lane']}_document_id; set it with "
                         f"`project --{stage['lane']}-document-id <id>`")
    for value in scopes:
        model_index.scope_key(value)
    if scout:
        data = load_json(scout)
        if data.get("run_id") != queue["run_id"] or data.get("app") != stage["lane"]:
            raise ValueError("scout run_id or app does not match this queue stage")


# ---- debug ladder
def task_ids(queue):
    return list(dict.fromkeys(stage["task"] for stage in queue["stages"].values()))


def fail_cycle(queue, task, cause, landed=None, approved_extra=None, now=0.0):
    """Record one failure of a task and return the next ladder step (DEBUG_LADDER_DOC)."""
    if task not in task_ids(queue):
        raise ValueError(f"task {task} is not in this queue")
    if not cause or not cause.strip():
        raise ValueError("--cause needs one line")
    history = queue.setdefault("debug", {}).setdefault(task, [])
    approved = bool(approved_extra and approved_extra.strip())
    if approved and history and history[-1]["next"] == "stop-ask-jeremy":
        # Jeremy's answer to the stop just recorded: upgrade that failure, do not count a new one.
        entry = history[-1]
        entry.update(next=DEBUG_EXTRA["next"], model=DEBUG_EXTRA["model"], approved_extra=approved_extra.strip(),
                     approved_at=now)
        result = {"task": task, "failures": entry["failure"], "next": entry["next"], "model": entry["model"],
                  "effort": DEBUG_EXTRA["effort"],
                  "note": DEBUG_EXTRA["note"].format(task=task, n=entry["failure"])}
        if (landed or entry.get("landed")) in ("yes", "maybe"):
            result["needs_jeremy_go"] = True
        return result
    failures = len(history) + 1
    step = DEBUG_LADDER[min(failures, len(DEBUG_LADDER)) - 1]
    extra = step["next"] == "stop-ask-jeremy" and approved
    if extra:
        step = DEBUG_EXTRA
    entry = {"failure": failures, "at": now, "cause": cause.strip().splitlines()[0], "landed": landed,
             "next": step["next"], "model": step["model"]}
    if extra:
        entry["approved_extra"] = approved_extra.strip()
    history.append(entry)
    result = {"task": task, "failures": failures, "next": step["next"], "model": step["model"],
              "note": step["note"].format(task=task, n=failures)}
    if step.get("effort"):
        result["effort"] = step["effort"]
    if landed in ("yes", "maybe"):
        result["needs_jeremy_go"] = True
    return result


def cycles(queue):
    debug = queue.get("debug", {})
    rows = {}
    for task in dict.fromkeys([*task_ids(queue), *debug]):
        history = debug.get(task, [])
        rows[task] = {"failures": len(history), "next": history[-1]["next"] if history else None,
                      "last_cause": history[-1]["cause"] if history else None}
    return {"run_id": queue["run_id"], "cycles": rows}


def bridge_calls(run_id):
    if not re.fullmatch(r"[0-9]{8}-[A-Za-z0-9_-]+", run_id):
        return []
    calls = []
    for path in (SWARM / "logs" / f"{run_id}.bridge").glob("*.json"):
        try:
            row = load_json(path)
            calls.append((row["app"], row["finished_at"] - row["duration_ms"] / 1000, row["duration_ms"] / 1000))
        except (OSError, ValueError, KeyError, TypeError):
            pass  # An async hook may still be writing this entry.
    return calls


def report(queue, calls=()):
    by_task = {}
    attempts_by_app = {app: [] for app in BRIDGES}
    for stage in queue["stages"].values():
        totals = by_task.setdefault(stage["task"], Counter())
        lane = stage["lane"]
        for attempt in stage["attempts"]:
            totals["queue_wait_s"] += max(0, attempt["started_at"] - attempt["ready_at"])
            if "finished_at" in attempt:
                duration = max(0, attempt["finished_at"] - attempt["started_at"])
                metric = {"offline": "offline_s", "tracker": "tracker_s", "human": "human_wait_s"}
                totals[metric.get(lane, "bridge_lane_s")] += duration
                if "resolved_at" in attempt:
                    totals["reconciliation_s"] += max(0, attempt["resolved_at"] - attempt["finished_at"])
            if lane in BRIDGES:
                attempts_by_app[lane].append((attempt["started_at"], attempt.get(
                    "resolved_at", attempt.get("finished_at", float("inf"))), stage["task"]))
    unmatched = 0
    for lane, start, seconds in calls:
        matches = [task for first, last, task in attempts_by_app.get(lane, []) if first <= start <= last]
        if len(matches) == 1:
            by_task[matches[0]]["bridge_tool_s"] += seconds
        else:
            unmatched += 1
    return {"run_id": queue["run_id"], "statuses": dict(Counter(s["status"] for s in queue["stages"].values())),
            "bridge_calls": len(calls), "unassigned_bridge_calls": unmatched,
            "seconds_by_task": {task: {key: round(value, 2) for key, value in totals.items()}
                                for task, totals in by_task.items()}}


# ---- next: finish + start every dispatchable stage + task checks + briefs in one call (2026-12-11 speed pass)
WRITERS = {"revit": "revit-writer", "acad": "acad-writer"}
KIND_PREFIXES = (("dw-", "dryrun+write"), ("dryrun-", "dryrun"), ("write-", "write"), ("export-", "export"),
                 ("publish-", "publish"))
NO_CHECK_AGENTS = ("human", "orchestrator")


def manifests_dir(queue):
    """<project_folder>/manifests (project_folder "swarm/<name>" is relative to SWARM's parent), else swarm/manifests."""
    folder = (queue.get("project") or {}).get("project_folder")
    return (SWARM.parent / folder / "manifests") if folder else SWARM / "manifests"


def load_task(queue, task):
    path = manifests_dir(queue) / f"{task}.task.json"
    try:
        data = load_json(path) if path.is_file() else None
    except (OSError, ValueError):
        data = None
    return path, data if isinstance(data, dict) else None


def task_app(queue, stage):
    """revit|acad|None: the bridge lane, else task.json app, else the task's script extension, else the project."""
    if stage["lane"] in BRIDGES:
        return stage["lane"]
    task = load_task(queue, stage["task"])[1]
    if task and task.get("app") in BRIDGES:
        return task["app"]
    scripts = SWARM / "scripts"
    for ext, app in (("cs", "revit"), ("lsp", "acad")):
        if (scripts / f"{stage['task']}.{ext}").is_file() or any(scripts.glob(f"{stage['task']}.*.{ext}")):
            return app
    project = queue.get("project") or {}
    apps = [app for app in ("revit", "acad") if project.get(f"{app}_document_id")]
    return apps[0] if len(apps) == 1 else None


def stage_kind(name, stage):
    """plan "kind", else from the stage id prefix: dw- = dryrun+write (one writer does the dry run and, only if every
    GO condition holds, the real write), dryrun-, write-, export-, publish-; else None."""
    if stage.get("kind"):
        return stage["kind"]
    lowered = name.lower()
    return next((kind for prefix, kind in KIND_PREFIXES if lowered.startswith(prefix)), None)


def stage_agent(queue, name, stage):
    """plan "agent", else inferred from the lane and the stage id prefix (README queue section)."""
    if stage.get("agent"):
        return stage["agent"]
    lane, lowered = stage["lane"], name.lower()
    if lane == "human":
        return "human"
    if lane == "tracker":
        return "orchestrator"
    prefix = lowered.split("-", 1)[0]
    if lowered.startswith(run_stops.SEATS):
        return next(seat for seat in run_stops.SEATS if lowered.startswith(seat))
    if lowered.startswith(("snapshot",)):
        return "snapshot-taker"
    if lowered.startswith("sync"):
        return "orchestrator"
    if prefix in ("verify", "visual", "debug"):
        return {"verify": "verifier", "visual": "visual-verifier", "debug": "script-debugger"}[prefix]
    app = task_app(queue, stage)
    if prefix == "script":
        return f"scripter-{app}" if app else None
    if prefix == "precheck":
        return "orchestrator" if app == "acad" else "script-checker"
    if prefix in ("dryrun", "dw", "write", "export", "publish"):
        return WRITERS.get(app)
    if prefix == "scout":
        return f"{app}-scout" if app else None
    return None


def add_reviews(queue, name, now):
    """A Revit script (or debug fix) was finished: if it is high-risk, add its two review stages and hold the real write.
    A later version reopens finished reviews: carry them (review_gate.py carry) or send the seat again."""
    stages = queue["stages"]
    stage = stages[name]
    task = stage["task"]
    if stage["status"] != "pass" or stage_agent(queue, name, stage) not in ("scripter-revit", "script-debugger"):
        return None
    if task_app(queue, stage) != "revit":
        return None
    import precheck_fast
    script = precheck_fast.discover_scripts(task, "cs", SWARM / "scripts")[0]
    risks = run_stops.high_risk(script.read_text(encoding="utf-8-sig", errors="replace")) if script else []
    if not risks:
        return None
    ids = []
    for seat in run_stops.SEATS:
        rid = f"{seat}-{task}"
        ids.append(rid)
        if rid not in stages:
            stages[rid] = {"task": task, "lane": "offline", "after": [name], "attempts": [], "status": "pending",
                           "ready_at": None, "agent": seat}
        elif stages[rid]["status"] in ("pass", "fail"):
            stages[rid].update(status="pending", ready_at=None, after=list(dict.fromkeys(stages[rid]["after"] + [name])))
    held = []
    for other, row in stages.items():
        if row["task"] == task and row["status"] == "pending" and stage_agent(queue, other, row) == WRITERS["revit"] \
                and stage_kind(other, row) in ("write", "dryrun+write"):
            row["after"] = list(dict.fromkeys(row["after"] + ids))
            row["ready_at"] = None
            held.append(other)
    TopologicalSorter({item: row["after"] for item, row in stages.items()}).prepare()
    mark_ready(queue, now)
    return {"script": script.name, "risks": risks, "stages": ids, "held": held}


def task_check(queue, stage):
    """(verdict, None) = start it ("ok" | "warn:<...>"); (None, reason) = leave it ready (check_task exit 1/2/3)."""
    import check_task
    path, task = load_task(queue, stage["task"])
    if task is None:
        return None, f"no task.json at {path.as_posix()} (writers refuse without it, O26)"
    try:
        errors, warnings, _, needs_scout = check_task.check(path)
    except (OSError, ValueError, TypeError) as error:
        return None, f"check_task exit 2: {error}"
    if errors:
        return None, "check_task exit 1: " + "; ".join(errors[:3])
    if needs_scout:
        return None, "check_task exit 3 (fresh targeted scout): " + "; ".join(needs_scout[:3])
    return ("warn:" + "; ".join(warnings[:3])) if warnings else "ok", None


def _start(queue, name, now):
    stage = queue["stages"][name]
    stage["status"] = "running"
    stage["attempts"].append({"ready_at": stage["ready_at"], "started_at": now})
    mark_ready(queue, now)


def fast_precheck(queue, stage):
    """(True, info) when tools/precheck_fast.py wrote a PASS for the stage's task, else (False, reason)."""
    import precheck_fast
    path, task = load_task(queue, stage["task"])
    if task is None:
        return False, "no task.json"
    code, out = precheck_fast.run(path)
    return code == 0, out.get("written") if code == 0 else out.get("reason")


def next_stages(queue, now, finish=None, scout=None, scopes=(), invalidate_all=False, limit=None, briefs=True,
                fast=False):
    """Apply an optional finish, then start every dispatchable stage (one per revit/acad lane). Returns the result."""
    stages = queue["stages"]
    finished = None
    if finish:
        name, outcome = finish
        if name not in stages:
            raise ValueError(f"unknown stage {name}")
        precheck_finish(queue, name, scout, scopes, invalidate_all)
        transition(queue, "finish", name, outcome, now)
        finished = {"id": name, "status": stages[name]["status"]}
    # Pointer check before anything leaves memory: a refusal (exit 2) changes nothing, like `start`.
    pointer = check_pointer(queue) if next(iter(available(queue)), None) else ("unchecked", None)
    if finish:
        record = index_work(queue, stages[finish[0]], finish[1], scout, scopes, invalidate_all)
        if record is not None:
            stages[finish[0]]["attempts"][-1]["index"] = record
            finished["index"] = record
        reviews = add_reviews(queue, finish[0], now)
        if reviews:
            finished["reviews"] = reviews
    result = {"run_id": queue["run_id"], "finished": finished, "started": [], "blocked": [], "waiting_on": [],
              "human": []}
    if pointer[0] == "register":
        result["pointer_registered"] = restore_pointer(*pointer[1]).as_posix()
    before = {name for name, stage in stages.items() if stage["status"] in ("running", "uncertain")}
    skip, auto = set(), []
    while limit is None or len(result["started"]) + len(result["human"]) < limit:
        name = next((n for n, _ in available(queue, skip)), None)
        if name is None:
            break
        stage = stages[name]
        agent = stage_agent(queue, name, stage)
        row = {"stage": name, "task": stage["task"], "lane": stage["lane"], "agent": agent or "orchestrator"}
        kind = stage_kind(name, stage)
        if kind:
            row["kind"] = kind
        if agent in WRITERS.values():
            verdict, reason = task_check(queue, stage)
            if reason:
                result["blocked"].append(dict(row, reason=reason))
                skip.add(name)
                continue
            row["check"] = verdict
        else:
            row["check"] = "n/a"
        if fast and agent == "script-checker":
            passed, info = fast_precheck(queue, stage)
            if passed:  # deterministic PASS written: the stage is done, its dependents may now be ready
                _start(queue, name, now)
                transition(queue, "finish", name, "pass", now)
                stage["attempts"][-1]["auto"] = "precheck_fast"
                auto.append({"stage": name, "task": stage["task"], "precheck": info})
                continue
            row["fast_precheck"] = info
        _start(queue, name, now)
        if stage["lane"] == "human":
            result["human"].append({"stage": name, "task": stage["task"]})
            continue
        if briefs and agent not in NO_CHECK_AGENTS and agent:
            import brief
            try:
                path = brief.write_brief(queue, name)
                row["brief"] = path.as_posix() if path else None
            except (OSError, ValueError, KeyError, TypeError) as error:
                row["brief"], row["brief_error"] = None, str(error)
        else:
            row["brief"] = None
        result["started"].append(row)
    if auto:
        result["auto_passed"] = auto
    result["waiting_on"] = [{"stage": name, "task": stages[name]["task"], "lane": stages[name]["lane"],
                             "status": stages[name]["status"]} for name in stages if name in before]
    result["pending"] = sum(stage["status"] == "pending" for stage in stages.values())
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("queue", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("init", "project"):
        sub = commands.add_parser(command)
        if command == "init":
            sub.add_argument("plan", type=Path, nargs="?")
            sub.add_argument("--from-table", type=Path, metavar="REVISION_PLAN.md",
                             help="build the plan from the plan's task table (tools/plan_table.py)")
            sub.add_argument("--dw", action="store_true", help="--from-table: one dw- stage per writer task")
            sub.add_argument("--tasks", help="--from-table: comma list of task ids to queue")
            sub.add_argument("--run-id", help="--from-table: run id when the plan's header has none")
            sub.add_argument("--prefix", help="--from-table: prefix for short task ids (T1 -> <prefix>T1)")
            sub.add_argument("--app", choices=sorted(BRIDGES), help="--from-table: app for rows naming no writer")
        for field in PROJECT_FIELDS:
            sub.add_argument("--" + field.replace("_", "-"), dest=field)
    commands.add_parser("add").add_argument("plan", type=Path)
    commands.add_parser("ready")
    sub = commands.add_parser("next", help="finish (optional) + start every dispatchable stage + checks + briefs")
    sub.add_argument("--finish", nargs=2, metavar=("STAGE", "OUTCOME"))
    sub.add_argument("--scout", type=Path)
    sub.add_argument("--invalidate", nargs="+", action="extend", default=[], metavar="SCOPE")
    sub.add_argument("--invalidate-all", action="store_true")
    sub.add_argument("--max", type=int, dest="limit", help="start at most N stages in this call")
    sub.add_argument("--no-briefs", action="store_true")
    sub.add_argument("--fast-precheck", action="store_true",
                     help="precheck-* stages: try tools/precheck_fast.py first; a PASS finishes the stage at once")
    commands.add_parser("report")
    commands.add_parser("cycles")
    sub = commands.add_parser("fail-cycle", description=DEBUG_LADDER_DOC,
                              formatter_class=argparse.RawDescriptionHelpFormatter)
    sub.add_argument("task")
    sub.add_argument("--cause", required=True)
    sub.add_argument("--landed", choices=("yes", "no", "maybe"))
    sub.add_argument("--approved-extra")
    for command in ("start", "finish", "resolve", "retry"):
        sub = commands.add_parser(command)
        sub.add_argument("stage")
        if command in ("finish", "resolve"):
            outcomes = ("pass", "fail", "uncertain") if command == "finish" else ("pass", "fail")
            sub.add_argument("outcome", choices=outcomes)
        if command == "finish":
            sub.add_argument("--scout", type=Path)
            sub.add_argument("--invalidate", nargs="+", action="extend", default=[], metavar="SCOPE")
            sub.add_argument("--invalidate-all", action="store_true")
        if command == "retry":
            sub.add_argument("--after", action="append", default=[])
    args = parser.parse_args(argv)

    code = 0
    try:
        now = time.time()
        if args.command == "init":
            if args.queue.exists():
                raise ValueError("queue already exists; use the existing state to resume")
            if (args.plan is None) == (args.from_table is None):
                raise ValueError("init needs exactly one of <plan.json> or --from-table <REVISION_PLAN.md>")
            table = None
            if args.from_table:
                import plan_table
                plan, table = plan_table.convert(args.from_table, args.dw,
                                                 args.tasks.split(",") if args.tasks else None, args.run_id,
                                                 args.prefix, args.app)
                plan_path = args.queue.with_name(args.queue.name.removesuffix(".json") + ".from-table.plan.json")
                save_json(plan_path, plan)
                table["plan"] = plan_path.as_posix()
            else:
                plan = load_json(args.plan)
            queue = new_queue(plan, now)
            project, pointer = project_from_pointer({field: getattr(args, field) for field in PROJECT_FIELDS})
            queue["project"] = project
            warnings = []
            warning = init_project_copy(project, pointer, queue["run_id"])
            if warning:
                warnings.append(warning)
            try:
                state = check_pointer(queue)
                if state[0] == "register":
                    queue["registered"] = restore_pointer(*state[1]).as_posix()
            except ValueError as error:
                warnings.append(f"not registered: {error}")
            save_json(args.queue, queue)
            result = {"run_id": queue["run_id"], "stages": len(queue["stages"]), "project": project}
            if warnings:
                result["warnings"] = warnings
            if table is not None:
                result["table"] = table
        else:
            queue = load_json(args.queue)
            if args.command == "ready":
                result = {"run_id": queue["run_id"],
                          "ready": [{"id": name, "task": stage["task"], "lane": stage["lane"]}
                                    for name, stage in available(queue)]}
            elif args.command == "next":
                if args.finish and args.finish[1] not in ("pass", "fail", "uncertain"):
                    raise ValueError("--finish outcome must be pass, fail or uncertain")
                if (args.scout or args.invalidate or args.invalidate_all) and not args.finish:
                    raise ValueError("--scout/--invalidate need --finish")
                if args.limit is not None and args.limit < 0:
                    raise ValueError("--max must be >= 0")
                result = next_stages(queue, now, tuple(args.finish) if args.finish else None, args.scout,
                                     args.invalidate, args.invalidate_all, args.limit, not args.no_briefs,
                                     args.fast_precheck)
                save_json(args.queue, queue)
            elif args.command == "report":
                result = report(queue, bridge_calls(queue["run_id"]))
            elif args.command == "cycles":
                result = cycles(queue)
            elif args.command == "project":
                changes = {field: getattr(args, field) for field in PROJECT_FIELDS
                           if getattr(args, field) is not None}
                if changes:
                    queue.setdefault("project", dict.fromkeys(PROJECT_FIELDS)).update(changes)
                    save_json(args.queue, queue)
                result = {"run_id": queue["run_id"], "project": queue.get("project")}
            elif args.command == "fail-cycle":
                result = fail_cycle(queue, args.task, args.cause, args.landed, args.approved_extra, now)
                if result["next"] == DEBUG_EXTRA["next"]:
                    result["live_version_limit"] = run_stops.approve_version(args.task, args.approved_extra, now)
                save_json(args.queue, queue)
                code = 4 if result["next"] == "stop-ask-jeremy" else 0
            elif args.command == "add":
                plan = load_json(args.plan)
                if plan["run_id"] != queue["run_id"]:
                    raise ValueError("new stages belong to a different run")
                current = queue["stages"]
                specs = [{"id": name, "task": stage["task"], "lane": stage["lane"], "after": stage["after"]}
                         | {key: stage[key] for key in ("agent", "kind") if key in stage}
                         for name, stage in current.items()]
                expanded = new_queue({"run_id": plan["run_id"], "stages": specs + plan["stages"]}, now)
                for name in current:
                    expanded["stages"][name] = current[name]
                for key, value in queue.items():  # keep project and debug history
                    expanded.setdefault(key, value)
                mark_ready(expanded, now)
                save_json(args.queue, expanded)
                result = {"run_id": queue["run_id"], "added": len(plan["stages"])}
            else:
                pointer = check_pointer(queue) if args.command == "start" else ("unchecked", None)
                if args.command == "finish" and args.stage in queue["stages"]:
                    precheck_finish(queue, args.stage, args.scout, args.invalidate, args.invalidate_all)
                transition(queue, args.command, args.stage, getattr(args, "outcome", None), now,
                           getattr(args, "after", ()))
                stage = queue["stages"][args.stage]
                result = {"id": args.stage, "status": stage["status"]}
                if args.command == "finish":
                    record = index_work(queue, stage, args.outcome, args.scout, args.invalidate, args.invalidate_all)
                    if record is not None:
                        stage["attempts"][-1]["index"] = record
                        result["index"] = record
                    reviews = add_reviews(queue, args.stage, now)
                    if reviews:
                        result["reviews"] = reviews
                elif args.command == "start":
                    if pointer[0] == "register":
                        result.update(pointer_registered=restore_pointer(*pointer[1]).as_posix())
                    else:
                        result["pointer"] = pointer[0]
                save_json(args.queue, queue)
        print(json.dumps(result))
    except (OSError, KeyError, ValueError, TypeError) as error:
        parser.exit(2, f"{error}\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
