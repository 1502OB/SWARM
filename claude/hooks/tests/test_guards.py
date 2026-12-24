"""Regression tests for the swarm PreToolUse guards (2026-11-06). Run before committing any hook change:

    python ~/.claude/hooks/tests/test_guards.py          (exit 1 if any case fails; also runs from repo claude/hooks)

Each case runs the guard as Claude Code does: `python <guard>.py <args>` with the tool call JSON on stdin.
Exit 2 = blocked, 0 = allowed. Locks are redirected to a temp folder (SWARM_LOCKS_DIR), so nothing real is touched.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HOOKS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOOKS))
from paths import CLAUDE, SWARM, fwd  # noqa: E402  (expected paths computed exactly as the hooks compute them)

SW, CL = fwd(SWARM), fwd(CLAUDE)
SW_BASH = "/" + SW[0].lower() + SW[2:] if SW[1:2] == ":" else SW  # Git-Bash form /c/Users/...
TMP = Path(tempfile.mkdtemp(prefix="guardtest_"))
(TMP / "revit.lock").write_text("T-1 revit-writer", encoding="utf-8")
(TMP / "acad.lock").write_text("T-1 acad-writer", encoding="utf-8")
ENV = dict(os.environ, SWARM_LOCKS_DIR=str(TMP), SWARM_PROJECTS_DIR=str(TMP / "projects"),
           SWARM_BOARD_DIR=str(TMP / "board"))
ALLOW, BLOCK = 0, 2
results = []


def run(guard, args, tool, tool_input, expect, name, env=ENV):
    p = subprocess.run([sys.executable, str(HOOKS / guard), *args], input=json.dumps(
        {"tool_name": tool, "tool_input": tool_input}), capture_output=True, text=True, env=env)
    ok = p.returncode == expect
    results.append((ok, guard, name, p.returncode, p.stderr.strip()[:160]))


def lisp(code):
    return {"operation": "execute_lisp", "data": {"code": code}}


def lsp_file(name, text):
    f = TMP / name
    f.write_text(text, encoding="utf-8")
    return f.as_posix()


A, R = "mcp__autocad-mcp__", "mcp__revit-mcp__"
RO = "acad_readonly_guard.py"
# ---- acad_readonly_guard (scouts, verifier, planner) ----
run(RO, [], A + "system", lisp('(vl-file-size "C:/x.json")'), ALLOW, "vl-file-size is read-only")
run(RO, [], A + "system", lisp('(vl-file-systime "C:/x.json")'), ALLOW, "vl-file-systime is read-only")
run(RO, [], A + "system", lisp('(length (layoutlist)) ; (entmake ...) only in a comment'), ALLOW, "write call in a comment")
run(RO, [], A + "system", lisp('(setvar "CTAB" "P0.03")'), ALLOW, "CTAB switch")
run(RO, [], A + "entity", {"operation": "list"}, ALLOW, "entity list")
run(RO, [], A + "system", lisp('(entmake (list (cons 0 "LINE")))'), BLOCK, "entmake")
run(RO, [], A + "system", lisp('(vl-file-delete "C:/x")'), BLOCK, "vl-file-delete")
run(RO, [], A + "system", lisp('(vla-SendCommand (vla-get-ActiveDocument (vlax-get-acad-object)) "_.ERASE ")'), BLOCK,
    "vla-SendCommand (was missing)")
run(RO, [], A + "system", lisp('(vla-Move obj p1 p2)'), BLOCK, "vla-Move (was missing)")
run(RO, [], A + "system", lisp('(vla-Explode obj)'), BLOCK, "vla-Explode (was missing)")
run(RO, [], A + "drawing", {"operation": "save"}, BLOCK, "drawing.save")
run(RO, [], A + "entity", {"operation": "erase"}, BLOCK, "entity.erase")

# ---- revit_readonly_code_guard (verifier, scouts, planner) ----
RR = "revit_readonly_code_guard.py"
SC = R + "send_code_to_revit"
run(RR, [], SC, {"transactionMode": "none", "code": 'var t = "CLOSE TO WALL"; // Save the result\nreturn t;'}, ALLOW,
    "Close/Save inside a string and a comment")
run(RR, [], SC, {"transactionMode": "none", "code": '/* Audit, Commit */ return doc.Title;'}, ALLOW, "block comment")
run(RR, [], SC, {"transactionMode": "none", "code": 'doc.Save(); return 1;'}, BLOCK, "doc.Save()")
run(RR, [], SC, {"transactionMode": "none", "code": 'using (var t = new Transaction(doc)) {}'}, BLOCK, "Transaction")
run(RR, [], SC, {"transactionMode": "none", "code": 'typeof(Document).GetMethod("Save").Invoke(doc, null);'}, BLOCK,
    "reflection to a hidden Save")
run(RR, [], SC, {"transactionMode": "auto", "code": 'return 1;'}, BLOCK, "transactionMode auto")

# ---- writer_guard revit (revit-writer) ----
WG = "writer_guard.py"
run(WG, ["revit"], SC, {"code": 'TextNote.Create(doc, v.Id, p, "CLOSE TO WALL - SEE AUDIT", tid); // Close enough'},
    ALLOW, "text note text 'CLOSE ... AUDIT' + comment")
run(WG, ["revit"], SC, {"code": 'doc.Save();'}, BLOCK, "revit-writer Save")
run(WG, ["revit"], SC, {"code": 'doc.Close(false);'}, BLOCK, "revit-writer Close")
# 2026-11-10 (24-071): Emit-built IFamilyLoadOptions is the one allowed reflection; everything around it stays blocked.
IFLO = ('var tb = mb.DefineType("O", TypeAttributes.Public, typeof(object), new[] { typeof(IFamilyLoadOptions) });\n'
        'var il = m1.GetILGenerator(); il.Emit(OpCodes.Ldarg_2); il.Emit(OpCodes.Ldc_I4_0); il.Emit(OpCodes.Stind_I1);\n'
        'il.Emit(OpCodes.Ldc_I4_1); il.Emit(OpCodes.Ret);\n'
        'tb.DefineMethodOverride(m1, typeof(IFamilyLoadOptions).GetMethod("OnFamilyFound"));\n'
        'tb.DefineMethodOverride(m2, typeof(Autodesk.Revit.DB.IFamilyLoadOptions).GetMethod( "OnSharedFamilyFound" ));\n'
        'var fam = famDoc.LoadFamily(document, opts);')
run(WG, ["revit"], SC, {"transactionMode": "none", "code": IFLO}, ALLOW, "Emit IFamilyLoadOptions helper (TB reload)")
run(WG, ["revit"], SC, {"code": IFLO + '\nvar s = typeof(Document).GetMethod("Save");'}, BLOCK,
    "helper plus GetMethod(Save) on Document")
run(WG, ["revit"], SC, {"code": 'var m = typeof(IFamilyLoadOptions).GetMethod("Save");'}, BLOCK,
    "IFamilyLoadOptions GetMethod with another name")
run(WG, ["revit"], SC, {"code": 'var m = typeof(Document).GetMethods().First(x => x.Name.Length == 4);'}, BLOCK,
    "GetMethods() lookup")
run(WG, ["revit"], SC, {"code": 'var m = typeof(Document).GetMember("Sa" + "ve");'}, BLOCK, "GetMember lookup")
run(WG, ["revit"], SC, {"code": IFLO + '\nil.Emit(OpCodes.Callvirt, mi);'}, BLOCK, "helper plus an emitted Callvirt")
run(WG, ["revit"], SC, {"code": 'var d = Delegate.CreateDelegate(typeof(Action), document, "Sa" + "ve");'}, BLOCK,
    "CreateDelegate by name")
run(WG, ["revit"], SC, {"code": 'doc.GetType().InvokeMember("Save", f, null, doc, null);'}, BLOCK, "InvokeMember")
run(WG, ["revit"], SC, {"code": 'return 1;'}, BLOCK, "lock not held",
    env=dict(ENV, SWARM_LOCKS_DIR=str(TMP / "nolocks")))
run(WG, ["revit-ops"], SC, {"transactionMode": "none", "code": '// Delete nothing here\nreturn document.Title;'}, ALLOW,
    "revit-ops: 'Delete' only in a comment")
run(WG, ["revit-ops"], SC, {"transactionMode": "none", "code": 'document.Delete(id);'}, BLOCK, "revit-ops Delete")

# ---- writer_guard acad (acad-writer) ----
run(WG, ["acad"], A + "system", lisp('(setq lbl "EXIT")(entmake (list (cons 0 "TEXT") (cons 1 lbl)))'), ALLOW,
    "label text EXIT is not a command")
run(WG, ["acad"], A + "system", lisp('(command "_.-LAYER" "S" "0" "")'), ALLOW, "ordinary command")
run(WG, ["acad"], A + "system", lisp('(swl:queue-command "_.-PDFATTACH \\"C:/a.pdf\\" 1 0,0 1 0 ")'), ALLOW,
    "queued PDFATTACH via the library")
run(WG, ["acad"], A + "system", lisp('(vla-SendCommand (vla-get-ActiveDocument (vlax-get-acad-object)) "_.-XREF A x ")'),
    ALLOW, "raw SendCommand with an allowed literal")
run(WG, ["acad"], A + "system", lisp('(command "_.QSAVE")'), BLOCK, "QSAVE")
run(WG, ["acad"], A + "system", lisp('(command "_.CLOSE" "_Y")'), BLOCK, "CLOSE")
run(WG, ["acad"], A + "system", lisp('(vla-SaveAs doc "C:/x.dwg")'), BLOCK, "vla-SaveAs")
run(WG, ["acad"], A + "system", lisp('(vla-SendCommand doc cmd)'), BLOCK, "SendCommand with a variable")
run(WG, ["acad"], A + "system", lisp('(vla-SendCommand doc "_.ERASE ALL  ")'), BLOCK, "SendCommand ERASE")
run(WG, ["acad"], A + "system", lisp('(swl:queue-command "_.ERASE ALL  ")'), BLOCK, "queue-command ERASE")
run(WG, ["acad"], A + "system", lisp('(swl:queue-command cmd)'), BLOCK, "queue-command with a variable")
f_ok = lsp_file("ok.lsp", '(defun c:T-RUN () (setq s "EXIT") ; (command "_.QSAVE") in a comment\n (princ))')
f_bad = lsp_file("bad.lsp", '(defun c:T-RUN () (command "_.SAVEAS" "" "C:/x.dwg"))')
run(WG, ["acad"], A + "system", lisp(f'(load "{f_ok}")'), ALLOW, "load a script with EXIT label + commented QSAVE")
run(WG, ["acad"], A + "system", lisp(f'(load "{f_bad}")'), BLOCK, "load a script that SAVEAS")
f_unbal = lsp_file("unbal.lsp", '(defun c:T-RUN (/ a)\n (setq a 1)\n')
f_cl = lsp_file("cl.lsp", '(defun c:T-RUN (/ a) (if (fboundp (quote a)) 1))')
run(WG, ["acad"], A + "system", lisp(f'(load "{f_unbal}")'), BLOCK, "load an unbalanced script (lint E1)")
run(WG, ["acad"], A + "system", lisp(f'(load "{f_cl}")'), BLOCK, "load a script with fboundp (lint E2)")
run(WG, ["acad"], A + "drawing", {"operation": "save", "data": {"path": "C:/x.dwg"}}, BLOCK, "save-as via drawing tool")
run(WG, ["acad"], A + "drawing", {"operation": "save"}, ALLOW, "in-place save")

# ---- bash_allowlist_guard scripter profile (2026-11-06) ----
BG = "bash_allowlist_guard.py"
# 2026-12-21 (LESSONS O98): the letter skill in its current (plugins/synced) and older (skills/synced) location
IDS = "676e33ed-0000-4d9f-8b67-7695f8e9bc0d_93d96abd-0000-451b-b27f-57f50d762922"
PC = "plan-check-response-letter"
for _root, _label in ((f"{CL}/plugins/synced/{IDS}/{PC}/skills/{PC}", "plugins"), (f"{CL}/skills/synced/{IDS}/{PC}", "skills")):
    run(BG, ["response-writer"], "Bash", {"command": f'python "{_root}/scripts/build_letter.py" "{SW}/output/in.json" -o "{SW}/output/x.docx"'},
        ALLOW, f"response-writer build_letter under {_label}/synced")
run(BG, ["response-writer"], "Bash", {"command": f'python "{CL}/plugins/synced/{IDS}/{PC}/skills/{PC}/scripts/other.py" a'},
    BLOCK, "response-writer another script in the skill")
run(BG, ["response-writer"], "Bash", {"command": f'python "C:/temp/plugins/synced/{IDS}/{PC}/skills/{PC}/scripts/build_letter.py" a'},
    BLOCK, "response-writer build_letter outside ~/.claude")
run(BG, ["scripter"], "Bash", {"command": f'python {SW}/tools/lsp_lint.py {SW}/scripts/T.lsp'},
    ALLOW, "scripter: lsp_lint")
run(BG, ["scripter"], "Bash", {"command": f'python {SW}/tools/lsp_dryrun.py {SW}/scripts/T.lsp '
                                          f'"{SW}/backups/r/GP2.9-W PLUMBING.dwg" T --run'}, ALLOW,
    "scripter: lsp_dryrun on a backup copy")
run(BG, ["scripter"], "Bash", {"command": f'python {SW}/tools/lsp_lint.py a.lsp && del a.lsp'}, BLOCK,
    "scripter: chained command")
run(BG, ["scripter"], "Bash", {"command": f'python {SW}/tools/file_deliverable.py a b c d'}, BLOCK,
    "scripter: another agent's tool")

# ---- 2026-11-25: completeness agents run their own tools ----
run(BG, ["calc-auditor"], "Bash", {"command": f'python {SW}/tools/calc_check.py {SW}/x/a.checks.json {SW}/x/a.out.json'},
    ALLOW, "calc-auditor: calc_check")
run(BG, ["calc-auditor"], "Bash", {"command": f'python {SW}/tools/set_assemble.py splice a b c'}, BLOCK,
    "calc-auditor: set_assemble")
run(BG, ["set-assembler"], "Bash", {"command": f'python {SW}/tools/set_assemble.py diff a.pdf P1.01 b.pdf 1 out'},
    ALLOW, "set-assembler: diff")
run(BG, ["set-assembler"], "Bash", {"command": f'python {SW}/tools/set_assemble.py splice a.pdf b.pdf P1.01=c.pdf'},
    BLOCK, "set-assembler: splice stays with the orchestrator")

# ---- writer_guard acad-ops ----
run(WG, ["acad-ops"], A + "system", lisp(
    '(vla-activate (vla-item (vla-get-documents (vlax-get-acad-object)) "P003 - PLUMBING (CALCS).dwg"))'), ALLOW,
    "activate a name with parentheses (fix fb765f4)")
run(WG, ["acad-ops"], A + "system", lisp('(vla-Close doc)'), BLOCK, "acad-ops close")
run(WG, ["acad-ops"], A + "entity", {"operation": "erase"}, BLOCK, "acad-ops entity erase")

# ---- 2026-11-09 (plan 2.4): checker tools for scripter / script-debugger, publish + log merge for acad-writer ----
API = f"{CL}/skills/autocad-api/scripts/acad_api_check.py"
LIB = f"{SW}/library/acad/swarm_lib.lsp"
for prof in ("scripter", "script-debugger"):
    run(BG, [prof], "Bash", {"command": f'python {API} --lsp {SW}/scripts/M18-R3-T15.v2.lsp --with {LIB}'}, ALLOW,
        f"{prof}: acad_api_check --lsp --with")
    run(BG, [prof], "Bash", {"command": f'python {SW}/tools/lsp_collide.py {SW}/scripts/M18-R3-T15.v2.lsp {LIB}'}, ALLOW,
        f"{prof}: lsp_collide")
    run(BG, [prof], "Bash", {"command": f'python "{SW_BASH}/tools/lsp_collide.py" {SW_BASH}/scripts/T.lsp'}, ALLOW,
        f"{prof}: lsp_collide, Git-Bash /c/ path")
    run(BG, [prof], "Bash", {"command": f'python {SW}/tools/acad_dsd.py a b c d'}, BLOCK, f"{prof}: acad_dsd is the writer's")
run(BG, ["scripter"], "Bash", {"command": f'python {API} --lsp {SW}/scripts/T.lsp | findstr NOT'}, BLOCK,
    "scripter: api_check piped")
run(BG, ["scripter"], "Bash", {"command": f'python {SW}/../evil/acad_api_check.py --lsp x.lsp'}, BLOCK,
    "scripter: api_check from another folder")
run(BG, ["acad-writer"], "Bash", {"command": f'python {SW}/tools/acad_dsd.py --sheets-file '
                                             f'{SW}/visual/20261109-1100/M18-PUB.sheets.txt "{SW}/visual/20261109-1100/set.pdf" '
                                             f'"{SW}/visual/20261109-1100/set.dsd"'}, ALLOW, "acad-writer: acad_dsd --sheets-file")
run(BG, ["acad-writer"], "Bash", {"command": f'python {SW}/tools/acad_dsd.py "L:/Shared/x/A & B.dwg" P1 a.pdf a.dsd'}, ALLOW,
    "acad-writer: a quoted path with & (LESSONS O32, 2026-11-17; --sheets-file still works)")
run(BG, ["acad-writer"], "Bash", {"command": f'python {SW}/tools/merge_ops.py {SW}/2018-930Mansfield/manifests M18-R3-T15'},
    ALLOW, "acad-writer: merge_ops")
run(BG, ["acad-writer"], "Bash", {"command": f'python {SW}/validate.py {SW}/schemas/write.schema.json x.json'}, ALLOW,
    "acad-writer: validate.py kept")
run(BG, ["acad-writer"], "Bash", {"command": f'python {SW}/tools/lsp_dryrun.py a.lsp b.dwg T --run'}, BLOCK,
    "acad-writer: lsp_dryrun is the scripter's")
run(BG, ["acad-ops"], "Bash", {"command": f'python {SW}/tools/merge_ops.py {SW}/2018-930Mansfield/manifests M18-R3-T15'},
    ALLOW, "acad-ops: merge_ops")
run(BG, ["acad-ops"], "Bash", {"command": f'python {SW}/tools/acad_dsd.py a b c d'}, BLOCK, "acad-ops: acad_dsd")
run(BG, ["swarm-validate"], "Bash", {"command": f'python {SW}/tools/merge_ops.py a'}, BLOCK, "swarm-validate: merge_ops")
run(BG, ["verifier"], "Bash", {"command": f'python {SW}/tools/verify_probe.py {SW}/x/m/T.expected.json --out {SW}/x/m/T.probe.cs'},
    ALLOW, "verifier: verify_probe (2026-12-11)")
run(BG, ["verifier"], "Bash", {"command": f'python {SW}/validate.py a b'}, ALLOW, "verifier: validate")
run(BG, ["verifier"], "Bash", {"command": f'python {SW}/tools/merge_ops.py a'}, BLOCK, "verifier: merge_ops")
run(BG, ["swarm-validate"], "Bash", {"command": f'python {SW}/tools/verify_probe.py a --out b'}, BLOCK,
    "swarm-validate: no verify_probe for writers")

# ---- writer_guard scripter / script-debugger Write|Edit (Jeremy D1, 2026-11-09) ----
MANS = f"{SW}/22-022 Carmel PCH Apartments (Long Beach, CA)/manifests"
run(WG, ["scripter"], "Edit", {"file_path": f"{SW}/scripts/M18-R3-T15.v2.lsp", "old_string": "a", "new_string": "b"},
    ALLOW, "scripter: Edit scripts/X.lsp")
run(WG, ["scripter"], "Edit", {"file_path": f"{SW}/scripts/M18-R3-T15.v2.lsp".replace("/", "\\")}, ALLOW,
    "scripter: Edit scripts\\X.lsp (backslashes)")
run(WG, ["scripter"], "Edit", {"file_path": f"{SW}/build/gen_agents.py"}, BLOCK, "scripter: Edit build/gen_agents.py")
run(WG, ["scripter"], "Edit", {"file_path": f"{SW}/scripts/../build/gen_agents.lsp"}, BLOCK, "scripter: Edit via ..")
run(WG, ["scripter"], "Edit", {"file_path": f"{SW}/scripts/M18-T1.cs"}, ALLOW, "scripter: Edit a .cs (2026-12-11)")
run(WG, ["scripter"], "Edit", {"file_path": f"{SW}/library/revit/scout-doc.cs"}, BLOCK, "scripter: Edit a library .cs")
run(WG, ["script-checker"], "Edit", {"file_path": f"{SW}/scripts/M18-T1.cs"}, BLOCK, "checker: never edits a .cs")
run(WG, ["scripter"], "Edit", {"file_path": f"{SW}/library/acad/swarm_lib.lsp"}, BLOCK, "scripter: Edit the shared library")
run(WG, ["scripter"], "Edit", {"file_path": f"{MANS}/C22-R8-T1.expected.json"}, ALLOW, "scripter: Edit own expected.json")
run(WG, ["scripter"], "Edit", {"file_path": f"{MANS}/C22-R8-T1.write.json"}, BLOCK, "scripter: Edit the writer's write.json")
run(WG, ["scripter"], "Edit", {"file_path": f"{MANS}/C22-R8-T1.debug.json"}, BLOCK, "scripter: Edit the debugger's debug.json")
run(WG, ["scripter"], "Write", {"file_path": f"{SW}/scripts/M18-T1.cleanup.cs", "content": ""}, ALLOW, "scripter: Write a .cs")
run(WG, ["scripter"], "Write", {"file_path": f"{SW}/2018-930Mansfield/manifests/M18-R3-T15.expected.json"}, ALLOW,
    "scripter: Write expected.json")
run(WG, ["scripter"], "Write", {"file_path": f"{SW}/tools/lsp_lint.py"}, BLOCK, "scripter: Write a tool")
run(WG, ["scripter"], "Write", {"file_path": f"{CL}/hooks/writer_guard.py"}, BLOCK, "scripter: Write a hook")
run(WG, ["scripter"], "Read", {"file_path": f"{SW}/build/gen_agents.py"}, ALLOW, "scripter: Read is not judged")
run(WG, ["script-debugger"], "Edit", {"file_path": f"{SW}/scripts/C22-R8-T1.v11.lsp"}, ALLOW, "debugger: Edit scripts/X.lsp")
run(WG, ["script-debugger"], "Write", {"file_path": f"{MANS}/C22-R8-T1.debug.json"}, ALLOW, "debugger: Write debug.json")
run(WG, ["script-debugger"], "Edit", {"file_path": f"{MANS}/C22-R8-T1.verify.json"}, BLOCK, "debugger: Edit verify.json")
run(WG, ["script-debugger"], "Edit", {"file_path": f"{SW}/build/gen_agents.py"}, BLOCK, "debugger: Edit build/gen_agents.py")
# ChatGPT second-opinion log (R100, 2026-11-20)
run(WG, ["script-debugger"], "Write", {"file_path": f"{MANS}/C22-R8-T1.chatgpt.json"}, ALLOW, "debugger: Write chatgpt.json")
run(WG, ["script-debugger"], "Write", {"file_path": f"{MANS}/C22-R8-T1.debug.c2.json"}, ALLOW, "debugger: Write cycle-2 debug.c2.json (R117)")
run(WG, ["scripter"], "Write", {"file_path": f"{MANS}/C22-R8-T1.debug.c2.json"}, BLOCK, "scripter: Write debug.c2.json (debugger only)")
run(WG, ["script-debugger"], "Write", {"file_path": f"{MANS}/C22-R8-T1.debug.cx.json"}, BLOCK, "debugger: debug.cx.json is not a cycle file")
run(WG, ["scripter"], "Write", {"file_path": f"{MANS}/C22-R8-T1.chatgpt.json"}, BLOCK, "scripter: Write chatgpt.json (debugger only)")
run(WG, ["script-checker"], "Write", {"file_path": f"{MANS}/C22-R8-T1.chatgpt.json"}, BLOCK, "script-checker: Write chatgpt.json")

# ---- writer_guard acad-ops close (Jeremy D2, 2026-11-09) ----
CLOSE = ('(if (and (eq (vla-get-Saved (setq d (vla-item (vla-get-documents (vlax-get-acad-object)) '
         '"P003 - PLUMBING (CALCS).dwg"))) :vlax-true) (not (equal d (vla-get-ActiveDocument (vlax-get-acad-object))))) '
         '(progn (vla-Close d :vlax-false) "CLOSED") "NOT CLOSED")')
run(WG, ["acad-ops"], A + "system", lisp(CLOSE), ALLOW, "acad-ops: guarded close (Saved, not active, no save)")
run(WG, ["acad-ops"], A + "system", lisp(CLOSE.replace(":vlax-false)", ":vlax-true)")), BLOCK,
    "acad-ops: close that saves")
run(WG, ["acad-ops"], A + "system", lisp(CLOSE.replace("(vla-Close d", "(vla-Close e")), BLOCK,
    "acad-ops: close of a different variable")
run(WG, ["acad-ops"], A + "system", lisp(CLOSE.replace(":vlax-true)", ":vlax-false)", 1)), BLOCK,
    "acad-ops: close of an UNSAVED drawing")
run(WG, ["acad-ops"], A + "system", lisp('(vla-Close (vla-item (vla-get-documents (vlax-get-acad-object)) "x.dwg") :vlax-false)'),
    BLOCK, "acad-ops: close without the Saved check")
run(WG, ["acad-ops"], A + "system", lisp(CLOSE + '(entdel (entlast))'), BLOCK, "acad-ops: close form plus extra code")
run(WG, ["acad-ops"], A + "system", lisp(CLOSE), BLOCK, "acad-ops: close without the lock",
    env=dict(ENV, SWARM_LOCKS_DIR=str(TMP / "nolocks")))

# ---- 2026-11-11: offline Revit C# check (tools/revit_cs_check.py) and the script-checker agent ----
CSC = f"{SW}/tools/revit_cs_check.py"
for prof in ("scripter", "script-debugger", "script-checker", "revit-writer"):
    run(BG, [prof], "Bash", {"command": f'python {CSC} {SW}/scripts/CB6-R1-T5.v2.cs'}, ALLOW, f"{prof}: revit_cs_check")
run(BG, ["script-checker"], "Bash", {"command": f'python "{SW_BASH}/tools/revit_cs_check.py" '
                                                f'{SW}/scripts/T.cs --json {SW}/23-073_x/manifests/T.precheck.raw.json'},
    ALLOW, "script-checker: revit_cs_check --json, Git-Bash path")
run(BG, ["script-checker"], "Bash", {"command": f'python {CSC} {SW}/scripts/T.cs && del {SW}/scripts/T.cs'}, BLOCK,
    "script-checker: chained command")
run(BG, ["script-checker"], "Bash", {"command": f'python {SW}/tools/lsp_dryrun.py a.lsp b.dwg T'}, BLOCK,
    "script-checker: another agent's tool")
run(BG, ["revit-writer"], "Bash", {"command": f'python {SW}/validate.py {SW}/schemas/write.schema.json x.json'}, ALLOW,
    "revit-writer: validate.py kept")
run(BG, ["swarm-validate"], "Bash", {"command": f'python {CSC} {SW}/scripts/T.cs'}, BLOCK,
    "swarm-validate: no compile check for other writers")
run(WG, ["script-checker"], "Write", {"file_path": f"{SW}/23-073_x/manifests/CB6-R1-T5.precheck.json", "content": "{}"},
    ALLOW, "script-checker: Write its precheck.json")
run(WG, ["script-checker"], "Write", {"file_path": f"{SW}/scripts/CB6-R1-T5.v3.cs", "content": "x"}, BLOCK,
    "script-checker: Write a script")
run(WG, ["script-checker"], "Edit", {"file_path": f"{SW}/scripts/CB6-R1-T5.lsp"}, BLOCK, "script-checker: Edit a .lsp")
run(WG, ["script-checker"], "Write", {"file_path": f"{SW}/23-073_x/manifests/CB6-R1-T5.expected.json"}, BLOCK,
    "script-checker: Write the scripter's expected.json")

# ---- 2026-11-25: excel-writer xl_ole.ps1 modes (LESSONS X4 rowfmt, X6 deleterow) ----
XG = "excel_bash_guard.py"
XL = f"powershell -NoProfile -ExecutionPolicy Bypass -File {SW}/tools/xl_ole.ps1"
run(XG, [], "Bash", {"command": f'{XL} deleterow "{SW}/m/T.xl_del.json" "{SW}/m/T.xl_del_out.json"'}, ALLOW,
    "excel: deleterow (X6)")
run(XG, [], "Bash", {"command": f'{XL} rowfmt "{SW}/m/T.xl_rowfmt.json" "{SW}/m/T.out.json"'}, ALLOW, "excel: rowfmt (X4)")
run(XG, [], "Bash", {"command": f'{XL} deleterow "{SW}/m/T.json" "{SW}/m/o.json"; calc'}, BLOCK,
    "excel: deleterow chained with ';'")
run(XG, [], "Bash", {"command": f'{XL} droprows "{SW}/m/T.json"'}, BLOCK, "excel: unknown mode")

# ---- 2026-11-17: '&' inside a quoted path (LESSONS O32) and home-folder junction aliases (LESSONS O33) ----
VC = f"{SW}/tools/visual_crop.py"
run(BG, ["visual-verifier"], "Bash", {"command": f'python {VC} "{SW}/23-073_Blocks_6&7/out/P1.pdf" 1 0,0,1,1 T3'},
    ALLOW, "visual-verifier: quoted path with '&'")
run(BG, ["visual-verifier"], "Bash", {"command": f'python {VC} {SW}/23-073_Blocks_6&7/out/P1.pdf 1 0,0,1,1 T3'},
    BLOCK, "visual-verifier: unquoted '&' (background job)")
run(BG, ["visual-verifier"], "Bash", {"command": f'python {VC} "a.pdf" 1 0,0,1,1 T3 & calc'}, BLOCK,
    "visual-verifier: trailing '& calc'")
from paths import HOME, HOME_ALIASES  # noqa: E402
if HOME_ALIASES:
    ALIAS_SW = SW.replace(fwd(HOME), fwd(HOME_ALIASES[0]), 1)
    run(BG, ["visual-verifier"], "Bash", {"command": f'python {ALIAS_SW}/tools/visual_crop.py a.pdf 1 0,0,1,1 T3'},
        ALLOW, "visual-verifier: swarm path through the home junction alias")
    run(WG, ["script-checker"], "Write", {"file_path": f"{ALIAS_SW}/23-073_x/manifests/T.precheck.json", "content": "{}"},
        ALLOW, "script-checker: Write precheck.json through the home junction alias")
run(BG, ["visual-verifier"], "Bash", {"command": 'python C:/Users/Someone/swarm/tools/visual_crop.py a.pdf 1 0,0,1,1 T3'},
    BLOCK, "visual-verifier: another user's swarm copy")

# ---- send_code_to_revit codeFile (R70/R72, 2026-11-25): the file's text is judged exactly like inline code.
import shutil  # noqa: E402
CF = SWARM / "scratch" / "guardtest_codefile"
CF.mkdir(parents=True, exist_ok=True)
cf_ok = CF / "T-ok.cs"
cf_ok.write_text('var n = new FilteredElementCollector(document).GetElementCount(); return "n=" + n;', encoding="utf-8")
cf_save = CF / "T-save.cs"
cf_save.write_text("document.Save(); return 1;", encoding="utf-8")
cf_tx = CF / "T-tx.cs"
cf_tx.write_text('using (var t = new Transaction(document, "x")) { t.Start(); t.Commit(); } return 1;', encoding="utf-8")
cf_txt = CF / "T-ok.txt"
cf_txt.write_text("return 1;", encoding="utf-8")
outside = Path(tempfile.gettempdir()) / "guardtest_outside.cs"
outside.write_text("return 1;", encoding="utf-8")
RG = "revit_readonly_code_guard.py"
run(WG, ["revit"], SC, {"codeFile": fwd(cf_ok)}, ALLOW, "writer: codeFile under swarm")
run(WG, ["revit"], SC, {"codeFile": str(cf_ok)}, ALLOW, "writer: codeFile with backslashes")
run(WG, ["revit"], SC, {"codeFile": fwd(cf_save)}, BLOCK, "writer: codeFile that calls Save")
run(WG, ["revit"], SC, {"codeFile": fwd(cf_ok), "code": "return 1;"}, BLOCK, "writer: code and codeFile together")
run(WG, ["revit"], SC, {"codeFile": fwd(cf_txt)}, BLOCK, "writer: codeFile not .cs")
run(WG, ["revit"], SC, {"codeFile": fwd(outside)}, BLOCK, "writer: codeFile outside swarm")
run(WG, ["revit"], SC, {"codeFile": "scratch/guardtest_codefile/T-ok.cs"}, BLOCK, "writer: relative codeFile")
run(WG, ["revit"], SC, {"codeFile": fwd(CF / "missing.cs")}, BLOCK, "writer: missing codeFile")
cf_del = CF / "T-del.cs"
cf_del.write_text("document.Delete(id); return 1;", encoding="utf-8")
run(WG, ["revit-ops"], SC, {"codeFile": fwd(cf_del), "transactionMode": "none"}, BLOCK, "revit-ops: codeFile that Deletes")
run(RG, [], SC, {"codeFile": fwd(cf_ok), "transactionMode": "none"}, ALLOW, "read-only: codeFile query")
run(RG, [], SC, {"codeFile": fwd(cf_tx), "transactionMode": "none"}, BLOCK, "read-only: codeFile with a Transaction")
run("orchestrator_guard.py", [], SC, {"codeFile": fwd(cf_ok), "transactionMode": "none"}, BLOCK,
    "orchestrator: codeFile is never the sync template")
shutil.rmtree(CF, ignore_errors=True)
outside.unlink(missing_ok=True)

# ---- project_app_guard: active-project registry, several projects at once (2026-12-11) ----
import time  # noqa: E402

PM = TMP / "pm"
(PM / "active").mkdir(parents=True)
PENV = dict(ENV, SWARM_MANIFESTS_DIR=str(PM))
PG = "project_app_guard.py"


def pjson(path, data):
    Path(path).write_text(json.dumps(data), encoding="utf-8")


run(PG, [], R + "get_project_info", {}, ALLOW, "no registry and no project.json: allow (old runs)", env=PENV)
pjson(PM / "project.json", {"project_number": "26034", "task_prefix": "KRD", "apps": ["autocad"], "run_id": "x"})
run(PG, [], R + "get_project_info", {}, BLOCK, "legacy project.json autocad only: revit blocked", env=PENV)
run(PG, [], A + "system", {}, ALLOW, "legacy project.json autocad only: autocad allowed", env=PENV)
pjson(PM / "active" / "B17.json", {"project_number": "24-024", "task_prefix": "B17", "apps": ["revit"],
                                   "run_id": "20261210-B17", "expires_at": time.time() + 3600})
run(PG, [], R + "get_project_info", {}, ALLOW, "registry: revit project active next to an autocad one", env=PENV)
run(PG, [], A + "system", {}, ALLOW, "registry: autocad still allowed for the other project", env=PENV)
pjson(PM / "active" / "B17.json", {"project_number": "24-024", "task_prefix": "B17", "apps": ["revit"],
                                   "run_id": "20261210-B17", "expires_at": time.time() - 60})
run(PG, [], R + "get_project_info", {}, BLOCK, "registry: expired entry no longer counts", env=PENV)
(PM / "project.json").unlink()
pjson(PM / "active" / "B17.json", {"project_number": "24-024", "task_prefix": "B17", "apps": ["revit"],
                                   "run_id": "20261210-B17", "expires_at": time.time() + 3600})
run(PG, [], A + "system", {}, BLOCK, "registry only revit: autocad blocked", env=PENV)
(PM / "project.json").write_text("{not json", encoding="utf-8")
run(PG, [], R + "get_project_info", {}, BLOCK, "invalid legacy project.json blocks", env=PENV)
shutil.rmtree(PM, ignore_errors=True)

# ---- 2026-12-23 hard stops (run_stops.py): version stop, review gate, sync stop, review seats, board lookup
import run_stops  # noqa: E402
ST = Path(tempfile.mkdtemp(prefix="guardstops_"))
(ST / "locks").mkdir()
for app in ("revit", "acad"):
    (ST / "locks" / f"{app}.lock").write_text("ZZT-A-T1", encoding="utf-8")
SMAN = ST / "projects" / "26999_T" / "manifests"
SMAN.mkdir(parents=True)
SENV = dict(os.environ, SWARM_LOCKS_DIR=str(ST / "locks"), SWARM_PROJECTS_DIR=str(ST / "projects"), SWARM_HOME=str(SWARM))
WG, SEND = "writer_guard.py", R + "send_code_to_revit"


def cs(version, body, task="ZZT-A-T1"):
    return f"// {task} v{version}\nvar t = new Transaction(document, \"x\");\n{body}\nreturn \"done=1\";"


def send(code, *params):
    return {"code": code, "transactionMode": "none", "parameters": list(params)}


for n in (1, 2, 3):
    run(WG, ["revit"], SEND, send(cs(n, f"p.Set({n});"), "dryrun"), ALLOW, f"version stop: version {n} runs", env=SENV)
run(WG, ["revit"], SEND, send(cs(3, "p.Set(3);"), "write"), ALLOW, "version stop: the same version again", env=SENV)
run(WG, ["revit"], SEND, send(cs(4, "p.Set(4);"), "dryrun"), BLOCK, "version stop: a 4th version is held", env=SENV)
run(WG, ["revit"], SEND, send(cs(1, "p.Set(5);"), "dryrun"), BLOCK, "version stop: 4th version under an old marker", env=SENV)
run(WG, ["revit"], SEND, send("// ZZT-A-T1 cleanup v1\nvar t = new Transaction(document);", "write"), ALLOW,
    "version stop: the cleanup script still runs", env=SENV)
run(WG, ["revit"], SEND, send("// ZZT-A-T1 v9\nreturn document.Title;"), ALLOW, "version stop: a read-only probe runs", env=SENV)
(ST / "locks" / "version_approved.txt").write_text("ZZT-A-T1 4  # Jeremy: ok\n", encoding="utf-8")
run(WG, ["revit"], SEND, send(cs(4, "p.Set(4);"), "dryrun"), ALLOW, "version stop: Jeremy approved a 4th", env=SENV)
RISK = cs(1, "document.Delete(id);", "ZZT-R-T1")
run(WG, ["revit"], SEND, send(RISK, "dryrun", "r1"), ALLOW, "review gate: a dry run is not held", env=SENV)
run(WG, ["revit"], SEND, send(RISK, "write", "r1"), BLOCK, "review gate: real run without reviews", env=SENV)
for seat in run_stops.SEATS:
    (SMAN / f"ZZT-R-T1.{seat}.json").write_text(json.dumps(
        {"verdict": "RUN", "findings": [], "sha256": run_stops.fingerprint("", RISK)}), encoding="utf-8")
run(WG, ["revit"], SEND, send(RISK, "write", "r1"), ALLOW, "review gate: both reviews cover these bytes", env=SENV)
run(WG, ["revit"], SEND, send(RISK + " ", "write", "r1"), BLOCK, "review gate: edited after the reviews", env=SENV)
SLSP = SWARM / "scripts" / "ZZTEST-A-T1.lsp"
try:
    for n in (1, 2, 3, 4):
        SLSP.write_text(f"(defun c:ZZTEST-A-T1-RUN () (princ {n}) (princ))\n", encoding="utf-8")
        run(WG, ["acad"], A + "system", lisp(f'(load "{fwd(SLSP)}")'), ALLOW if n < 4 else BLOCK,
            f"version stop: AutoCAD script version {n}", env=SENV)
finally:
    SLSP.unlink(missing_ok=True)
from orchestrator_guard import SYNC_TEMPLATE  # noqa: E402
SYNC_CODE = SYNC_TEMPLATE.replace("<COMMENT>", "ZZT SYNC A (Claude)")
OGS = "orchestrator_guard.py"
(SMAN / "ZZT-A-T1.write.json").write_text('{"status": "success"}', encoding="utf-8")
run(OGS, [], SEND, {"code": SYNC_CODE, "transactionMode": "none"}, BLOCK, "sync stop: an unverified write", env=SENV)
run(WG, ["revit-ops"], SEND, {"code": SYNC_CODE, "transactionMode": "none"}, BLOCK, "sync stop: revit-ops too", env=SENV)
(SMAN / "ZZT-A-T1.verify.json").write_text('{"status": "PASS"}', encoding="utf-8")
os.utime(SMAN / "ZZT-A-T1.verify.json", (time.time() + 5,) * 2)
run(OGS, [], SEND, {"code": SYNC_CODE, "transactionMode": "none"}, ALLOW, "sync stop: verified", env=SENV)
MANF = f"{SW}/26999_T/manifests/ZZT-A-T1"
for seat in run_stops.SEATS:
    run(WG, [seat], "Write", {"file_path": f"{MANF}.{seat}.json"}, ALLOW, f"{seat} writes its review")
    run(WG, [seat], "Write", {"file_path": f"{MANF}.precheck.json"}, BLOCK, f"{seat} may not write a precheck")
    run(WG, [seat], "Edit", {"file_path": f"{SW}/scripts/ZZT-A-T1.cs"}, BLOCK, f"{seat} may not edit a script")
run(WG, ["script-debugger"], "Write", {"file_path": f"{MANF}.facts.json"}, ALLOW, "debugger posts facts")
BA = "bash_allowlist_guard.py"
run(BA, ["scripter"], "Bash", {"command": f'python {SW}/tools/board.py for "{MANF}.task.json"'}, ALLOW, "scripter reads the board")
run(BA, ["scripter"], "Bash", {"command": f"python {SW}/tools/board.py retire x --why y"}, BLOCK, "scripter may not retire facts")
run(BA, ["reviewer"], "Bash", {"command": f"python {SW}/tools/review_gate.py finish a.json b.cs"}, ALLOW, "reviewer stamps")
run(BA, ["reviewer"], "Bash", {"command": f"python {SW}/tools/review_gate.py resolve a.json --finding 1 --by jeremy --evidence x"},
    BLOCK, "reviewer may not resolve findings")
run(BA, ["revit-writer"], "Bash", {"command": f"python {SW}/tools/stops.py approve-version X-T1 --words ok"}, BLOCK,
    "writer may not approve its own next version")
p = subprocess.run([sys.executable, str(HOOKS / "board_hook.py")], input=json.dumps(
    {"tool_name": "Write", "tool_input": {"file_path": f"{fwd(SMAN)}/ZZT-A-T1.write.json"}}), capture_output=True,
    text=True, env=ENV)
results.append((p.returncode == 0 and not p.stdout.strip(), "board_hook.py", "ignores other manifests", p.returncode, p.stderr[:160]))
(SMAN / "ZZT-A-T1.facts.json").write_text(json.dumps({"task_id": "ZZT-A-T1", "facts": [
    {"app": "revit", "fact": "Test fact about GetLinkOverrides keys.", "do": "Use the link type id.", "by": "probe",
     "tags": ["GetLinkOverrides"]}]}), encoding="utf-8")
p = subprocess.run([sys.executable, str(HOOKS / "board_hook.py")], input=json.dumps(
    {"tool_name": "Write", "tool_input": {"file_path": f"{fwd(SMAN)}/ZZT-A-T1.facts.json"}}), capture_output=True,
    text=True, env=ENV)
results.append(("posted" in p.stdout and len(list((TMP / "board" / "tool").glob("*.json"))) == 1, "board_hook.py",
                "posts a facts.json", p.returncode, (p.stdout + p.stderr)[:160]))
shutil.rmtree(ST, ignore_errors=True)

failed = [r for r in results if not r[0]]
for ok, guard, name, code, err in results:
    print(f"{'PASS' if ok else 'FAIL'}  {guard:30} {name}" + ("" if ok else f"  (exit {code}: {err})"))
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
