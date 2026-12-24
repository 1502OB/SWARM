"""PreToolUse guard for revit-writer and acad-writer. Usage: writer_guard.py revit|acad

1. Lock held: every Revit / AutoCAD MCP call is blocked unless swarm/locks/<app>.lock holds a task id
   (not missing, empty, or "released"). The writer takes the lock with Write before its first MCP call.
2. AutoCAD: blocks code that would save-as, close or quit, including code inside a .lsp passed to
   (load "..."); an in-place save of a DWG (vla-Save, or drawing.save without a path) is allowed.
3. Revit split (Jeremy, 2026-11-02). `writer_guard.py revit` (revit-writer): model edits in transactions,
   plus switching to a model already open; save / sync / relinquish / close / detach / audit / open blocked.
   `writer_guard.py revit-ops` (revit-ops agent): those file operations, plus opening files listed in
   swarm/locks/revit_open_approved.txt (Jeremy approves each); transactions and model edits blocked.
   Both: PostCommand, Process.Start and UIApplication members other than OpenAndActivateDocument /
   ActiveUIDocument stay blocked.
4. `writer_guard.py acad-ops` (acad-ops agent, Jeremy 2026-11-03): AutoCAD file operations only — drawing open
   for DWGs listed in swarm/locks/acad_open_approved.txt (exact file, or folder entry ending in '/'), switching the
   active drawing (one vla-activate call), in-place save, info/status/init, query LISP. Entity edits, save-as,
   quit and purge blocked; close only as in 6. Same acad.lock as the writer.
5. (2026-11-06) Patterns are matched against code with C# string literals and comments removed (a text note
   "CLOSE TO WALL" or a comment "Audit" is not a call), and the AutoCAD save/close check only reads the command
   strings sent with (command ...), vl-cmdf and vla-SendCommand (a label "EXIT" is not a command). Queued
   commands: vla-SendCommand / vla-PostCommand (raw or through swl:queue-command in the shared library) may send
   only the commands in QUEUE_ALLOWED; reflection that can reach blocked members (GetMethod, InvokeMember) is
   blocked. Tests: hooks/tests/test_guards.py.
   (2026-11-10, Jeremy) revit-writer exception: typeof(IFamilyLoadOptions).GetMethod("OnFamilyFound" |
   "OnSharedFamilyFound") is allowed, for an Emit-built IFamilyLoadOptions (family reload with overwrite). The
   reflection rule also now blocks GetMethods/GetMember(s)/GetRuntimeMethod(s)/CreateDelegate and emitted call
   opcodes (OpCodes.Call/Callvirt/Calli/Ldftn/Ldvirtftn), so the exception cannot reach Save or Sync.
6. (2026-11-09) acad-ops may close a drawing (Jeremy D2) only with the exact ACAD_CLOSE_RE form: Saved = :vlax-true,
   not the active drawing, (vla-Close d :vlax-false); the orchestrator sends it only on an explicit close step.
   `writer_guard.py scripter|script-debugger` (Jeremy D1) on Write|Edit: Edit only swarm/scripts/*.lsp and the
   agent's own manifests (<task-id>.expected.json; debugger also .debug.json, .debug.c<n>.json and .chatgpt.json); Write only into swarm/scripts/ and
   those manifests. Paths come from hooks/paths.py (SWARM_HOME, else ~/swarm).
7. (2026-12-23, Jeremy) hard stops from run_stops.py, after every other check passed: a 4th different version of a
   task's script does not run live without his go (Revit and AutoCAD), and the real run of a high-risk Revit script
   needs its two reviews. revit-ops cannot sync while writes are unverified. State: swarm/locks/*.jsonl, *_approved.txt.
Exit code 2 blocks the call and feeds stderr back to the agent.
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_stops  # noqa: E402  (2026-12-23: version stop, sync stop, review gate)
from guardlib import lisp_command_strings, revit_code, strip_cs, strip_lisp_comments  # noqa: E402
from paths import SWARM, fwd, norm  # noqa: E402  (2026-11-09: no hard-coded user folder)

LOCKS = Path(os.environ.get("SWARM_LOCKS_DIR", fwd(SWARM / "locks")))  # override for hook tests only
SWARM_LIB = fwd(SWARM / "library/acad/swarm_lib.lsp")  # shared AutoLISP library (wraps SendCommand)
TOOLS = fwd(SWARM / "tools")
# Commands a writer may queue with vla-SendCommand (they cannot run inside the dispatcher's (command) context).
QUEUE_ALLOWED = re.compile(r"^\s*_?\.?-?(XREF|PDFATTACH|IMAGE|IMAGEATTACH|PUBLISH|REGENALL)\b", re.IGNORECASE)
REFLECTION_DENY = re.compile(
    r"\b(GetMethods?|GetRuntimeMethods?|GetDeclaredMethods?|GetMembers?|InvokeMember|CreateDelegate|"
    r"OpCodes\s*\.\s*(?:Call|Callvirt|Calli|Ldftn|Ldvirtftn))\b")
# Jeremy 2026-11-10 (24-071): the one reflection a revit-writer may use is building an IFamilyLoadOptions with
# Reflection.Emit (the bridge has no class declarations), so a family can be reloaded with overwrite. Exactly these
# two lookups are allowed; any other GetMethod, member lookup or emitted call instruction is still blocked.
FAMILY_LOAD_OPTIONS_OK = re.compile(
    r'typeof\s*\(\s*(?:Autodesk\s*\.\s*Revit\s*\.\s*DB\s*\.\s*)?IFamilyLoadOptions\s*\)\s*\.\s*'
    r'GetMethod\s*\(\s*"(?:OnFamilyFound|OnSharedFamilyFound)"\s*\)')

# Jeremy, 2026-11-02 (split): revit-writer = model edits in transactions + switching to an already-open model.
# File operations (save / save-as / sync / relinquish / close / detach / audit / open) belong to revit-ops only.
REVIT_DENY = re.compile(
    r"\b(Save|SaveAs|SynchronizeWithCentral|RelinquishOwnership|Close|PostCommand|"
    r"Process\.Start|OpenDocumentFile|DetachFromCentral\w*|Audit|SetAudit)\b"
)
# revit-ops: file operations allowed, model edits blocked.
OPS_DENY = re.compile(
    r"\b(Transaction|SubTransaction|TransactionGroup|ElementTransformUtils|PostCommand|Process\.Start|"
    r"Delete|NewFamilyInstance|Pipe\.Create|Duct\.Create|TextNote\.Create|IndependentTag\.Create|"
    r"RevisionCloud\.Create|EditFamily|LoadFamily|Regenerate)\b"
    r"|(\.\s*Set\s*\()"
)
# Opening a Revit file that is NOT already open needs Jeremy's per-file approval: the orchestrator adds the
# approved path (one per line, as written in the code) to swarm/locks/revit_open_approved.txt after Jeremy
# approves it in chat. Switching to a model already open (target from Application.Documents) needs no approval.
OPEN_APPROVALS = LOCKS / "revit_open_approved.txt"
UIAPP_RE = re.compile(r"\bUIApplication\b")
UIAPP_ALLOWED_MEMBERS = {"OpenAndActivateDocument", "ActiveUIDocument", "Application"}
UIAPP_VAR_RE = re.compile(r"\b(?:var|UIApplication)\s+(\w+)\s*=\s*new\s+UIApplication\s*\(")
OPEN_CALL_RE = re.compile(r"\b(OpenDocumentFile|OpenAndActivateDocument)\b")


def _approved_paths():
    try:
        lines = OPEN_APPROVALS.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    return [ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")]


def revit_open_problem(code):
    """None if the code opens/activates only already-open models or Jeremy-approved files, else the reason."""
    for var in UIAPP_VAR_RE.findall(code):
        for member in re.findall(r"\b" + re.escape(var) + r"\s*\.\s*(\w+)", code):
            if member not in UIAPP_ALLOWED_MEMBERS:
                return f"UIApplication member '{member}' is not allowed; only OpenAndActivateDocument / ActiveUIDocument"
    if not OPEN_CALL_RE.search(code):
        return None
    if re.search(r"Application\s*\.\s*Documents\b", code) and "OpenDocumentFile" not in code \
            and not re.search(r"OpenAndActivateDocument\s*\(\s*@?\"", code):
        return None  # switching to a model already open in the session (target taken from Application.Documents)
    approved = _approved_paths()
    if any(p in code for p in approved):
        return None
    return ("opening a Revit file that is not already open needs Jeremy's approval for that file; the orchestrator "
            f"adds the approved path to {OPEN_APPROVALS.as_posix()} after he approves it")
# In-place saves are allowed (Jeremy, 2026-10-21): vla-Save in LISP, and drawing.save with no path.
# Save-as, close, quit, open and purge stay blocked.
# A command string (first token) that saves-as / closes / quits; checked only on real command strings.
ACAD_DENY_CMD = re.compile(r"^\s*_?\.?(QSAVE|SAVE|SAVEAS|SAVEALL|CLOSE|CLOSEALL|QUIT|EXIT|WBLOCK|ETRANSMIT)\b",
                           re.IGNORECASE)
# ActiveX calls that save-as / close (checked on code with ; comments removed).
ACAD_DENY = re.compile(r"\bvla-(SaveAs|Close)\b|\bvlax-invoke[^)]*'(SaveAs|Close)\b", re.IGNORECASE)
QUEUE_CALL = re.compile(r'\(\s*swl:queue-command\s+"((?:\\.|[^"\\])*)"', re.IGNORECASE)
ACAD_DRAWING_DENY = re.compile(r"save|close|open|new|quit|purge", re.IGNORECASE)
LOAD_RE = re.compile(r'\(\s*load\s+"([^"]+)"', re.IGNORECASE)


def block(msg):
    sys.stderr.write("BLOCKED by writer_guard: " + msg + "\n")
    sys.exit(2)


def check_lock(app):
    path = LOCKS / f"{app}.lock"
    try:
        holder = path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        holder = ""
    if not holder or holder.lower() == "released":
        block(f"{path.as_posix()} is not held. Write your task id to it before any {app} call, "
              "and release it only after your last call.")


def main():
    app = sys.argv[1] if len(sys.argv) > 1 else ""
    if app == "revit-ops":
        return ops_main()
    if app == "acad-ops":
        return acad_ops_main()
    if app in OWN_MANIFESTS:
        return script_files_main(app)
    if app not in ("revit", "acad"):
        block(f"unknown app '{app}'")
    try:
        payload = json.load(sys.stdin)
    except Exception:
        block("could not parse hook input")
    tool = payload.get("tool_name", "")
    ti = payload.get("tool_input") or {}
    prefix = "mcp__revit-mcp__" if app == "revit" else "mcp__autocad-mcp__"
    if not tool.startswith(prefix):
        sys.exit(0)
    check_lock(app)

    if app == "revit" and tool == prefix + "send_code_to_revit":
        code, err = revit_code(ti)
        if err:
            block(err)
        bare = strip_cs(FAMILY_LOAD_OPTIONS_OK.sub("IFLO_METHOD", code))
        m = REVIT_DENY.search(bare) or REFLECTION_DENY.search(bare)
        if m:
            block(f"code references '{m.group(1)}'; revit-writer only edits the model in transactions. Save, sync, "
                  "relinquish, close, detach, audit and opening files belong to the revit-ops agent")
        why = revit_open_problem(code)
        if why:
            block(why)
        live_stops([(str(ti.get("codeFile") or ""), code)], ti.get("parameters"), revit=True)

    if app == "acad":
        short = tool[len(prefix):]
        op = str(ti.get("operation", ""))
        in_place_save = op == "save" and not (ti.get("data") or {}).get("path")
        if short == "drawing" and ACAD_DRAWING_DENY.search(op) and not in_place_save:
            block(f"drawing.{op} is not allowed; writers never save, open, close or purge the DWG")
        if short == "system" and op == "execute_lisp":
            code = str((ti.get("data") or {}).get("code", ""))
            texts = [("execute_lisp", code)]
            for f in LOAD_RE.findall(code):
                try:
                    texts.append((f, Path(f).read_text(encoding="utf-8", errors="replace")))
                except OSError:
                    block(f"cannot read '{f}' to check it; load only scripts under swarm/scripts")
                why = lint_problem(f)
                if why:
                    block(why)
            for where, text in texts:
                why = acad_text_problem(text, is_library=Path(where).as_posix().lower() == SWARM_LIB.lower())
                if why:
                    block(f"{where}: {why}")
            live_stops([(f, t) for f, t in texts if re.search(r"/scripts/[^/]+\.lsp$", fwd(f), re.IGNORECASE)])
    sys.exit(0)


TX_RE = re.compile(r"\b(Transaction|SubTransaction|TransactionGroup)\b")


def live_stops(scripts, parameters=None, revit=False):
    """Version stop, then (Revit) the review gate; the versions count only when the whole call is let through."""
    ran = []
    for path, code in scripts:
        key = run_stops.script_key(code, path)
        if not key or (revit and not TX_RE.search(strip_cs(code))):
            continue  # library, cleanup and read-only probe scripts are not task versions
        digest = run_stops.fingerprint(path, code)
        why = run_stops.version_problem(key, digest)
        if why is None and revit:
            why = run_stops.review_problem(key, code, path, parameters, digest)
        if why:
            block(why)
        ran.append((key, digest))
    for key, digest in ran:
        run_stops.record_version(key, digest)


# ---- scripter / script-debugger file writes (Jeremy D1, 2026-11-09). `writer_guard.py scripter|script-debugger`
# on Write|Edit. Edit (a one-paren fix instead of a whole-file rewrite) only on swarm/scripts/*.lsp|*.cs and the
# agent's own manifests; Write only into swarm/scripts/ (scripts of any kind) and the agent's own manifests.
# 2026-12-11 speed pass: Edit allowed on .cs too (scripter-revit rewrote ~22 KB files ~5x per task; a changed .cs
# still fails its precheck byte check, so nothing unreviewed reaches a writer).
# The hook payload carries no task id, so "own manifests" = the manifest kinds that agent produces, in a project's
# manifests folder (swarm/<project>/manifests or the legacy swarm/manifests), named <task-id>.<kind>.json.
OWN_MANIFESTS = {
    "scripter": ("expected", "facts"),  # facts: notice board entries (2026-12-23, tools/board.py)
    "script-debugger": ("debug", "expected", "chatgpt", "facts"),  # chatgpt: cycle-2 second opinion log (R100, 2026-11-20)
    # 2026-11-11: the offline Revit script gate writes its verdict only; it never touches a script.
    "script-checker": ("precheck", "facts"),
    # 2026-12-23 (J26): the two review seats write their review only.
    "review-code": ("review-code", "facts"),
    "review-design": ("review-design", "facts"),
}
# 2026-11-25 (LESSONS R117, retro 20261120-ATZ P8): debug cycles after the first write <task>.debug.c<n>.json so
# cycle 1 is never overwritten and the R100 ladder can be counted from the files.
OWN_MANIFEST_PATTERNS = {"script-debugger": (r"debug\.c[1-9][0-9]?",)}
READ_ONLY_SCRIPT_AGENTS = ("script-checker", "review-code", "review-design")
TASK_FILE = r"[A-Za-z0-9][A-Za-z0-9._-]*"


def script_file_problem(agent, tool, path):
    """None if this agent may Write/Edit this file, else why not."""
    if not path:
        return f"{tool} without a file_path"
    target = norm(path)
    root = norm(SWARM)
    kinds = "|".join([re.escape(k) for k in OWN_MANIFESTS[agent]] + list(OWN_MANIFEST_PATTERNS.get(agent, ())))
    manifest = re.compile(rf"^{re.escape(root)}/(?:[^/]+/)?manifests/{TASK_FILE}\.(?:{kinds})\.json$")
    if manifest.match(target):
        return None
    if agent in READ_ONLY_SCRIPT_AGENTS:
        return (f"{agent} may {tool} only its own manifests (<project>/manifests/<task-id>.{OWN_MANIFESTS[agent][0]}"
                f".json); it never changes a script: report the fix in {OWN_MANIFESTS[agent][0]}.json for the scripter")
    if tool == "Edit":
        if re.match(rf"^{re.escape(root)}/scripts/{TASK_FILE}\.(?:lsp|cs)$", target):
            return None
        return (f"{agent} may Edit only {fwd(SWARM)}/scripts/<file>.lsp|.cs and its own manifests "
                f"(<task-id>.{{{','.join(OWN_MANIFESTS[agent])}}}.json); write a new file with Write instead")
    if re.match(rf"^{re.escape(root)}/scripts/{TASK_FILE}$", target):
        return None
    return (f"{agent} may Write only into {fwd(SWARM)}/scripts/ and its own manifests "
            f"(<project>/manifests/<task-id>.{{{','.join(OWN_MANIFESTS[agent])}}}.json)")


def script_files_main(agent):
    try:
        payload = json.load(sys.stdin)
    except Exception:
        block("could not parse hook input")
    tool = payload.get("tool_name", "")
    if tool not in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        sys.exit(0)
    ti = payload.get("tool_input") or {}
    path = str(ti.get("file_path") or ti.get("notebook_path") or "")
    why = script_file_problem(agent, "Edit" if tool != "Write" else "Write", path)
    if why:
        block(why)
    sys.exit(0)


def lint_problem(path):
    """None if swarm/tools/lsp_lint.py finds no errors in the .lsp about to be loaded (or cannot run), else why."""
    if not path.lower().endswith(".lsp"):
        return None
    try:
        sys.path.insert(0, TOOLS)
        from lsp_lint import lint  # noqa: E402
        errors, _warnings = lint(path)
    except Exception:
        return None  # the linter failing must not stop a run; the other checks still apply
    if errors:
        first = "; ".join(f"{c} line {l}: {m}" for c, l, m in errors[:3])
        return (f"{Path(path).name} fails lsp_lint ({len(errors)} error(s): {first}); send it back to the scripter "
                f"(python {TOOLS}/lsp_lint.py <file> shows all)")
    return None


def acad_text_problem(text, is_library=False):
    """None if the LISP text only edits the drawing; else why it is blocked (save-as/close/quit, unsanctioned
    queued command). The shared library itself wraps vla-SendCommand with a variable, so it is exempt from the
    literal check; scripts must call swl:queue-command with a literal allowed command."""
    bare = strip_lisp_comments(text)
    m = ACAD_DENY.search(bare)
    if m:
        return f"contains '{m.group(0)}'; writers never save-as, close or quit the DWG"
    for cmd in lisp_command_strings(text):
        if cmd != "<dynamic>" and ACAD_DENY_CMD.match(cmd):
            return f"sends the command '{cmd.strip()[:40]}'; writers never save-as, close or quit the DWG"
    if not is_library:
        for cmd, _kind in _send_texts(bare):
            if cmd == "<dynamic>" or not QUEUE_ALLOWED.match(cmd):
                return (f"queues '{cmd[:40]}' with vla-SendCommand/PostCommand; only XREF, PDFATTACH, IMAGE, PUBLISH, "
                        "REGENALL may be queued, as a literal string (use swl:queue-command from the shared library)")
    for cmd in QUEUE_CALL.findall(bare):
        if not QUEUE_ALLOWED.match(cmd):
            return f"swl:queue-command '{cmd[:40]}' is not an allowed queued command (XREF, PDFATTACH, IMAGE, PUBLISH, REGENALL)"
    if not is_library and re.search(r"\(\s*swl:queue-command\s+[^\"\s]", bare, re.I):
        return "swl:queue-command needs a literal command string, so the guard can check it"
    return None


def _send_texts(bare):
    """(text, kind) for each vla-SendCommand / vla-PostCommand in the code (text '<dynamic>' if not a literal)."""
    from guardlib import SEND_CALL, _skip_form
    out = []
    for m in SEND_CALL.finditer(bare):
        j = _skip_form(bare, m.end())
        while j < len(bare) and bare[j].isspace():
            j += 1
        if j < len(bare) and bare[j] == '"':
            k = j + 1
            while k < len(bare) and bare[k] != '"':
                k += 2 if bare[k] == "\\" else 1
            out.append((bare[j + 1:k], "literal"))
        else:
            out.append(("<dynamic>", "dynamic"))
    return out


def ops_main():
    """revit-ops: file operations (sync, save, save-as, relinquish, close, detach, audit, open approved files,
    switch to an open model); no model edits. Holds the same revit.lock as the writer."""
    try:
        payload = json.load(sys.stdin)
    except Exception:
        block("could not parse hook input")
    tool = payload.get("tool_name", "")
    ti = payload.get("tool_input") or {}
    if not tool.startswith("mcp__revit-mcp__"):
        sys.exit(0)
    check_lock("revit")
    if tool != "mcp__revit-mcp__send_code_to_revit":
        block("revit-ops uses send_code_to_revit only (identity checks and file operations)")
    if ti.get("transactionMode") != "none":
        block('revit-ops must use transactionMode "none" (no model edits)')
    code, err = revit_code(ti)
    if err:
        block(err)
    m = OPS_DENY.search(strip_cs(code)) or REFLECTION_DENY.search(strip_cs(code))
    if m:
        block(f"code references '{m.group(0).strip()}'; revit-ops never edits the model (that is revit-writer's job)")
    why = revit_open_problem(code)
    if why:
        block(why)
    if re.search(r"\bSynchronizeWithCentral\b", strip_cs(code)):
        m = run_stops.COMMENT_RE.search(code)
        why = run_stops.sync_problem(m.group(1) if m else "")
        if why:
            block(why)
    sys.exit(0)


# ---- acad-ops (Jeremy, 2026-11-03): AutoCAD file operations only — open approved DWGs, switch the active
# drawing, save in place. No entity edits, no save-as / close / quit / purge. Holds the same acad.lock.
ACAD_OPEN_APPROVALS = LOCKS / "acad_open_approved.txt"
ACAD_OPS_ALLOWED = {
    "system": {"status", "health", "get_backend", "runtime", "init", "execute_lisp"},
    "drawing": {"info", "get_variables", "open", "save"},
}
# execute_lisp: pure query LISP (same deny list as acad_readonly_guard), or exactly one activate-by-name call.
ACAD_ACTIVATE_RE = re.compile(
    r'^\(\s*vla-activate\s+\(\s*vla-item\s+\(\s*vla-get-documents\s+\(\s*vlax-get-acad-object\s*\)\s*\)\s+'
    r'"[^"\\]{1,255}\.dwg"\s*\)\s*\)$', re.IGNORECASE)
# Close (Jeremy D2, 2026-11-09): only when the orchestrator instruction says close, only a SAVED drawing that is not
# the active one, never saving (:vlax-false). Exactly this form, with the drawing name as one literal:
# (if (and (eq (vla-get-Saved (setq d (vla-item (vla-get-documents (vlax-get-acad-object)) "<name>.dwg"))) :vlax-true)
#          (not (equal d (vla-get-ActiveDocument (vlax-get-acad-object)))))
#   (progn (vla-Close d :vlax-false) "CLOSED") "NOT CLOSED")
_DOCS = r'\(\s*vla-get-documents\s+\(\s*vlax-get-acad-object\s*\)\s*\)'
ACAD_CLOSE_RE = re.compile(
    r'^\(\s*if\s+\(\s*and\s+'
    r'\(\s*eq\s+\(\s*vla-get-Saved\s+\(\s*setq\s+([A-Za-z][\w-]{0,30})\s+\(\s*vla-item\s+' + _DOCS +
    r'\s+"[^"\\]{1,255}\.dwg"\s*\)\s*\)\s*\)\s+:vlax-true\s*\)\s+'
    r'\(\s*not\s+\(\s*equal\s+\1\s+\(\s*vla-get-ActiveDocument\s+\(\s*vlax-get-acad-object\s*\)\s*\)\s*\)\s*\)\s*\)\s+'
    r'\(\s*progn\s+\(\s*vla-Close\s+\1\s+:vlax-false\s*\)\s+"[^"\\]{0,80}"\s*\)\s+"[^"\\]{0,80}"\s*\)$',
    re.IGNORECASE)


# Document-level calls the read-only deny list doesn't cover (close / quit / open / activate outside the template).
ACAD_OPS_LISP_DENY = re.compile(
    r"\b(vla-close|vla-quit|vla-open|vla-activate|vla-sendcommand|vla-postcommand|vla-new|vla-wblock|vla-export|"
    r"vl-cmdf|vlax-create-object|vla-import)\b", re.IGNORECASE)


def _norm(p):
    return re.sub(r"/+", "/", str(p).replace("\\", "/")).strip().lower()


def acad_open_problem(path):
    """None if Jeremy approved this DWG (exact path, or a folder entry ending in '/'), else the reason."""
    try:
        lines = ACAD_OPEN_APPROVALS.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        lines = []
    target = _norm(path)
    if not target.endswith(".dwg"):
        return "acad-ops opens .dwg files only"
    for ln in lines:
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        a = _norm(ln)
        if (a.endswith("/") and target.startswith(a) and "/" not in target[len(a):]) or target == a:
            return None
    return ("opening this DWG needs Jeremy's approval; the orchestrator adds the file (or its folder, ending in '/') "
            f"to {ACAD_OPEN_APPROVALS.as_posix()} after he approves it in chat")


def acad_ops_main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        block("could not parse hook input")
    tool = payload.get("tool_name", "")
    ti = payload.get("tool_input") or {}
    prefix = "mcp__autocad-mcp__"
    if not tool.startswith(prefix):
        sys.exit(0)
    check_lock("acad")
    short = tool[len(prefix):]
    op = str(ti.get("operation", "")).strip()
    data = ti.get("data") or {}
    if op not in ACAD_OPS_ALLOWED.get(short, set()):
        block(f"{short}.{op} is not a file operation; acad-ops never edits the drawing (that is acad-writer's job)")
    if short == "drawing" and op == "save" and data.get("path"):
        block("acad-ops saves in place only (drawing save with no path); save-as is not allowed")
    if short == "drawing" and op == "open":
        why = acad_open_problem(data.get("path", ""))
        if why:
            block(why)
    if short == "system" and op == "execute_lisp":
        code = str(data.get("code", "")).strip()
        if not (ACAD_ACTIVATE_RE.match(code) or ACAD_CLOSE_RE.match(code)):
            sys.path.insert(0, str(Path(__file__).parent))
            from acad_readonly_guard import LISP_DENY  # noqa: E402
            m = LISP_DENY.search(code + " ") or ACAD_OPS_LISP_DENY.search(code)
            if m:
                block(f"execute_lisp contains '{m.group(1)}'; acad-ops runs only query LISP, one vla-activate call, "
                      "or (on a close instruction) the exact close form in writer_guard.py ACAD_CLOSE_RE: Saved "
                      "check, not the active drawing, (vla-Close d :vlax-false)")
    sys.exit(0)


if __name__ == "__main__":
    main()
