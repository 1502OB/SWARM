"""Turn the task table of a revision-planner REVISION_PLAN.md into a run_queue plan.json (O94, 2026-12-14).

    python tools/plan_table.py <REVISION_PLAN.md> [--out <plan.json>] [--dw] [--tasks <id,...> [--keep-deps]]
                               [--run-id ID] [--prefix P] [--app revit|acad] [--dry-run] [--force]
    python tools/run_queue.py <queue.json> init --from-table <REVISION_PLAN.md> [--dw] [...same options]

Task tables = markdown tables whose header has an agent column (agent / agent chain / writer / app / lane) plus a
depends/gate/order column. Columns recognised (header text, case-insensitive): task|id|task id, req|requirement,
exact change|change|description|operation, item, anything with "sheet", agent|agent chain|writer|app|lane,
depends on|depends|after|gate|gates|approval, order|batch|seq|sequence, weight|effort. Task ids come from the task
column, else the agent cell, else the change cell (full ids like MVL-WA17R3-T1, C22-R2-T1, ATZ-R9-T1, T2; short
ids T1, T4/T5/T6, T13a/b/c, S1 from a task column; --prefix turns short ids into full ones).

Per task the standard chain (every stage carries an explicit "agent" and "kind"):
  [scout-T (chain names a scout)] -> script-T -> precheck-T (revit only) ->
  dw-T (--dw, kind dryrun+write) | dryrun-T [-> approve-T (human)] -> write-T ->
  verify-T, and export-T (revit) / publish-T (acad) -> visual-T when the sheet column names P-sheets.
  Calc tasks (id ...-C<n>, or "calc" chain without a writer) = one offline calc-T stage. Scout-only tasks = scout-T.
  Chain precursors like "C3 -> scripter" become one shared offline calc-<C3> stage before the script.
Separate dryrun/approve/write (even with --dw) when Jeremy must see the dry run: delete in the change or agent cell,
model-wide / shared-type / all-instances / family or type swap, "dialog", or "dry run" next to Jeremy/review/look.
Dependencies (depends/gate column, plus "after ..." / "blocked" / "last" in the order column):
  task ids or their suffix (R3-T1), order labels (Rv2, Ac3), requirement ids (R4 = that req's tasks), precursors
  (C1) -> after that task's done stages (verify + visual), attached to the first write stage (script-ahead), except
  calc/precursor deps, which the script waits for. "Ac3 saved" adds save-T (acad-ops / revit-ops) after Ac3.
  Q<n> (also "Q3 not vetoed", "**Q1**") -> one shared human stage gate-Q<n>.
  "Jeremy OK", "Jeremy's look", "pilot look", "R3-T2 OK", chain "... -> Jeremy look" -> human look-<pilot> after the
  pilot's done stages; the pilot is the ref in that cell, else the nearest earlier row marked pilot.
  "all ...", order "last" -> after every other task. Rows of one cell (T4/T5/T6) run in the listed order.
  Anything else (human decision, Jeremy, unknown words or ids, "blocked") -> human hold-T, listed under "unresolved".
Rows without a task id or with no writer (manual, hand, response-only, question only, held, design) are listed under
"skipped" with the line number; nothing is guessed silently. Output: one JSON summary line; plan.json is written
to --out (default <REVISION_PLAN>.plan.json next to the .md; never overwritten without --force).
Exit 0 = written, nothing skipped or unresolved; 1 = written, review "skipped"/"unresolved"; 2 = input error.
"""
import argparse
from graphlib import CycleError, TopologicalSorter
import json
import re
import sys
from pathlib import Path

APPS = ("revit", "acad")
COLUMN_NAMES = (
    ("task", ("task", "tasks", "id", "task id", "task ids")),
    ("req", ("req", "requirement", "req.", "reqs")),
    ("change", ("exact change", "change", "description", "operation", "change / operation")),
    ("item", ("item",)),
    ("agent", ("agent", "agent chain", "agents", "writer", "app", "lane", "agent / app")),
    ("depends", ("depends on", "depends", "after", "dependencies", "gate", "gates", "approval", "depends / gate")),
    ("order", ("order", "batch", "seq", "sequence")),
    ("weight", ("weight", "effort")),
)
FULL_ID = r"(?:[A-Z][A-Za-z0-9]*-)+[TCS]\d+[a-z]?"
SHORT_ID = r"[TS]\d+[a-z]?"
CONTINUE = r"(?:\s*/\s*(?:T\d+[a-z]?|[a-z]\b)|\s*(?:,|\band\b)\s*T\d+[a-z]?\b)*"
SHEET = re.compile(r"\b[A-Z]{0,2}P[A-Z]?\d+(?:\.\d+)*[A-Z]?(?:\.[A-Z])?(?:-[A-Z])?\b")
REF = re.compile(r"\b[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*\b")
SKIP_AGENT = re.compile(r"\b(manual|hand|response|question|held|design|none|open|main session|not requested)\b", re.I)
SPLIT_REASONS = (
    (re.compile(r"\bdelet(e|es|ed|ion|ing)\b", re.I), "delete"),
    (re.compile(r"model[- ]wide|shared[- ]type|\ball instances\b|family swap|type swap", re.I),
     "model-wide or shared-type change"),
    (re.compile(r"\bdialog", re.I), "dialog likely"),
    (re.compile(r"dry[- ]?run[^|]*\b(jeremy|review|look|approv|see)|\b(jeremy|review|look|approv|see)[^|]*dry[- ]?run",
                re.I), "Jeremy sees the dry run"),
)
STOP = {"after", "before", "right", "and", "on", "the", "a", "an", "pass", "passed", "ok", "saved", "same", "dwg",
        "not", "vetoed", "veto", "jeremy", "jeremy's", "look", "looks", "pilot", "approved", "approval", "go", "needs",
        "need", "final", "verified", "done", "first", "then", "by", "of", "all", "others", "other", "tasks", "model",
        "his", "answer", "answered", "decision", "human", "only", "run", "written", "write", "pdf", "export", "s",
        "is", "in", "to", "with", "each", "every", "batch", "it", "this", "that"}
HUMAN_WORDS = {"jeremy", "jeremy's", "decision", "approval", "approved", "answer", "answered", "go"}


def norm(text):
    return re.sub(r"\s+", " ", re.sub(r"\*+|`", "", text)).strip()


def strip_parens(text):
    return re.sub(r"\([^()]*\)", " ", text)


# ---- markdown tables
def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip())
    if cells and cells[0].strip() == "":
        cells = cells[1:]
    if cells and cells[-1].strip() == "":
        cells = cells[:-1]
    return [cell.strip() for cell in cells]


def tables(text):
    """[(header cells, [(line number, cells)])] for every markdown table."""
    lines = text.splitlines()
    found, i = [], 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            header, rows, j = split_row(lines[i]), [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                rows.append((j + 1, split_row(lines[j])))
                j += 1
            found.append((header, rows))
            i = j
        else:
            i += 1
    return found


def column_map(header):
    columns = {}
    for index, name in enumerate(header):
        key = norm(name).lower().rstrip(":")
        for role, names in COLUMN_NAMES:
            if key in names or (role == "change" and key.startswith("exact change")):
                if role == "depends" or role == "order":
                    columns.setdefault(role, []).append(index)
                else:
                    columns.setdefault(role, index)
                break
        else:
            if "sheet" in key:
                columns.setdefault("sheet", index)
            elif "agent" in key:
                columns.setdefault("agent", index)
            elif "depend" in key:
                columns.setdefault("depends", []).append(index)
    return columns


def is_task_table(columns):
    return "agent" in columns and ("depends" in columns or "order" in columns) and (
        "task" in columns or "change" in columns)


# ---- ids
def expand_ids(text, short=False):
    """Task ids in order, with T1/T2/T3, T13a/b/c and 'T1, T2' continuations expanded."""
    pattern = rf"\b({FULL_ID}|{SHORT_ID})({CONTINUE})" if short else rf"\b({FULL_ID})({CONTINUE})"
    ids = []
    for match in re.finditer(pattern, text):
        first, rest = match.group(1), match.group(2)
        ids.append(first)
        base = re.match(r"^(.*?)(T\d+)([a-z]?)$", first)
        for part in re.findall(r"T\d+[a-z]?|\b[a-z]\b", rest):
            if base is None:
                continue
            if re.fullmatch(r"[a-z]", part):
                ids.append(f"{base.group(1)}{base.group(2)}{part}")
            else:
                ids.append(f"{base.group(1)}{part}")
    return list(dict.fromkeys(ids))


def cell(row, columns, role):
    index = columns.get(role)
    if isinstance(index, list):
        return " ; ".join(row[i] for i in index if i < len(row) and row[i].strip())
    return row[index] if index is not None and index < len(row) else ""


def order_label(text):
    match = re.match(r"\s*(?:after\s+)?\**([A-Za-z]+\d+(?:-\d+)?)\b", norm(text))
    if match and not norm(text).lower().startswith("after"):
        return match.group(1)
    return None


def chain_steps(text):
    return [step.strip() for step in re.split(r"->|→|>", strip_parens(norm(text))) if step.strip()]


def writer_of(text):
    match = re.search(r"\b(revit|acad|excel)-writer\b", text, re.I)
    return match.group(1).lower() if match else None


# ---- parse
class Plan:
    def __init__(self, text, source, prefix=None, app=None):
        self.text, self.source, self.prefix, self.default_app = text, source, prefix or "", app
        self.rows, self.tasks, self.skipped, self.unresolved, self.notes = [], {}, [], [], []
        self.precursors, self.orders, self.pilots = {}, {}, []

    def full(self, task_id):
        return task_id if "-" in task_id or not self.prefix else f"{self.prefix}{task_id}"

    def parse(self):
        found = [(header, rows, column_map(header)) for header, rows in tables(self.text)]
        task_tables = [entry for entry in found if is_task_table(entry[2])]
        if not task_tables:
            raise ValueError("no task table (needs an agent column and a depends/gate or order column)")
        previous_agent = ""
        for header, rows, columns in task_tables:
            for line, row in rows:
                if not any(norm(c) for c in row):
                    continue
                agent = cell(row, columns, "agent")
                if norm(agent).lower() in ("same", "same as above", "ditto"):
                    agent = previous_agent
                else:
                    previous_agent = agent
                self.rows.append(self.read_row(line, row, columns, agent))
        apps = {task["app"] for task in self.tasks.values() if task.get("writer")}
        if self.default_app is None and len(apps) == 1:
            self.default_app = apps.pop()
        for task in self.tasks.values():
            if task["app"] is None:
                task["app"] = self.default_app
        for task_id, task in list(self.tasks.items()):
            if task["app"] is None and task["kind"] != "calc":
                self.skip(task["line"], task_id, "app unknown (no revit/acad writer in the table): pass --app")
                del self.tasks[task_id]
                for row in self.rows:
                    if task_id in row["tasks"]:
                        row["tasks"].remove(task_id)

    def skip(self, line, what, reason):
        self.skipped.append({"line": line, "row": what, "reason": reason})

    def read_row(self, line, row, columns, agent):
        task_text, change = cell(row, columns, "task"), cell(row, columns, "change")
        req = norm(cell(row, columns, "req"))
        order = norm(cell(row, columns, "order"))
        sheet_text = cell(row, columns, "sheet")
        extra = " ".join([cell(row, columns, "weight"), cell(row, columns, "item")])
        ids = []
        if task_text:
            ids = expand_ids(norm(task_text), short=True)
        if not ids:
            lead = re.match(rf"^\s*(?:\([^)]*\)\s*)?(?={FULL_ID})", norm(change))  # "S45-R5-T1: ..." only
            ids = expand_ids(norm(agent)) or (expand_ids(norm(change)[:lead.end() + 40])[:1] if lead else [])
        ids = [self.full(i) for i in ids]
        summary = norm(task_text or change)[:80]
        record = {"line": line, "tasks": [], "req": req, "order": order, "depends": cell(row, columns, "depends"),
                  "agent": agent, "pilot": bool(re.search(r"\bpilot\b", " ".join([agent, order, extra, change,
                                                                                    cell(row, columns, "depends")]),
                                                        re.I))}
        label = order_label(order)
        if not ids:
            self.skip(line, summary, f"no task id ({norm(agent)[:40] or 'no agent'})")
            return record
        whole = norm(agent)
        parts = [p for p in re.split(r"[,;]", whole) if p.strip()]
        for task_id in ids:
            if task_id in self.tasks:
                self.skip(line, task_id, "duplicate task id (first row kept)")
                continue
            short = task_id[len(self.prefix):] if self.prefix and task_id.startswith(self.prefix) else task_id
            own = next((p for p in parts if short in p
                        or re.search(rf"\b{re.escape(short.rsplit('-', 1)[-1])}\b", p)), "")
            chain = own if (writer_of(own) or "scout" in own.lower() or "calc" in own.lower()) else whole
            writer = writer_of(chain) or writer_of(whole)
            lowered = chain.lower()
            if re.search(r"-C\d+$", task_id) or (not writer and re.search(r"\bcalc\b", lowered)):
                kind = "calc"
            elif writer:
                kind = "writer"
            elif "scout" in lowered:
                kind = "scout"
            else:
                reason = "no writer" + (f" ({SKIP_AGENT.search(whole).group(1)})" if SKIP_AGENT.search(whole) else "")
                self.skip(line, task_id, f"{reason}: {whole[:60] or 'empty agent cell'}")
                continue
            app = {"excel": "acad"}.get(writer, writer)
            if app is None and kind == "scout":
                app = next((a for a in APPS if a in lowered), None)
            sheets = list(dict.fromkeys(SHEET.findall(norm(sheet_text))))
            steps = chain_steps(chain)
            precursors = [m.group(1) for s in steps for m in [re.match(r"^([A-Z]\d+)\b", s)] if m]
            for p in precursors:
                self.precursors.setdefault(p, line)
            splits = [reason for pattern, reason in SPLIT_REASONS
                      if pattern.search(" ".join([change, agent, extra]))]
            self.tasks[task_id] = {
                "line": line, "req": req, "kind": kind, "app": app, "writer": writer, "sheets": sheets,
                "scout": kind == "writer" and bool(re.search(r"\bscout\b", lowered)),
                "script": writer in ("revit", "acad") or "scripter" in lowered,
                "visual": bool(sheets) or "visual" in lowered, "look": "jeremy look" in lowered,
                "precursors": precursors, "split": splits, "pilot": record["pilot"],
                "change": norm(change)[:160], "deps": [], "gates": [], "holds": [], "row_tasks": ids}
            record["tasks"].append(task_id)
            if record["pilot"] or self.tasks[task_id]["look"]:
                self.pilots.append(task_id)
        if label and record["tasks"]:
            if label in self.orders:
                self.notes.append(f"line {line}: order label {label} repeats; first row kept")
            else:
                self.orders[label] = record["tasks"][-1]
        return record

    # ---- dependency resolution
    def resolve(self, ref, row_tasks=(), req=None):
        """('task'|'precursor'|'gate', value) or None."""
        if re.fullmatch(r"Q\d+", ref):
            return "gate", ref
        if ref in self.tasks:
            return "task", ref
        full = self.full(ref) if re.fullmatch(SHORT_ID, ref) else ref
        if full in self.tasks:
            return "task", full
        matches = [t for t in self.tasks if t.endswith("-" + ref) or ("-" in ref and t.endswith(ref)
                                                                       and not t[:-len(ref)][-1:].isalpha())]
        for pool in (row_tasks, [t for t in matches if req and self.tasks[t]["req"] == req], matches):
            hits = [t for t in matches if t in pool]
            if len(hits) == 1:
                return "task", hits[0]
        if ref in self.precursors:
            if ref in self.orders:
                self.notes.append(f"{ref} is both a chain precursor and an order label: read as precursor (calc)")
            return "precursor", ref
        if ref in self.orders:
            return "task", self.orders[ref]
        if re.fullmatch(r"R\d+", ref):
            by_req = [t for t, task in self.tasks.items() if task["req"].split()[0:1] == [ref]
                      or re.search(rf"(?<![A-Za-z]){ref}-[TCS]\d", t)]
            if by_req:
                return "tasks", by_req
        return None

    def nearest_pilot(self, line):
        earlier = [t for t in self.pilots if self.tasks[t]["line"] < line]
        return earlier[-1] if earlier else None

    def add_dep(self, subjects, kind, value, text):
        for subject in subjects:
            task = self.tasks[subject]
            if kind == "task" and value == subject:
                continue
            entry = (kind, value)
            if entry not in task["deps"]:
                task["deps"].append(entry)

    def hold(self, subjects, text, line):
        for subject in subjects:
            self.tasks[subject]["holds"].append(text)
            self.unresolved.append({"line": line, "task": subject, "text": text})

    def read_piece(self, piece, subjects, row, cell_refs):
        raw = norm(strip_parens(piece)).strip(" .")
        if raw.lower() in ("", "-", "none", "n/a", "nothing", "—", "no"):
            return
        words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9'.-]*", raw)]
        refs = [r for r in REF.findall(raw) if re.search(r"\d", r)]
        resolved, leftovers = [], []
        for ref in refs:
            span = re.fullmatch(r"T(\d+)-T(\d+)", ref)
            items = [f"T{n}" for n in range(int(span.group(1)), int(span.group(2)) + 1)] if span else [ref]
            for item in items:
                hit = self.resolve(item, row["tasks"], row["req"])
                if hit is None:
                    leftovers.append(item)
                else:
                    resolved.append(hit)
        ref_words = {r.lower() for r in refs}
        chain_words = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9'.-]*", row["agent"])}  # "trace" = a chain step
        leftovers += [w for w in words if w not in STOP and w not in ref_words and w not in chain_words
                      and not re.search(r"\d", w)]
        saved = "saved" in words
        for kind, value in resolved:
            for target in (value if kind == "tasks" else [value]):
                kind1 = "task" if kind == "tasks" else kind
                if kind1 == "task" and saved:
                    self.add_dep(subjects, "save", target, raw)
                else:
                    self.add_dep(subjects, kind1, target, raw)
        if "all" in words or "last" in words:
            self.add_dep(subjects, "all", None, raw)
            return
        if {"look", "ok", "looks"} & set(words) or ("pilot" in words and not refs):
            tasks_here = [v for k, v in resolved if k == "task"]
            pilots = tasks_here or [t for t in cell_refs if t in self.pilots and t not in subjects]
            target = pilots[0] if len(pilots) == 1 else (None if pilots else self.nearest_pilot(row["line"]))
            if target is None:
                self.hold(subjects, raw, row["line"])
            else:
                self.add_dep([s for s in subjects if s != target], "look", target, raw)
                self.tasks[target]["look"] = True
            return
        if leftovers:
            self.hold(subjects, raw + f"  [unknown: {', '.join(leftovers)}]", row["line"])
        elif HUMAN_WORDS & set(words) and not any(k == "gate" for k, _ in resolved):
            self.hold(subjects, raw, row["line"])

    def read_deps(self):
        for row in self.rows:
            if not row["tasks"]:
                continue
            ids = row["tasks"]
            for prev, task_id in zip(ids, ids[1:]):  # one cell, several tasks: listed order
                self.add_dep([task_id], "task", prev, "row order")
            text = norm(strip_parens(row["depends"]))
            cell_refs = [hit[1] for r in REF.findall(strip_parens(text)) if re.search(r"\d", r)
                         for hit in [self.resolve(r, ids, row["req"])] if hit and hit[0] == "task"]
            for segment in re.split(r";", text):
                subjects = ids
                rule = re.match(r"^\s*(.+?)\s+(?:right\s+)?(after|before)\s+(.+)$", strip_parens(segment))
                if rule:
                    left = [self.resolve(r, ids, row["req"]) for r in REF.findall(rule.group(1))]
                    left = [h[1] for h in left if h and h[0] == "task" and h[1] in ids]
                    if left and rule.group(2) == "after":
                        subjects, segment = left, rule.group(3)
                    elif rule.group(2) == "before":
                        right = [h[1] for h in (self.resolve(r, ids, row["req"]) for r in REF.findall(rule.group(3)))
                                 if h and h[0] == "task" and h[1] in ids]
                        if right:
                            subjects, segment = right, rule.group(1)
                else:  # "T1 needs ..." / "T4 Q2, Q3": a segment scoped to one task of this row
                    scoped = re.match(r"^\s*(T\d+[a-z]?)\s+(?:needs?\s+)?(.+)$", segment)
                    if scoped:
                        hit = self.resolve(scoped.group(1), ids, row["req"])
                        if hit and hit[0] == "task" and hit[1] in ids:
                            subjects, segment = [hit[1]], scoped.group(2)
                        elif len(ids) > 1 or hit is None:
                            self.notes.append(f"line {row['line']}: '{segment.strip()}' is for {scoped.group(1)}, "
                                              f"which is not a queued task of this row: ignored")
                            continue
                for piece in re.split(r",|\+|\band\b", segment):
                    self.read_piece(piece, subjects, row, cell_refs)
            order = row["order"]
            if re.match(r"(?i)\s*after\b", order):
                self.read_piece(re.sub(r"(?i)^\s*after\s+", "", order), ids, row, [])
            if re.search(r"(?i)\blast\b", order):
                self.add_dep(ids, "all", None, order)
            for task_id in ids:
                task = self.tasks[task_id]
                own = task_id.rsplit("-", 1)[-1]
                blocked = next((m for m in re.finditer(r"(?i)(?:\b(T\d+[a-z]?)\s+)?\b(blocked|held)\b",
                                                       " ".join([order, row["agent"]]))
                                if m.group(1) in (None, own)), None)  # "T4 blocked" is about T4 only
                if blocked and not any(k == "gate" for k, _ in task["deps"]) and not task["holds"]:
                    self.hold([task_id], f"{blocked.group(2)} in the plan", row["line"])


# ---- stages
def build(plan, dw=False, only=None, keep=False):
    tasks, stages, meta = plan.tasks, {}, {}
    selected = list(tasks) if only is None else only

    def add(stage_id, task, lane, after, agent, kind=None):
        if stage_id in stages:
            for dep in after:
                if dep not in stages[stage_id]["after"]:
                    stages[stage_id]["after"].append(dep)
            return stage_id
        entry = {"id": stage_id, "task": task, "lane": lane, "after": list(dict.fromkeys(after)), "agent": agent}
        if kind:
            entry["kind"] = kind
        stages[stage_id] = entry
        return stage_id

    layout = {}
    for task_id in selected:
        task = tasks[task_id]
        app, writer = task["app"], task["writer"]
        first = []
        if task["kind"] == "calc":
            calc = add(f"calc-{task_id}", task_id, "offline", [], "orchestrator", "calc")
            layout[task_id] = {"script_in": calc, "gate_in": calc, "done": [calc]}
            continue
        if task["kind"] == "scout":
            scout = add(f"scout-{task_id}", task_id, app, [], f"{app}-scout", "scout")
            layout[task_id] = {"script_in": scout, "gate_in": scout, "done": [scout]}
            continue
        for p in task["precursors"]:
            first.append(add(f"calc-{p}", plan.full(p) if plan.prefix else p, "offline", [], "orchestrator", "calc"))
        chain_head = None
        if task["scout"]:
            chain_head = add(f"scout-{task_id}", task_id, app, first, f"{app}-scout", "scout")
            first = [chain_head]
        script = None
        if task["script"]:
            script = add(f"script-{task_id}", task_id, "offline", first, f"scripter-{app}", "script")
            chain_head = chain_head or script
            first = [script]
        if task["script"] and app == "revit":
            first = [add(f"precheck-{task_id}", task_id, "offline", first, "script-checker", "precheck")]
        agent = "excel-writer" if writer == "excel" else f"{app}-writer"
        split = task["split"]
        if writer == "excel":
            gate_in = write = add(f"write-{task_id}", task_id, app, first, agent, "write")
        elif dw and not split:
            gate_in = write = add(f"dw-{task_id}", task_id, app, first, agent, "dryrun+write")
        else:
            gate_in = add(f"dryrun-{task_id}", task_id, app, first, agent, "dryrun")
            before = [gate_in]
            if split:
                before = [add(f"approve-{task_id}", task_id, "human", before, "human", "approve-dryrun")]
            write = add(f"write-{task_id}", task_id, app, before, agent, "write")
        done = [add(f"verify-{task_id}", task_id, app, [write], "verifier", "verify")]
        if task["visual"]:
            kind = "export" if app == "revit" else "publish"
            export = add(f"{kind}-{task_id}", task_id, app, [write], agent if writer != "excel" else "acad-writer",
                         kind)
            done.append(add(f"visual-{task_id}", task_id, "offline", [export], "visual-verifier", "visual"))
        layout[task_id] = {"script_in": chain_head or gate_in, "gate_in": gate_in, "done": done}

    dropped = []

    def external(target, stage=None):
        """Outside --tasks: dropped (reported), or with keep the stage ids it has in the queue it is added to."""
        if not keep:
            dropped.append(target)
            return []
        if stage:
            return [f"{stage}-{target}"]
        task = tasks[target]
        if task["kind"] in ("calc", "scout"):
            return [f"{task['kind']}-{target}"]
        return [f"verify-{target}"] + ([f"visual-{target}"] if task["visual"] else [])

    def done_of(target):
        return layout[target]["done"] if target in layout else external(target)

    for task_id in selected:
        task, where = tasks[task_id], layout[task_id]
        for kind, value in task["deps"]:
            if kind == "task":
                into = "script_in" if tasks.get(value, {}).get("kind") == "calc" else "gate_in"
                add(where[into], task_id, None, done_of(value), None)
            elif kind == "precursor":
                stage = add(f"calc-{value}", plan.full(value) if plan.prefix else value, "offline", [],
                            "orchestrator", "calc")
                add(where["script_in"], task_id, None, [stage], None)
            elif kind == "gate":
                stage = add(f"gate-{value}", value, "human", [], "human", "gate")
                add(where["gate_in"], task_id, None, [stage], None)
            elif kind == "look":
                if value in layout:
                    look = add(f"look-{value}", value, "human", layout[value]["done"], "human", "look")
                    add(where["gate_in"], task_id, None, [look], None)
                else:
                    add(where["gate_in"], task_id, None, external(value, "look"), None)
            elif kind == "save":
                if value in layout:
                    app = tasks[value]["app"]
                    save = add(f"save-{value}", value, app, layout[value]["done"], f"{app}-ops", "save")
                    add(where["gate_in"], task_id, None, [save], None)
                else:
                    add(where["gate_in"], task_id, None, external(value, "save"), None)
            elif kind == "all":
                others = [t for t in selected if t != task_id and ("all", None) not in tasks[t]["deps"]]
                add(where["gate_in"], task_id, None, [s for t in others for s in layout[t]["done"]], None)
        if task["holds"]:
            hold = add(f"hold-{task_id}", task_id, "human", [], "human", "hold")
            add(where["gate_in"], task_id, None, [hold], None)
        if task["look"]:
            add(f"look-{task_id}", task_id, "human", where["done"], "human", "look")
        meta[task_id] = {k: task[k] for k in ("line", "req", "kind", "app", "sheets", "change", "split", "holds")}
        meta[task_id]["mode"] = ("calc" if task["kind"] == "calc" else "scout" if task["kind"] == "scout" else
                                 "write" if task["writer"] == "excel" else
                                 "dw" if dw and not task["split"] else "dryrun/write")
    graph = {name: stage["after"] for name, stage in stages.items()}
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        raise ValueError(f"dependency cycle: {error.args[1]}") from None
    return list(stages.values()), meta, sorted(set(dropped))


def find_run_id(text):
    head = "\n".join(text.splitlines()[:15])
    match = re.search(r"\b(\d{8}-[A-Za-z0-9_]+)\b", head) or re.search(r"(?i)\brun id\W+([A-Za-z0-9][\w-]+)", head)
    return match.group(1) if match else None


def convert(path, dw=False, tasks=None, run_id=None, prefix=None, app=None, keep_deps=False):
    """(plan dict, summary dict). Raises ValueError on input errors."""
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    run_id = run_id or find_run_id(text)
    if not run_id:
        raise ValueError("no run id in the first 15 lines: pass --run-id")
    plan = Plan(text, path, prefix, app)
    plan.parse()
    if not plan.tasks:
        raise ValueError(f"no task rows ({len(plan.skipped)} rows skipped): "
                         + "; ".join(f"line {s['line']}: {s['reason']}" for s in plan.skipped[:6]))
    plan.read_deps()
    only = None
    if tasks:
        only = []
        for ref in tasks:
            hit = plan.resolve(ref.strip())
            if not hit or hit[0] != "task":
                raise ValueError(f"--tasks: {ref} is not a task in the table")
            only.append(hit[1])
        only = list(dict.fromkeys(only))
    stages, meta, dropped = build(plan, dw, only, keep_deps)
    if any(re.fullmatch(SHORT_ID, t) for t in plan.tasks) and not prefix:
        plan.notes.append("short task ids (T1, S1): pass --prefix (e.g. AMB-PSD-) to match the task.json names")
    result = {"run_id": run_id, "source": path.as_posix(), "generated_by": "tools/plan_table.py", "dw": dw,
              "stages": stages, "tasks": meta}
    lanes = {}
    for stage in stages:
        lanes[stage["lane"]] = lanes.get(stage["lane"], 0) + 1
    summary = {"run_id": run_id, "tasks": len(meta), "stages": len(stages), "by_lane": lanes,
               "gates": sorted(s["id"] for s in stages if s["lane"] == "human"),
               "dw": sorted(t for t, m in meta.items() if m["mode"] == "dw"),
               "split": {t: m["split"] for t, m in meta.items() if m["split"]},
               "skipped": plan.skipped, "unresolved": plan.unresolved,
               "notes": list(dict.fromkeys(plan.notes))}
    if dropped:
        summary["dropped_deps"] = [f"{t} (not in --tasks: dependency dropped; --keep-deps keeps it for `add`)"
                                   for t in dropped]
    return result, summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--dw", action="store_true", help="one dw- (dryrun+write) stage per writer task")
    parser.add_argument("--tasks", help="comma list of task ids (or suffixes) to emit")
    parser.add_argument("--run-id")
    parser.add_argument("--prefix", help="prefix for short task ids, e.g. AMB-PSD-")
    parser.add_argument("--app", choices=APPS, help="app for rows whose agent cell names no writer")
    parser.add_argument("--dry-run", action="store_true", help="print the summary only")
    parser.add_argument("--force", action="store_true", help="overwrite --out")
    parser.add_argument("--keep-deps", action="store_true",
                        help="with --tasks: keep dependencies on other tasks as their stage ids (for run_queue add)")
    args = parser.parse_args(argv)
    try:
        plan, summary = convert(args.table, args.dw, args.tasks.split(",") if args.tasks else None, args.run_id,
                                args.prefix, args.app, args.keep_deps)
        out = args.out or args.table.with_suffix(".plan.json")
        if not args.dry_run:
            if out.exists() and not args.force:
                raise ValueError(f"{out.as_posix()} exists: pass --force or another --out")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
            summary["plan"] = out.as_posix()
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(summary))
    return 1 if summary["skipped"] or summary["unresolved"] else 0


if __name__ == "__main__":
    sys.exit(main())
