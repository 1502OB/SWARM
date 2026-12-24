"""Hard stops shared by writer_guard.py and orchestrator_guard.py (Jeremy, 2026-12-23; LESSONS J26-J28, O105-O108).

1. Version stop (J27): a task may run at most MAX_VERSIONS different scripts live (dry runs count; the same bytes
   count once). The next new script is blocked until Jeremy says so:
       python ~/swarm/tools/stops.py approve-version <task> --words "<his words>"      (one more version per approval)
2. Sync stop (J27): no Revit sync while a successful Revit write has no newer verify.json. Only when Jeremy orders the
   sync anyway:  python ~/swarm/tools/stops.py approve-sync <PREFIX> --words "<his words>"      (one sync per approval)
3. Review gate (J26): the REAL run of a high-risk Revit script (new piping, deletes, family placement, schedule cells,
   view templates) needs <task>.review-code.json and <task>.review-design.json for exactly the bytes being sent, with
   nothing left open (tools/review_gate.py). Dry runs and probes are not held.

Why code and not a brief: the written rules for all three were skipped under speed pressure (WA17 ran 21 versions of
one task, PKP synced 71 unverified writes; retro/20261223-review-council-test.md).

State lives in <SWARM>/locks (SWARM_LOCKS_DIR in tests): live_versions.jsonl, syncs.jsonl, version_approved.txt,
sync_approved.txt. Standard library only. Imported by the hooks (~/.claude/hooks) and by swarm tools.
"""
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guardlib import strip_cs  # noqa: E402
from paths import SWARM, fwd  # noqa: E402

MAX_VERSIONS = 3
RULE_START = datetime(2026, 12, 23, 18, 0).timestamp()  # writes older than the rule are not held against a sync
STOPS = f"python {fwd(SWARM)}/tools/stops.py"
GATE = f"python {fwd(SWARM)}/tools/review_gate.py"


def locks():
    return Path(os.environ.get("SWARM_LOCKS_DIR", fwd(SWARM / "locks")))


def root():
    """Project folders are looked up here (SWARM_PROJECTS_DIR: tests only)."""
    return Path(os.environ.get("SWARM_PROJECTS_DIR", fwd(SWARM)))


def _rows(path):
    out = []
    try:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                out.append(row)
    except OSError:
        pass
    return out


def _append(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")


def fingerprint(path, code):
    """sha256 of the file's bytes (what revit_cs_check records as the script's sha), else of the inline code."""
    if path:
        try:
            return hashlib.sha256(Path(path).read_bytes()).hexdigest()
        except OSError:
            pass
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


# ---- which task is this script --------------------------------------------------------------------------------------
TASK_RE = r"[A-Z][A-Z0-9]{1,5}(?:-[A-Za-z0-9]+)+"
MARKER_RE = re.compile(rf"^\s*(?://|;+)\s*({TASK_RE}(?:\.[A-Za-z]\w{{0,5}})?)\s+v\d+", re.IGNORECASE)
NAME_RE = re.compile(rf"^({TASK_RE}(?:\.(?!v\d)[A-Za-z]\w{{0,5}})*)(?:\.v\d+\w*)?\.(?:cs|lsp)$", re.IGNORECASE)
# cleanup, revert and restore scripts undo a problem: they never wait for a review or a version approval
SIDE_RE = re.compile(r"\.(cleanup|revert|restore|vprobe|probe|post|check|scan)\b|\b(?:cleanup|revert)\b", re.IGNORECASE)


def script_key(code, path=""):
    """"PKP-RD-T1" / "ATZ-R17-T1.A" for a task script, None for a library, cleanup or probe script."""
    p = fwd(path)
    first = code.lstrip("\ufeff").split("\n", 1)[0]
    if p and "/library/" in p.lower():
        return None
    if SIDE_RE.search(Path(p).name) or SIDE_RE.search(first):
        return None
    m = NAME_RE.match(Path(p).name) if p else None
    if m:
        return m.group(1).upper()
    m = MARKER_RE.match(first)
    return m.group(1).upper() if m else None


# ---- 1. version stop ------------------------------------------------------------------------------------------------
def versions_run(key):
    """Different script fingerprints that already ran live for this key, oldest first."""
    seen = []
    for row in _rows(locks() / "live_versions.jsonl"):
        if row.get("key") == key and row.get("sha") not in seen:
            seen.append(row.get("sha"))
    return seen


def version_limit(key):
    limit = MAX_VERSIONS
    try:
        lines = (locks() / "version_approved.txt").read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return limit
    for line in lines:
        part = line.split("#", 1)[0].split()
        if len(part) == 2 and part[0].upper() == key and part[1].isdigit():
            limit = max(limit, int(part[1]))
    return limit


def version_problem(key, digest):
    """None, or why this script may not run live yet."""
    seen = versions_run(key)
    limit = version_limit(key)
    if digest in seen or len(seen) < limit:
        return None
    return (f"VERSION STOP: {key} already ran {len(seen)} different scripts live (limit {limit}). Do not send or rename "
            f"it. Stop, release the lock and report: Jeremy decides (simpler approach, hand fix, or one more version). "
            f"After his go the orchestrator runs: {STOPS} approve-version {key} --words \"<his words>\"")


def record_version(key, digest, now=None):
    if digest not in versions_run(key):
        _append(locks() / "live_versions.jsonl", {"key": key, "sha": digest, "at": time.time() if now is None else now})


def approve_version(key, words, now=None):
    """Allow one more live version than have run; returns the new limit."""
    key = key.strip().upper()
    limit = max(len(versions_run(key)), MAX_VERSIONS) + 1  # asking twice for the same stop adds nothing
    path = locks() / "version_approved.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.fromtimestamp(time.time() if now is None else now).strftime("%Y-%m-%d %H:%M")
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(f"{key} {limit}  # {stamp} Jeremy: {' '.join(words.split())}\n")
    return limit


# ---- 2. sync stop ---------------------------------------------------------------------------------------------------
COMMENT_RE = re.compile(r"\bComment\s*=\s*@?\"([^\"]*)\"")


def manifest_folders():
    """Every <project>/manifests plus the legacy <swarm>/manifests, once each (project folders can be junctions)."""
    out, seen = [], set()
    base = root()
    try:
        names = [base] + sorted(p for p in base.iterdir() if p.is_dir())
    except OSError:
        return out
    for folder in names:
        m = folder / "manifests"
        if not m.is_dir():
            continue
        real = os.path.normcase(os.path.realpath(m))
        if real not in seen:
            seen.add(real)
            out.append(m)
    return out


def last_sync(prefix):
    return max((row.get("at", 0) for row in _rows(locks() / "syncs.jsonl") if row.get("prefix") == prefix),
               default=RULE_START)


def _is_revit(folder, task):
    try:
        data = json.loads((folder / f"{task}.task.json").read_text(encoding="utf-8-sig"))
        return str(data.get("app", "revit")).lower() != "acad" and str(data.get("app", "revit")).lower() != "autocad"
    except (OSError, ValueError, AttributeError):
        return True


def recent_writes():
    """{prefix: [folders]} with a write.json newer than that prefix's last sync."""
    out = {}
    for folder in manifest_folders():
        try:
            entries = list(os.scandir(folder))
        except OSError:
            continue
        for e in entries:
            if not e.name.endswith(".write.json"):
                continue
            prefix = e.name.split("-", 1)[0]
            if re.fullmatch(r"[A-Z][A-Z0-9]{1,5}", prefix) and e.stat().st_mtime > last_sync(prefix):
                if folder not in out.setdefault(prefix, []):
                    out[prefix].append(folder)
    return out


def gaps_for(prefix, folders):
    sys.path.insert(0, fwd(SWARM / "tools"))
    import verify_gaps
    rows = []
    for folder in folders:
        _n, gaps = verify_gaps.scan(folder, prefix, last_sync(prefix))
        rows += [(task, why) for task, why in gaps if _is_revit(folder, task)]
    return rows


def sync_approval(prefix):
    """The unused approval line for this prefix, or None."""
    try:
        lines = (locks() / "sync_approved.txt").read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return None
    return next((ln for ln in lines if ln.split("#", 1)[0].strip().upper() == prefix), None)


def approve_sync(prefix, words, now=None):
    path = locks() / "sync_approved.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.fromtimestamp(time.time() if now is None else now).strftime("%Y-%m-%d %H:%M")
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(f"{prefix.strip().upper()}  # {stamp} Jeremy: {' '.join(words.split())}\n")


def _use_approval(line):
    path = locks() / "sync_approved.txt"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    lines.remove(line)
    path.write_text("".join(ln + "\n" for ln in lines), encoding="utf-8", newline="\n")


def sync_problem(comment, now=None):
    """None (and the sync is recorded) when every write since the last sync is verified, else why it is blocked."""
    try:
        writes = recent_writes()
        named = [p for p in writes if re.search(rf"\b{p}\b", comment or "")]
        chosen = named or list(writes)
        gaps = {p: gaps_for(p, writes[p]) for p in chosen}
    except Exception as e:  # noqa: BLE001 - a stop that cannot check must not wave the sync through
        return (f"SYNC STOP: could not check for unverified writes ({type(e).__name__}: {e}). Fix the check, or with "
                f"Jeremy's go: {STOPS} approve-sync <PREFIX> --words \"<his words>\"") if not _any_approval() else None
    gaps = {p: g for p, g in gaps.items() if g}
    if gaps and not named and len(writes) > 1:
        return ("SYNC STOP: several projects have writes since their last sync "
                f"({', '.join(sorted(writes))}) and {', '.join(sorted(gaps))} has unverified ones. Name this model's "
                "task prefix in the sync comment, e.g. \"PKP SYNC B after batch 3 (Claude)\".")
    approved = []
    for prefix in list(gaps):
        line = sync_approval(prefix)
        if line:
            approved.append((prefix, line, len(gaps.pop(prefix))))
    if gaps:
        prefix, rows = sorted(gaps.items())[0]
        shown = "; ".join(f"{t}: {w}" for t, w in rows[:6]) + (f"; +{len(rows) - 6} more" if len(rows) > 6 else "")
        return (f"SYNC STOP: {len(rows)} {prefix} write(s) have no verify.json newer than the write ({shown}). Run the "
                f"verifier (tools/verify_probe.py) on them first. Only if Jeremy orders the sync anyway: "
                f"{STOPS} approve-sync {prefix} --words \"<his words>\"")
    at = time.time() if now is None else now
    for prefix, line, count in approved:
        _use_approval(line)
        _append(locks() / "syncs.jsonl", {"prefix": prefix, "at": at, "unverified": count, "approved": line})
    for prefix in chosen:
        if prefix not in [a[0] for a in approved]:
            _append(locks() / "syncs.jsonl", {"prefix": prefix, "at": at, "unverified": 0})
    return None


def _any_approval():
    try:
        text = (locks() / "sync_approved.txt").read_text(encoding="utf-8-sig")
    except OSError:
        return False
    return any(ln.split("#", 1)[0].strip() for ln in text.splitlines())


# ---- 3. review gate -------------------------------------------------------------------------------------------------
RISKS = (
    ("new piping", re.compile(r"\bPipe\.Create\b|\bFlexPipe\.Create\b|\bBreakCurve\b|"
                              r"\bNew(?:Tee|Elbow|Takeoff|Union|Transition|Cross)Fitting\b")),
    ("delete", re.compile(r"(?<!\bFile)(?<!\bDirectory)\.\s*Delete\s*\(")),
    ("family placement", re.compile(r"\bNewFamilyInstance\b|\bLoadFamily(?:Symbol)?\s*\(|\bEditFamily\s*\(")),
    ("schedule cells", re.compile(r"\bSetCellText\b|\b(?:Insert|Remove)(?:Row|Column)\s*\(")),
    ("view template", re.compile(r"\bApplyViewTemplateParameters\b|\bCreateViewTemplate\b|"
                                 r"\bSetNonControlledTemplateParameterIds\b|\.\s*ViewTemplateId\s*=(?!=)")),
)
SEATS = ("review-code", "review-design")
DRY_WORDS = ("dry", "probe", "plan", "check", "post", "verify", "scan", "read")


def high_risk(source):
    """Risk names found in the script's own code (strings and comments ignored)."""
    bare = strip_cs(source)
    return [name for name, rx in RISKS if rx.search(bare)]


def is_real_run(parameters):
    """False for a dry run / probe call: the first parameter says so (task scripts take ["dryrun"|"write", id])."""
    if isinstance(parameters, str):
        try:
            parameters = json.loads(parameters)
        except ValueError:
            parameters = [parameters]
    words = [str(p).strip().lower() for p in parameters] if isinstance(parameters, list) else []
    return not (words and (words[0].startswith(DRY_WORDS) or "dryrun" in words))


def source_of(path, code):
    """The script the scripter wrote: scripts/<name> for a combined scripts/.emit/<name>, else the code itself."""
    p = Path(path) if path else None
    if p is not None and p.parent.name == ".emit":
        try:
            return (p.parent.parent / p.name).read_text(encoding="utf-8-sig")
        except OSError:
            return code
    return code


def review_state(path, digest):
    """None when this seat's review covers these exact bytes with nothing open, else the reason."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError:
        return "missing"
    except ValueError:
        return "not readable JSON"
    if not data.get("sha256"):
        return f"not finished ({GATE} finish)"
    if digest not in [data["sha256"]] + [c.get("sha256") for c in data.get("carried") or []]:
        return "reviewed other bytes (the script changed since)"
    if data.get("verdict") != "RUN":
        left = [f for f in data.get("findings") or [] if not f.get("resolved")]
        if left or not data.get("findings"):
            return f"{data.get('verdict')} with {len(left)} open finding(s)"
    return None


def review_problem(key, code, path, parameters, digest):
    """None, or why the real run of a high-risk script is held."""
    if not is_real_run(parameters):
        return None
    risks = high_risk(source_of(path, code))
    if not risks:
        return None
    task = key.split(".", 1)[0]
    names = [key] if key == task else [key, task]
    folders = [f for f in manifest_folders() if any(f.glob(f"{task}.task.json"))] or manifest_folders()
    bad = []
    for seat in SEATS:
        states = [review_state(f / f"{n}.{seat}.json", digest) for f in folders for n in names]
        if None not in states:
            real = [s for s in states if s != "missing"]
            bad.append(f"{seat}: {real[0] if real else 'missing'}")
    if not bad:
        return None
    return (f"REVIEW GATE: {key} is high-risk ({', '.join(risks)}) and its real run needs both reviews of these exact "
            f"bytes ({'; '.join(bad)}). Dry runs are allowed. Stop after the dry run and report; the orchestrator sends "
            f"review-code and review-design, or carries a small edit forward ({GATE} carry).")
