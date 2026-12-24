"""The swarm's persistent notice board (Jeremy, 2026-12-23; LESSONS O105): facts one agent confirmed and another needs.

It outlives runs, sessions and projects. Nobody reads the whole board: `for` returns only the few facts that match a
task or script, and revit_cs_check / lsp_lint / brief.py print them by themselves.

    python ~/swarm/tools/board.py for <task.json | script.cs | script.lsp> [...] [--max 8]
    python ~/swarm/tools/board.py post --app revit|acad|any --fact "..." --do "..." --tags "A,B" --source <task>
        --by probe|debugger|verifier|scout|reviewer|jeremy [--model "<document title>"]
    python ~/swarm/tools/board.py ingest <task-id>.facts.json | <task-id>.debug.json
    python ~/swarm/tools/board.py hit <fact-id> --source <task>        the fact was known and the mistake happened anyway
    python ~/swarm/tools/board.py confirm <fact-id> --source <task>    a model fact was re-read and still holds
    python ~/swarm/tools/board.py retire <fact-id> --why "..."         wrong, or now an automatic check
    python ~/swarm/tools/board.py list [--app revit] | check

Two kinds, one JSON file per fact (so sessions and machines never overwrite each other):
  board/tool/   Revit, AutoCAD and tool behaviour. Does not expire. In git: no client or model details.
  board/model/  a fact about one model (--model). Local only, dated, marked RECHECK after MODEL_DAYS days.
A repeat of a known fact adds a hit instead of a second note; at LINT_HITS hits `check` asks for an automatic check.
facts.json (any agent may write it next to its manifests; a hook posts it):
  {"run_id","task_id","facts":[{"app","fact","do","tags":["GetLinkOverrides",...],"by","model"(optional)}]}
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

SWARM = Path(__file__).resolve().parent.parent
KINDS = ("tool", "model")
APPS = ("revit", "acad", "any")
BY = ("probe", "debugger", "verifier", "scout", "reviewer", "jeremy")
MODEL_DAYS = 2
LINT_HITS = 2
MAX_SHOWN = 8
FACT_MAX, DO_MAX = 400, 300


def board():
    return Path(os.environ.get("SWARM_BOARD_DIR") or SWARM / "board")


def words(text):
    return set(re.findall(r"[a-z0-9]{3,}", str(text).lower()))


def load(include_retired=False):
    out = []
    for kind in KINDS:
        folder = board() / kind
        for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
            try:
                fact = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            if isinstance(fact, dict) and fact.get("fact") and (include_retired or not fact.get("retired")):
                fact.update(_path=path, id=path.stem, kind=kind)
                out.append(fact)
    return out


def save(fact):
    path = fact["_path"]
    data = {k: v for k, v in fact.items() if not k.startswith("_") and k not in ("id", "kind")}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def find(fact_id):
    fact = next((f for f in load(True) if f["id"] == fact_id), None)
    if fact is None:
        raise ValueError(f"no fact {fact_id!r}")
    return fact


def problems(entry):
    errs = []
    for key, limit in (("fact", FACT_MAX), ("do", DO_MAX)):
        text = str(entry.get(key) or "").strip()
        if len(text) < 15:
            errs.append(f"{key}: say it in a full sentence")
        elif len(text) > limit:
            errs.append(f"{key}: {len(text)} characters (limit {limit})")
    if entry.get("app") not in APPS:
        errs.append(f"app: one of {', '.join(APPS)}")
    if entry.get("by") not in BY:
        errs.append(f"by: who confirmed it, one of {', '.join(BY)}")
    tags = entry.get("tags")
    if not isinstance(tags, list) or not [t for t in tags if len(str(t).strip()) >= 3]:
        errs.append("tags: the words a script or task that needs this would contain (API members, element kinds)")
    if not str(entry.get("source") or "").strip():
        errs.append("source: the task id")
    return errs


def same_fact(entry, kind, facts):
    """The known fact this one repeats, or None."""
    mine = words(entry["fact"])
    tags = {str(t).lower() for t in entry["tags"]}
    for f in facts:
        if f["kind"] != kind or f.get("app") != entry["app"] or (kind == "model" and f.get("model") != entry.get("model")):
            continue
        theirs = words(f["fact"])
        overlap = len(mine & theirs) / max(1, min(len(mine), len(theirs)))
        shared = len(tags & {str(t).lower() for t in f.get("tags", [])})
        if overlap >= 0.75 or (overlap >= 0.45 and shared >= 2):
            return f
    return None


def post(entry, now=None):
    """(id, "posted" | "repeat") - raises ValueError when the entry is not usable."""
    now = time.time() if now is None else now
    errs = problems(entry)
    if errs:
        raise ValueError("; ".join(errs))
    kind = "model" if str(entry.get("model") or "").strip() else "tool"
    known = same_fact(entry, kind, load())
    if known:
        add_hit(known, entry["source"], now)
        return known["id"], "repeat"
    day = datetime.fromtimestamp(now).strftime("%Y%m%d")
    slug = "-".join(re.findall(r"[a-z0-9]+", str(entry["fact"]).lower())[:6])[:48].strip("-")
    path, n = board() / kind / f"{day}-{slug}.json", 2
    while path.exists():
        path, n = board() / kind / f"{day}-{slug}-{n}.json", n + 1
    fact = {"_path": path, "app": entry["app"], "fact": entry["fact"].strip(), "do": entry["do"].strip(),
            "tags": [str(t).strip() for t in entry["tags"] if str(t).strip()], "by": entry["by"],
            "source": str(entry["source"]).strip(), "date": datetime.fromtimestamp(now).strftime("%Y-%m-%d"), "hits": []}
    if kind == "model":
        fact["model"] = entry["model"].strip()
    save(fact)
    return path.stem, "posted"


def add_hit(fact, source, now=None):
    now = time.time() if now is None else now
    source = str(source).strip()
    if source and source != fact.get("source") and source not in [h.get("source") for h in fact.get("hits", [])]:
        fact.setdefault("hits", []).append({"source": source, "date": datetime.fromtimestamp(now).strftime("%Y-%m-%d")})
        save(fact)
    return len(fact.get("hits", []))


# ---- matching -------------------------------------------------------------------------------------------------------
def tag_in(tag, text):
    return re.search(r"(?<![A-Za-z0-9])" + re.escape(tag.lower()) + r"(?![a-z0-9])", text) is not None


def strong(tag):
    """An API member or a multi-word phrase says much more than a single common word."""
    return bool(re.search(r"[a-z][A-Z]|[A-Za-z]\.[A-Z]|_|\s|-", tag)) or len(tag) >= 14


def match(text, app=None, facts=None, limit=MAX_SHOWN):
    """The facts whose tags appear in the text, best first: one strong tag or two ordinary ones."""
    low = text.lower()
    ranked = []
    for f in load() if facts is None else facts:
        if app and f.get("app") not in (app, "any"):
            continue
        if f["kind"] == "model" and f.get("model", "").lower() not in low:
            continue
        hit = [t for t in f.get("tags", []) if tag_in(t, low)]
        score = sum(2 if strong(t) else 1 for t in hit)
        if score >= 2:
            ranked.append((score + min(len(f.get("hits", [])), 3), f.get("date", ""), f))
    ranked.sort(key=lambda r: (r[0], r[1]), reverse=True)
    return [f for _s, _d, f in ranked[:limit]]


def text_of(path):
    """(text to match, app) for a task.json (plus its newest script, if any) or a script."""
    path = Path(path)
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    if path.suffix.lower() in (".cs", ".lsp"):
        return raw, "revit" if path.suffix.lower() == ".cs" else "acad"
    app = None
    try:
        app = {"revit": "revit", "acad": "acad", "autocad": "acad"}.get(str(json.loads(raw).get("app")).lower())
    except (ValueError, AttributeError):
        pass
    return raw, app


def line_for(fact, now=None):
    now = time.time() if now is None else now
    age = ""
    if fact["kind"] == "model":
        date = fact.get("checked") or fact.get("date", "")
        try:
            days = (now - datetime.strptime(date, "%Y-%m-%d").timestamp()) / 86400
        except ValueError:
            days = MODEL_DAYS + 1
        age = f" [{fact['model']}, read {date}{'; RECHECK before use' if days > MODEL_DAYS else ''}]"
    hits = len(fact.get("hits", []))
    seen = f"; happened again {hits}x" if hits else ""
    return f"- {fact['fact']} DO: {fact['do']}{age} ({fact['id']}, {fact.get('by')}{seen})"


def notes(paths, limit=MAX_SHOWN):
    """Board lines for these files, [] when nothing matches. Never raises: the board must not break a checker."""
    try:
        text, apps = [], set()
        for p in paths:
            raw, app = text_of(p)
            text.append(raw)
            apps.add(app)
        app = next(iter(apps)) if len(apps) == 1 else None
        return [line_for(f) for f in match("\n".join(text), app, limit=limit)]
    except Exception:  # noqa: BLE001
        return []


def print_notes(paths, stream=None):
    lines = notes(paths)
    if lines:
        print("Notice board (facts that match this script; check each one):", file=stream or sys.stdout)
        for ln in lines:
            print("  " + ln, file=stream or sys.stdout)


# ---- posting from manifests -----------------------------------------------------------------------------------------
MEMBER_RE = re.compile(r"\b(?:[A-Z][a-z0-9]+){2,}\b|\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b|\b(?:vla|vlax|vl|swl)[-:][\w-]+", 0)


def entries_from(path):
    """[(entry)] from a facts.json, or the lesson of a debug.json that has no facts.json beside it."""
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    task = str(data.get("task_id") or path.name.split(".", 1)[0])
    if path.name.endswith(".facts.json"):
        rows = data.get("facts")
        if not isinstance(rows, list):
            raise ValueError('facts.json needs "facts": [...]')
        return [dict(r, source=r.get("source") or task) for r in rows if isinstance(r, dict)]
    lesson = str(data.get("lesson") or "").strip()
    if len(lesson) < 15 or lesson.lower().startswith("none") or data.get("confidence") == "low" \
            or path.with_name(f"{task}.facts.json").exists():
        return []
    tags = list(dict.fromkeys(MEMBER_RE.findall(lesson)))[:6]
    if not tags:
        return []
    app = "acad" if str(data.get("new_script") or "").lower().endswith(".lsp") else "revit"
    cause = " ".join(str(data.get("cause") or "").split())
    return [{"app": app, "fact": (cause[:FACT_MAX - 3] + "...") if len(cause) > FACT_MAX else cause,
             "do": lesson[:DO_MAX], "tags": tags, "by": "debugger", "source": task}]


def ingest(path, now=None):
    """[(id or None, "posted" | "repeat" | why not)] for one facts.json / debug.json."""
    out = []
    for entry in entries_from(path):
        try:
            out.append(post(entry, now))
        except ValueError as e:
            out.append((None, f"not posted ({e}): {str(entry.get('fact'))[:80]}"))
    return out


def lint_candidates(facts=None):
    return [f for f in (load() if facts is None else facts) if len(f.get("hits", [])) >= LINT_HITS]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("for")
    p.add_argument("files", nargs="+")
    p.add_argument("--max", type=int, default=MAX_SHOWN)
    p = sub.add_parser("post")
    for name in ("app", "fact", "do", "tags", "source", "by"):
        p.add_argument(f"--{name}", required=True)
    p.add_argument("--model", default="")
    p = sub.add_parser("ingest")
    p.add_argument("file")
    for name in ("hit", "confirm", "retire"):
        p = sub.add_parser(name)
        p.add_argument("id")
        p.add_argument("--why" if name == "retire" else "--source", dest="text", required=True)
    p = sub.add_parser("list")
    p.add_argument("--app", choices=APPS)
    sub.add_parser("check")
    args = parser.parse_args(argv)
    try:
        if args.command == "for":
            lines = notes(args.files, args.max)
            print("\n".join(lines) if lines else "no board facts match")
        elif args.command == "post":
            fact_id, what = post({"app": args.app, "fact": args.fact, "do": args.do, "by": args.by, "model": args.model,
                                  "source": args.source, "tags": [t for t in args.tags.split(",") if t.strip()]})
            print(json.dumps({"id": fact_id, "result": what}))
        elif args.command == "ingest":
            print(json.dumps([{"id": i, "result": w} for i, w in ingest(args.file)]))
        elif args.command == "hit":
            n = add_hit(find(args.id), args.text)
            print(json.dumps({"id": args.id, "hits": n, "make_it_a_check": n >= LINT_HITS}))
        elif args.command == "confirm":
            fact = find(args.id)
            fact.update(checked=datetime.now().strftime("%Y-%m-%d"), checked_by=args.text)
            save(fact)
            print(json.dumps({"id": args.id, "checked": fact["checked"]}))
        elif args.command == "retire":
            fact = find(args.id)
            fact["retired"] = {"why": args.text, "date": datetime.now().strftime("%Y-%m-%d")}
            save(fact)
            print(json.dumps({"id": args.id, "retired": True}))
        elif args.command == "list":
            for f in load():
                if not args.app or f.get("app") in (args.app, "any"):
                    print(line_for(f))
        else:
            facts = load()
            print(f"{len(facts)} facts ({sum(f['kind'] == 'model' for f in facts)} about one model)")
            for f in lint_candidates(facts):
                print(f"MAKE IT A CHECK: {f['id']} happened again in "
                      + ", ".join(h["source"] for h in f["hits"]) + f": {f['fact'][:120]}")
            for f in facts:
                if "RECHECK" in line_for(f):
                    print(f"RECHECK: {f['id']} ({f['model']}): {f['fact'][:120]}")
    except (OSError, ValueError) as e:
        print(f"ERROR {e}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
