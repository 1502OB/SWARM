"""precheck_fast.py: deterministic PASS only for clean low-risk tasks, in the exact format writers reuse (temp roots)."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from _util import REPO
import model_index
import precheck_fast
import revit_cs_check as rc
import validate

RUN = "20261211-PCF"
TID = "PCF-R1-T1"
TOOLCHAIN = "a" * 64

CLEAN = '''// PCF-R1-T1 v1
// transactionMode "auto". parameters: ["dryrun"] | ["write"]
string step = "start";
try
{
    bool dry = parameters != null && parameters.Length > 0 && Convert.ToString(parameters[0]) == "dryrun";
    if (document.Title == null) return "NO_GO";
    step = "read";
    var p = document.ProjectInformation.LookupParameter("Project Name");
    if (dry) return "done=0 skipped=0 failed=0\\nwould_edit=1";
    step = "set";
    if (p != null) p.Set("x");
    return "done=1 skipped=0 failed=0";
}
catch (Exception ex) { return "FAILED @" + step + ": " + ex.GetType().Name + ": " + ex.Message + "\\ndone=0 skipped=0 failed=1"; }
'''
EXACT = ('\n    var views = new FilteredElementCollector(document).OfClass(typeof(View)).Cast<View>()'
         '.Where(v => v.Name == "LEVEL 1 PLAN").ToList();\n')
CLEANUP = CLEAN.replace("// PCF-R1-T1 v1", "// PCF-R1-T1 cleanup v1").replace('p.Set("x")', 'p.Set("")')


@contextlib.contextmanager
def _env(task_extra=None, script=CLEAN, cleanup=CLEANUP, expected=True):
    """Temp swarm root with a project manifests folder, scripts and a task; the compiler is faked (no Revit DLLs)."""
    with TemporaryDirectory() as temp:
        root = Path(temp) / "swarm"
        man = root / "26999_T" / "manifests"
        man.mkdir(parents=True)
        (root / "scripts").mkdir()
        task = {"run_id": RUN, "task_id": TID, "app": "revit", "operation": "set-sheet-parameter",
                "target_ids": [111], "change": "Set Project Name on the project information to x",
                "source_requirement_id": "R1", "assigned_agent": "revit-writer"}
        task.update(task_extra or {})
        model_index.save_json(man / f"{TID}.task.json", task)
        if expected:
            model_index.save_json(man / f"{TID}.expected.json", {"task_id": TID, "items": []})
        if script is not None:
            (root / "scripts" / f"{TID}.cs").write_text(script, encoding="utf-8")
            (root / "scripts" / f"{TID}.v2.cs").write_text(script.replace(" v1", " v2"), encoding="utf-8")
        if cleanup is not None:
            (root / "scripts" / f"{TID}.cleanup.cs").write_text(cleanup, encoding="utf-8")
        no_errors = lambda paths, sources=None: {p: {"errors": [], "warnings": []} for p in paths}  # noqa: E731
        with patch.object(model_index, "SWARM", root), patch.object(rc, "toolchain_key", return_value=TOOLCHAIN), \
                patch.object(rc, "compile_all", side_effect=no_errors):
            yield root, man


def _run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = precheck_fast.main([str(a) for a in args])
    return code, out.getvalue().strip()


def test_discover_scripts_picks_newest_versions_and_exact_task_id():
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        for name in ("X-R1-T1.cs", "X-R1-T1.v2.cs", "X-R1-T1.v10.cs", "X-R1-T1.cleanup.cs", "X-R1-T1.v2.cleanup.cs",
                     "X-R1-T10.v99.cs", "X-R1-T1.splice.py", "X-R1-T1.v3.check.json"):
            (folder / name).write_text("x")
        main, clean, other = precheck_fast.discover_scripts("X-R1-T1", folder=folder)
        assert main.name == "X-R1-T1.v10.cs" and clean.name == "X-R1-T1.v2.cleanup.cs" and other == []


def test_clean_low_risk_task_writes_precheck_the_writer_reuses():
    with _env() as (root, man):
        code, text = _run(man / f"{TID}.task.json")
        assert code == 0, text
        out = json.loads(text)
        pre = json.loads((man / f"{TID}.precheck.json").read_text(encoding="utf-8"))
        assert pre["checker"] == "precheck_fast" and pre["status"] == "PASS" and pre["toolchain"] == TOOLCHAIN
        assert [Path(s["path"]).name for s in pre["scripts"]] == [f"{TID}.v2.cs", f"{TID}.cleanup.cs"]
        assert out["scripts"] == [f"{TID}.v2.cs", f"{TID}.cleanup.cs"]
        assert pre["bound"] == rc.bound_for(man / f"{TID}.task.json", man / f"{TID}.expected.json")
        errors = []
        validate.check(pre, validate.load(REPO / "schemas" / "precheck.schema.json"), "$", errors)
        assert errors == [], errors
        # the revit-writer's gate accepts it unchanged
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = rc.main([str(root / "scripts" / f"{TID}.v2.cs"), "--reuse-precheck", str(man / f"{TID}.precheck.json"),
                            "--task-id", TID, "--emit-file"])
        reuse = json.loads(buf.getvalue())
        assert code == 0 and reuse["precheck_reused"] and reuse["precheck_kind"] == "bound"
        assert reuse["expectMarker"] == f"// {TID} v2"
        # never overwritten: exit 2; --replace keeps the old one as .v1
        assert _run(man / f"{TID}.task.json")[0] == 2
        old = (man / f"{TID}.precheck.json").read_bytes()
        code, text = _run(man / f"{TID}.task.json", "--replace")
        assert code == 0 and json.loads(text)["previous_kept"].endswith(f"{TID}.precheck.v1.json")
        assert (man / f"{TID}.precheck.v1.json").read_bytes() == old
        # a later edit of expected.json makes the writer refuse (same rule as a script-checker PASS)
        model_index.save_json(man / f"{TID}.expected.json", {"task_id": TID, "items": [1]})
        with contextlib.redirect_stdout(io.StringIO()):
            assert rc.main([str(root / "scripts" / f"{TID}.v2.cs"), "--reuse-precheck",
                            str(man / f"{TID}.precheck.json"), "--task-id", TID, "--emit-file"]) != 0


def _needs(task_extra=None, **env):
    with _env(task_extra, **env) as (_, man):
        code, text = _run(man / f"{TID}.task.json")
        assert not (man / f"{TID}.precheck.json").exists()
        return code, text


def test_risky_or_unclean_tasks_go_to_script_checker():
    cases = [
        ({"operation": "delete-pipe-chain"}, {}, "not a low-risk class"),
        ({"operation": "set-parameter", "change": "Set Comments, then delete the old tags"}, {}, "delet"),
        ({"operation": "edit-text-note", "change": "edit text on every sheet"}, {}, "every sheet"),
        ({"app": "acad"}, {}, "Revit .cs tasks only"),
        (None, {"script": CLEAN.replace('p.Set("x");', 'p.Set("x"); document.Delete(p.Id);')}, "Delete"),
        (None, {"script": CLEAN.replace("// PCF-R1-T1 v1", "// other id v1")}, "marker"),
        (None, {"script": CLEAN.replace('if (document.Title == null) return "NO_GO";', "")}, "L7-doc-guard"),
        (None, {"script": CLEAN.replace('step = "set";', 'step = "set";' + EXACT)}, "G3-exact-name"),
        (None, {"script": CLEAN.replace('step = "set";', 'step = "set";' + EXACT + "// gotcha-ok: G3 created here\n")},
         "waiver"),
        (None, {"expected": False}, "no expected.json"),
        (None, {"script": None}, "no script"),
    ]
    for extra, env, why in cases:
        code, text = _needs(extra, **env)
        assert code == 3 and text.startswith("needs script-checker:") and why in text, (why, code, text)


def test_history_compile_error_and_check_only():
    with _env() as (_, man):
        (man / f"{TID}.debug.json").write_text("{}")
        code, text = _run(man / f"{TID}.task.json")
        assert code == 3 and "history" in text
    with _env() as (_, man):
        bad = lambda paths, sources=None: {p: {"errors": [{"id": "CS0103", "line": 5, "col": 1,  # noqa: E731
                                                            "live_line": 18, "message": "no x"}], "warnings": []}
                                           for p in paths}
        with patch.object(rc, "compile_all", side_effect=bad):
            code, text = _run(man / f"{TID}.task.json")
        assert code == 3 and "CS0103" in text
        code, text = _run(man / f"{TID}.task.json", "--check-only")
        assert code == 0 and json.loads(text)["written"] is None and not (man / f"{TID}.precheck.json").exists()
    with _env({"operation": "export-sheet", "change": "export sheet P1 to PDF"}, expected=False,
              script=CLEAN.replace('if (p != null) p.Set("x");', ""), cleanup=None) as (_, man):
        code, text = _run(man / f"{TID}.task.json")
        assert code == 0, text
        pre = json.loads((man / f"{TID}.precheck.json").read_text())
        assert pre["dryrun_readonly"] == "not_applicable" and pre["expected_covered"] == "no_expected"


# ------------------------------------------------------------------ --task-id (O96, 2026-12-14)
def test_latest_for_task_picks_highest_version_and_matching_cleanup():
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        for name in ("X-R1-T1.cs", "X-R1-T1.v2.cs", "X-R1-T1.v21.cs", "X-R1-T1.vprobe.cs", "X-R1-T1.cleanup.cs",
                     "X-R1-T1.v2.cleanup.cs", "X-R1-T1.v21.cleanup.cs", "X-R1-T1.v21.cleanup.v2.cs",
                     "X-R1-T1.v30.cleanup.cs"):
            (folder / name).write_text("x")
        pick = precheck_fast.latest_for_task("X-R1-T1", folder=folder)
        assert pick["main"].name == "X-R1-T1.v21.cs" and pick["version"] == (21, "") and pick["other"] == []
        assert pick["cleanup"].name == "X-R1-T1.v21.cleanup.v2.cs" and pick["cleanup_rule"] == "same version"
        (folder / "X-R1-T1.v21.cleanup.cs").unlink()
        (folder / "X-R1-T1.v21.cleanup.v2.cs").unlink()
        pick = precheck_fast.latest_for_task("X-R1-T1", folder=folder)  # v30 cleanup belongs to a later main: not used
        assert pick["cleanup"].name == "X-R1-T1.v2.cleanup.cs" and pick["cleanup_rule"] == "newest earlier version"
        assert precheck_fast.latest_for_task("X-R9-T9", folder=folder)["main"] is None


def _registry(root, man):
    """A temp active-project registry entry for prefix PCF pointing at the temp project (never swarm/manifests)."""
    active = root / "manifests" / "active"
    active.mkdir(parents=True)
    (active / "PCF.json").write_text(json.dumps({"task_prefix": "PCF", "project_number": "26999",
                                                 "project_folder": "swarm/" + man.parent.name,
                                                 "expires_at": 4e9}), encoding="utf-8")
    return patch.dict("os.environ", {"SWARM_MANIFESTS_DIR": str(root / "manifests")})


def test_task_id_finds_task_and_prechecks_highest_version():
    with _env() as (root, man):
        (root / "scripts" / f"{TID}.v7.cs").write_text(CLEAN.replace(" v1", " v7"), encoding="utf-8")
        (root / "scripts" / f"{TID}.vprobe.cs").write_text("// probe\n", encoding="utf-8")
        (root / "scripts" / f"{TID}.v7.cleanup.cs").write_text(CLEANUP, encoding="utf-8")
        decoy = root / "26998_U" / "manifests"  # same task id in another project: only the registry can decide
        decoy.mkdir(parents=True)
        (decoy / f"{TID}.task.json").write_text("{}", encoding="utf-8")
        with _registry(root, man):
            code, text = _run("--task-id", TID, "--check-only")
            chose, last = text.split("\n")
            assert code == 0, text
            assert chose.startswith(f"chose: {TID}.v7.cs (v7) cleanup: {TID}.v7.cleanup.cs (same version) task: ")
            assert chose.endswith(f"{man.as_posix()}/{TID}.task.json"), chose
            assert json.loads(last)["chose"]["version"] == "v7" and not (man / f"{TID}.precheck.json").exists()
            code, text = _run("--task-id", TID)
            pre = json.loads((man / f"{TID}.precheck.json").read_text(encoding="utf-8"))
            assert code == 0 and [Path(s["path"]).name for s in pre["scripts"]] == [f"{TID}.v7.cs", f"{TID}.v7.cleanup.cs"]
            assert pre["bound"] == rc.bound_for(man / f"{TID}.task.json", man / f"{TID}.expected.json")
            assert _run("--task-id", TID)[0] == 2  # never overwritten without --replace
        # --project-folder (absolute, a manifests folder, or "swarm/<name>"), no registry
        for folder in (man.parent, man, "swarm/" + man.parent.name):
            code, text = _run("--task-id", TID, "--project-folder", folder, "--check-only")
            assert code == 0 and text.startswith(f"chose: {TID}.v7.cs (v7)"), (folder, text)


def test_task_id_no_cleanup_lookup_errors_and_cli_guard():
    with _env(cleanup=None) as (root, man):
        (root / "scripts" / f"{TID}.v3.cleanup.cs").write_text(CLEANUP, encoding="utf-8")  # cleanup of a later version
        code, text = _run("--task-id", TID, "--project-folder", man.parent, "--check-only")
        assert code == 0 and "cleanup: none task:" in text, text
        assert json.loads(text.split("\n")[1])["chose"]["cleanup"] is None
        # not found anywhere, and an unrecognised script name
        with patch.dict("os.environ", {"SWARM_MANIFESTS_DIR": str(root / "manifests")}):
            code, text = _run("--task-id", "PCF-R9-T9", "--check-only")
        assert code == 2 and "not found" in text and "pass --project-folder" in text, text
        (root / "scripts" / f"{TID}.A.cs").write_text(CLEAN, encoding="utf-8")
        code, text = _run("--task-id", TID, "--project-folder", man.parent, "--check-only")
        assert code == 3 and "unrecognised script names" in text, text
        # the same task.json in two projects needs --project-folder
        other = root / "26998_U" / "manifests"
        other.mkdir(parents=True)
        (other / f"{TID}.task.json").write_text("{}", encoding="utf-8")
        with patch.dict("os.environ", {"SWARM_MANIFESTS_DIR": str(root / "manifests")}):
            code, text = _run("--task-id", TID, "--check-only")
        assert code == 2 and "several projects" in text, text
        for bad in (["--task-id", TID, "--script", "x.cs"], [], [man / f"{TID}.task.json", "--task-id", TID],
                    [man / f"{TID}.task.json", "--project-folder", "x"]):
            with contextlib.redirect_stderr(io.StringIO()):
                try:
                    _run(*bad)
                    raise AssertionError(f"accepted {bad}")
                except SystemExit as error:
                    assert error.code == 2
