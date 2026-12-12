"""run_queue.py next: finish + start-all + check_task gate + briefs; agent/kind inference; brief.py (temp roots only)."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from _util import TOOLS  # noqa: F401  (sys.path)
import brief
import check_task
import model_index
import run_queue

RUN = "20261211-NXT"
DOC = "C:/A.rvt"


def _rq(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = run_queue.main([str(a) for a in args])
        except SystemExit as exc:
            code = exc.code
    text = out.getvalue().strip()
    return code, (json.loads(text) if text else None), err.getvalue()


@contextlib.contextmanager
def _root():
    with TemporaryDirectory() as temp:
        root = Path(temp) / "swarm"
        (root / "manifests").mkdir(parents=True)
        (root / "scripts").mkdir()
        with patch.object(model_index, "SWARM", root), patch.object(run_queue, "SWARM", root), \
                patch.object(check_task, "SWARM", root), patch.object(run_queue.projects, "SWARM", root):
            yield root


def _setup(root, stages):
    name = "26999_Test"
    man = root / name / "manifests"
    man.mkdir(parents=True)
    model_index.save_json(root / "manifests/project.json", {
        "project_number": "26999", "project_folder": f"swarm/{name}", "task_prefix": "NXT", "apps": ["revit"],
        "revit_document_id": DOC, "acad_document_id": None, "run_id": RUN})
    plan = root / "plan.json"
    model_index.save_json(plan, {"run_id": RUN, "stages": stages})
    queue = man / f"{RUN}.queue.json"
    code, out, err = _rq([queue, "init", plan])
    assert code == 0, err
    return queue, man


def _task(man, task_id, targets=(111,), scopes=("sheets:P1",), **extra):
    data = {"run_id": RUN, "task_id": task_id, "app": "revit", "operation": "set-sheet-parameter",
            "target_ids": list(targets), "change": "set X", "source_requirement_id": "R1",
            "assigned_agent": "revit-writer", "lookup_scopes": list(scopes), **extra}
    model_index.save_json(man / f"{task_id}.task.json", data)


def _index(entries=(111,)):
    model_index.merge_index("revit", DOC, RUN, {"run_id": RUN, "app": "revit", "document_id": DOC,
                                                "index_scopes": {"sheets:P1": {"complete": True,
                                                                               "entries": list(entries)}}})


def test_agent_and_kind_inference():
    queue = {"run_id": RUN, "project": {"revit_document_id": DOC}, "stages": {}}
    cases = {"script-T1": ("offline", "scripter-revit"), "precheck-T1": ("offline", "script-checker"),
             "dryrun-T1": ("revit", "revit-writer"), "dw-T1": ("revit", "revit-writer"),
             "write-T1": ("acad", "acad-writer"), "export-T1": ("revit", "revit-writer"),
             "verify-T1": ("revit", "verifier"), "visual-T1": ("offline", "visual-verifier"),
             "scout-S1": ("acad", "acad-scout"), "snapshot": ("revit", "snapshot-taker"),
             "syncA-pilot": ("revit", "orchestrator"), "sync-B": ("revit", "orchestrator"),
             "debug-T1": ("offline", "script-debugger"), "gate": ("human", "human"),
             "tracker-x": ("tracker", "orchestrator")}
    with TemporaryDirectory() as temp, patch.object(run_queue, "SWARM", Path(temp)):
        for name, (lane, agent) in cases.items():
            stage = {"task": "NXT-R1-T1", "lane": lane}
            assert run_queue.stage_agent(queue, name, stage) == agent, name
        assert run_queue.stage_agent(queue, "write-T1", {"task": "x", "lane": "revit", "agent": "excel-writer"}) == \
            "excel-writer"
        assert run_queue.stage_kind("dw-T1", {}) == "dryrun+write"
        assert run_queue.stage_kind("T1-go", {"kind": "dryrun+write"}) == "dryrun+write"
        assert run_queue.stage_kind("dryrun-T1", {}) == "dryrun" and run_queue.stage_kind("scout-S1", {}) is None
        # acad task found by script extension: precheck is the orchestrator's lint, scripter is scripter-acad
        (Path(temp) / "scripts").mkdir()
        (Path(temp) / "scripts" / "NXT-R2-T1.v2.lsp").write_text("x")
        stage = {"task": "NXT-R2-T1", "lane": "offline"}
        assert run_queue.stage_agent(queue, "script-R2", stage) == "scripter-acad"
        assert run_queue.stage_agent(queue, "precheck-R2", stage) == "orchestrator"


def test_plan_agent_kind_fields_validate_and_survive_add():
    plan = {"run_id": RUN, "stages": [{"id": "go-T1", "task": "T1", "lane": "revit", "kind": "dryrun+write",
                                       "agent": "revit-writer"}]}
    queue = run_queue.new_queue(plan, 0)
    assert queue["stages"]["go-T1"]["kind"] == "dryrun+write" and queue["stages"]["go-T1"]["agent"] == "revit-writer"
    try:
        run_queue.new_queue({"run_id": RUN, "stages": [{"id": "a", "task": "T1", "lane": "revit", "kind": ""}]}, 0)
        raise AssertionError("empty kind accepted")
    except ValueError:
        pass
    with _root() as root:
        queue_path, _ = _setup(root, [{"id": "dw-T1", "task": "NXT-R1-T1", "lane": "revit", "agent": "revit-writer"}])
        extra = root / "extra.json"
        model_index.save_json(extra, {"run_id": RUN, "stages": [{"id": "verify-T1", "task": "NXT-R1-T1",
                                                                  "lane": "revit", "after": ["dw-T1"]}]})
        assert _rq([queue_path, "add", extra])[0] == 0
        assert model_index.load_json(queue_path)["stages"]["dw-T1"]["agent"] == "revit-writer"


def test_next_starts_one_per_bridge_lane_checks_and_writes_briefs():
    with _root() as root:
        queue_path, man = _setup(root, [
            {"id": "scout-S1", "task": "NXT-R1-T1", "lane": "revit"},
            {"id": "script-T1", "task": "NXT-R1-T1", "lane": "offline"},
            {"id": "script-T2", "task": "NXT-R1-T2", "lane": "offline"},
            {"id": "dryrun-T2", "task": "NXT-R1-T2", "lane": "revit", "after": ["scout-S1", "script-T2"]},
            {"id": "dw-T1", "task": "NXT-R1-T1", "lane": "revit", "after": ["scout-S1", "script-T1"]},
            {"id": "approve", "task": "NXT-R1-T2", "lane": "human"}])
        _task(man, "NXT-R1-T1", operation="set-sheet-parameter")
        _task(man, "NXT-R1-T2", targets=(999,))  # not in the index -> check_task exit 3
        (root / "scripts" / "NXT-R1-T1.v2.cs").write_text('// NXT-R1-T1 v2\n// params: ["dryrun"] | ["write"]\n')
        code, out, err = _rq([queue_path, "next"])
        assert code == 0, err
        started = {row["stage"]: row for row in out["started"]}
        assert set(started) == {"scout-S1", "script-T1", "script-T2"}  # one revit stage; offline unlimited
        assert started["scout-S1"]["agent"] == "revit-scout" and started["script-T1"]["agent"] == "scripter-revit"
        assert out["human"] == [{"stage": "approve", "task": "NXT-R1-T2"}]
        assert out["finished"] is None and out["blocked"] == [] and out["waiting_on"] == []
        brief_file = Path(started["scout-S1"]["brief"])
        assert brief_file == man / "briefs" / "scout-S1.1.md" and brief_file.is_file()
        text = brief_file.read_text()
        assert RUN in text and "NXT-R1-T1" in text and "task_prefix NXT" in text and "{{" not in text
        assert "NXT-R1-T1.task.json" in text and "NXT-R1-T1.v2.cs" in text
        # second call: finish the scout with a merge, then the writer stages are checked
        scout = man / "NXT-R1-T1.scout.json"
        model_index.save_json(scout, {"run_id": RUN, "app": "revit", "document_id": DOC,
                                      "index_scopes": {"sheets:P1": {"complete": False, "entries": [111]}}})
        _rq([queue_path, "next", "--finish", "script-T1", "pass", "--no-briefs"])
        _rq([queue_path, "next", "--finish", "script-T2", "pass"])
        code, out, err = _rq([queue_path, "next", "--finish", "scout-S1", "pass", "--scout", scout])
        assert code == 0, err
        assert out["finished"]["id"] == "scout-S1" and out["finished"]["index"]["merged"] == ["sheets:p1"]
        assert [row["stage"] for row in out["started"]] == ["dw-T1"]
        row = out["started"][0]
        assert row["check"] == "ok" and row["kind"] == "dryrun+write" and row["agent"] == "revit-writer"
        # dryrun-T2 is first on the revit lane but check_task needs a scout: it stays ready, dw-T1 takes the lane
        assert [b["stage"] for b in out["blocked"]] == ["dryrun-T2"] and "exit 3" in out["blocked"][0]["reason"]
        writer_brief = Path(row["brief"]).read_text()
        assert "mode: dryrun+write" in writer_brief and "ONLY if every GO condition holds" in writer_brief
        assert '"operation": "set-sheet-parameter"' in writer_brief
        assert '// params: ["dryrun"] | ["write"]' in writer_brief  # O72: line 2 verbatim
        assert "sheets:p1 complete=false: [111]" in writer_brief and "pre_warnings: unknown" in writer_brief
        assert {w["stage"] for w in out["waiting_on"]} == {"approve"}
        queue = model_index.load_json(queue_path)
        assert queue["stages"]["dryrun-T2"]["status"] == "pending" and queue["stages"]["dw-T1"]["status"] == "running"
        # the existing commands still work unchanged on the same queue (revit lane busy with dw-T1)
        assert _rq([queue_path, "ready"])[1] == {"run_id": RUN, "ready": []}


def test_next_pre_warnings_retry_debug_and_max():
    with _root() as root:
        queue_path, man = _setup(root, [
            {"id": "write-T1", "task": "NXT-R1-T1", "lane": "revit"},
            {"id": "write-T2", "task": "NXT-R1-T2", "lane": "revit", "after": ["write-T1"]},
            {"id": "script-A", "task": "NXT-R1-T3", "lane": "offline"},
            {"id": "script-B", "task": "NXT-R1-T4", "lane": "offline"}])
        _index()
        _task(man, "NXT-R1-T1")
        _task(man, "NXT-R1-T2", live_reresolve=True)
        code, out, _ = _rq([queue_path, "next", "--max", "1"])
        assert code == 0 and [r["stage"] for r in out["started"]] == ["write-T1"]
        model_index.save_json(man / "NXT-R1-T1.write.json", {"run_id": RUN, "task_id": "NXT-R1-T1",
                                                              "status": "success", "post_warnings": 276})
        code, out, _ = _rq([queue_path, "next", "--finish", "write-T1", "pass", "--invalidate", "sheets:P1"])
        assert out["finished"]["index"]["reason"] == "write"
        row = next(r for r in out["started"] if r["stage"] == "write-T2")
        assert row["check"].startswith("warn:") and "writer re-resolves" in row["check"]  # live_reresolve task
        assert {r["stage"] for r in out["started"]} == {"write-T2", "script-A", "script-B"}
        text = Path(row["brief"]).read_text()
        assert "pre_warnings: 276 from NXT-R1-T1.write.json" in text and "mode: write" in text


def test_next_retry_brief_lists_prior_files_and_fail_finish_validates():
    with _root() as root:
        queue_path, man = _setup(root, [{"id": "write-T1", "task": "NXT-R1-T1", "lane": "revit"}])
        _index()
        _task(man, "NXT-R1-T1", live_reresolve=True)
        _rq([queue_path, "next"])
        assert _rq([queue_path, "next", "--finish", "write-T1", "maybe"])[0] == 2
        assert _rq([queue_path, "next", "--invalidate-all"])[0] == 2  # index work needs --finish
        assert _rq([queue_path, "next", "--finish", "nope", "pass"])[0] == 2
        code, out, _ = _rq([queue_path, "next", "--finish", "write-T1", "fail"])
        assert code == 0 and out["finished"]["status"] == "fail" and out["started"] == []
        _rq([queue_path, "fail-cycle", "NXT-R1-T1", "--cause", "NO_GO count mismatch"])
        model_index.save_json(man / "NXT-R1-T1.debug.json", {"cycle": 1})
        _rq([queue_path, "retry", "write-T1"])
        code, out, _ = _rq([queue_path, "next"])
        text = Path(out["started"][0]["brief"]).read_text()
        assert out["started"][0]["brief"].endswith("write-T1.2.md")
        assert "RETRY: attempt 2, debug failures 1, last cause: NO_GO count mismatch" in text
        assert "NXT-R1-T1.debug.json" in text


def test_next_pointer_refusal_changes_nothing():
    with _root() as root:
        queue_path, man = _setup(root, [{"id": "script-T1", "task": "NXT-R1-T1", "lane": "offline"}])
        (root / "manifests/active/NXT.json").unlink()
        (man / "project.json").unlink()
        before = queue_path.read_bytes()
        code, _, err = _rq([queue_path, "next"])
        assert code == 2 and "no project copy" in err and queue_path.read_bytes() == before


def test_next_fast_precheck_auto_passes_and_cascades():
    with _root() as root:
        queue_path, man = _setup(root, [
            {"id": "precheck-T1", "task": "NXT-R1-T1", "lane": "offline"},
            {"id": "precheck-T2", "task": "NXT-R1-T2", "lane": "offline"},
            {"id": "dryrun-T1", "task": "NXT-R1-T1", "lane": "revit", "after": ["precheck-T1"]}])
        _index()
        _task(man, "NXT-R1-T1")
        _task(man, "NXT-R1-T2")
        import precheck_fast

        def fake(path, *a, **k):
            if "T1" in Path(path).name:
                return 0, {"status": "PASS", "written": str(man / "NXT-R1-T1.precheck.json")}
            return 3, {"status": "NEEDS_CHECKER", "reason": "needs script-checker: operation 'delete-x'"}

        with patch.object(precheck_fast, "run", side_effect=fake):
            code, out, err = _rq([queue_path, "next", "--fast-precheck"])
        assert code == 0, err
        assert [a["stage"] for a in out["auto_passed"]] == ["precheck-T1"]
        started = {r["stage"]: r for r in out["started"]}
        assert set(started) == {"precheck-T2", "dryrun-T1"}  # the dependent writer starts in the same call
        assert "needs script-checker" in started["precheck-T2"]["fast_precheck"]
        stage = model_index.load_json(queue_path)["stages"]["precheck-T1"]
        assert stage["status"] == "pass" and stage["attempts"][-1]["auto"] == "precheck_fast"


def test_brief_cli_prints_and_has_templates_for_every_agent():
    for agent in ("revit-writer", "acad-writer", "verifier", "visual-verifier", "revit-scout", "acad-scout",
                  "scripter-revit", "scripter-acad", "script-checker", "script-debugger", "snapshot-taker"):
        text = (brief.TEMPLATES / f"{agent}.md").read_text(encoding="utf-8")
        assert "{{facts}}" in text and "{{run_id}}" in text and len(text.splitlines()) <= 12, agent
    assert "{{mode}}" in (brief.TEMPLATES / "revit-writer.md").read_text()
    with _root() as root:
        queue_path, _ = _setup(root, [{"id": "verify-T1", "task": "NXT-R1-T1", "lane": "revit"},
                                      {"id": "sync-B", "task": "NXT-R1-T1", "lane": "revit", "after": ["verify-T1"]}])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            assert brief.main([str(queue_path), "verify-T1"]) == 0
        assert "verifier brief" in buf.getvalue()
        assert brief.render(model_index.load_json(queue_path), "sync-B") is None
