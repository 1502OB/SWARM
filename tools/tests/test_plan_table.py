"""plan_table.py: REVISION_PLAN task tables -> run_queue plan.json (fixtures = trimmed copies of real plans)."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from _util import TOOLS
import check_task
import model_index
import plan_table
import run_queue

FIX = TOOLS / "tests" / "fixtures" / "plan_table"


def _stages(plan):
    return {stage["id"]: stage for stage in plan["stages"]}


def _cli(module, args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = module.main([str(a) for a in args])
        except SystemExit as exc:
            code = exc.code
    text = out.getvalue().strip()
    return code, (json.loads(text) if text else None), err.getvalue()


def test_wa17_dw_chain_gates_and_lanes():
    plan, summary = plan_table.convert(FIX / "wa17_round2.md", dw=True)
    s = _stages(plan)
    assert plan["run_id"] == "20261211-WA17" and summary["tasks"] == 23, summary
    assert s["dw-MVL-WA17R3-T1"]["kind"] == "dryrun+write" and s["dw-MVL-WA17R3-T1"]["lane"] == "revit"
    assert s["dw-MVL-WA17R3-T1"]["after"] == ["precheck-MVL-WA17R3-T1"]
    assert s["precheck-MVL-WA17R3-T1"]["after"] == ["script-MVL-WA17R3-T1"]
    assert set(s["dw-MVL-WA17R2-T1"]["after"]) >= {"verify-MVL-WA17R3-T1", "visual-MVL-WA17R3-T1"}  # "R3-T1 pass"
    assert "verify-MVL-WA17R2-T2" in s["dryrun-MVL-WA17R3-T3"]["after"]  # order label Rv5
    # delete -> Jeremy sees the dry run even with --dw; Q3 gate before the dry run
    assert "dw-MVL-WA17R3-T3" not in s and s["approve-MVL-WA17R3-T3"]["lane"] == "human"
    assert s["write-MVL-WA17R3-T3"]["after"] == ["approve-MVL-WA17R3-T3"]
    assert "gate-Q3" in s["dryrun-MVL-WA17R3-T3"]["after"] and s["gate-Q3"]["lane"] == "human"
    # "Jeremy OK on pilot" -> look at the nearest pilot (R4-T2, "Rv8 (gas pilot B)")
    assert s["look-MVL-WA17R4-T2"]["after"] == ["verify-MVL-WA17R4-T2", "visual-MVL-WA17R4-T2"]
    assert "look-MVL-WA17R4-T2" in s["dryrun-MVL-WA17R4-T3"]["after"]
    # calc task feeds the script; acad tasks: scout first, no precheck, publish not export
    assert s["calc-MVL-WA17R5-C1"]["lane"] == "offline" and s["script-MVL-WA17R5-T3"]["after"] == ["calc-MVL-WA17R5-C1"]
    assert s["script-MVL-WA17R5-T4"]["after"] == ["scout-MVL-WA17R5-T4"] and s["scout-MVL-WA17R5-T4"]["lane"] == "acad"
    assert "precheck-MVL-WA17R5-T4" not in s and "publish-MVL-WA17R5-T4" in s
    assert s["dw-MVL-WA17R5-T4"]["agent"] == "acad-writer" and "gate-Q3" in s["dw-MVL-WA17R5-T4"]["after"]
    # "Ac3 saved" -> acad-ops save after R11-T3
    assert s["save-MVL-WA17R11-T3"]["agent"] == "acad-ops" and "save-MVL-WA17R11-T3" in s["dw-MVL-WA17R5-T5"]["after"]
    assert not summary["unresolved"] and len(summary["skipped"]) == 4  # 3 gated rows + narrative, no task id
    assert all(stage.get("agent") for stage in plan["stages"])


def test_without_dw_separate_dryrun_and_write():
    plan, summary = plan_table.convert(FIX / "wa17_round2.md")
    s = _stages(plan)
    assert not any(name.startswith("dw-") for name in s) and summary["dw"] == []
    assert s["write-MVL-WA17R3-T1"]["after"] == ["dryrun-MVL-WA17R3-T1"]
    assert "approve-MVL-WA17R3-T1" not in s and "approve-MVL-WA17R3-T3" in s


def test_mansfield_precursors_pilot_look_and_same_chain():
    plan, summary = plan_table.convert(FIX / "mansfield.md", dw=True)
    s = _stages(plan)
    assert plan["run_id"] == "M18-20261109"
    assert s["script-M18-R3-T2"]["after"] == ["calc-C2"] and s["calc-C2"]["lane"] == "offline"
    assert "calc-C2" in s["script-M18-R3-T5"]["after"]  # depends "C2" = calc, not order label C2
    assert "look-M18-R3-T2" in s["dw-M18-R3-T3"]["after"]  # "R3-T2 + Jeremy OK"
    assert "look-M18-R3-T2" in s["dw-M18-R3-T5"]["after"]  # "R3-T2 OK"
    assert s["dw-M18-R2-T5"]["agent"] == "acad-writer"  # agent chain "same"
    assert "scout-M18-R1-T3" in s and not summary["unresolved"]  # "trace" is a step of its own chain
    assert any("C1 is both" in note for note in summary["notes"])


def test_amara_short_ids_with_prefix():
    plan, summary = plan_table.convert(FIX / "amara.md", dw=True, prefix="AMB-PSD-")
    s = _stages(plan)
    assert "dw-AMB-PSD-T13b" not in s and "dryrun-AMB-PSD-T13b" in s  # "S zone: delete, ..." -> split
    assert set(s["dryrun-AMB-PSD-T13b"]["after"]) >= {"verify-AMB-PSD-T13a", "precheck-AMB-PSD-T13b"}
    assert s["scout-AMB-PSD-S1"]["lane"] == "revit" and s["scout-AMB-PSD-S1"]["agent"] == "revit-scout"
    assert "look-AMB-PSD-T3" in s["dryrun-AMB-PSD-T16"]["after"]  # "S1, pilot look"
    assert "scout-AMB-PSD-S1" in s["dryrun-AMB-PSD-T16"]["after"]
    assert "dw-AMB-PSD-T2" in s and "export-AMB-PSD-T2" in s  # sheets P3.04A/B named
    assert [r["row"] for r in summary["skipped"]] == ["AMB-PSD-T19"] and not summary["notes"]


def test_aritzia_requirement_refs_scoped_after_and_split():
    plan, summary = plan_table.convert(FIX / "aritzia.md", dw=True)
    s = _stages(plan)
    assert "verify-ATZ-R4-T1" in s["dw-ATZ-R5-T1"]["after"]  # depends "R4" = requirement R4's task
    assert "approve-ATZ-R4-T1" in s  # model-wide change: Jeremy sees the dry run
    after = s["dryrun-ATZ-R15-T2"]["after"]
    assert {"gate-Q5", "look-ATZ-R15-T1", "verify-ATZ-R15-T1"} <= set(after), after  # "T2 after T1 + Q5 + look"
    assert "gate-Q5" not in s["dryrun-ATZ-R15-T1"]["after"]
    assert len(summary["skipped"]) == 3 and not summary["unresolved"]


def test_ovv_unknown_token_becomes_hold_and_range():
    plan, summary = plan_table.convert(FIX / "ovv.md", run_id="20261125-OVV78")
    s = _stages(plan)
    assert s["hold-OVV-R78-T1"]["lane"] == "human" and "hold-OVV-R78-T1" in s["dryrun-OVV-R78-T1"]["after"]
    assert [u["text"] for u in summary["unresolved"]] == ["PUB0  [unknown: PUB0]"]
    assert {"verify-OVV-R78-T1", "verify-OVV-R78-T2", "verify-OVV-R78-T3"} <= set(s["dryrun-OVV-R78-T4"]["after"])
    assert {r["row"] for r in summary["skipped"]} == {"OVV-R78-NAR", "save"}


def test_no_task_table_and_missing_run_id():
    for name, kwargs, words in (("northgate_pad.md", {"run_id": "X-1"}, "no task table"),
                                ("ovv.md", {}, "no run id")):
        try:
            plan_table.convert(FIX / name, **kwargs)
        except ValueError as error:
            assert words in str(error), error
        else:
            raise AssertionError(f"{name}: expected ValueError")


def test_tasks_filter_reports_dropped_deps():
    plan, summary = plan_table.convert(FIX / "wa17_round2.md", dw=True, tasks=["R4-T3"])
    assert {stage["task"] for stage in plan["stages"]} == {"MVL-WA17R4-T3"}
    assert summary["dropped_deps"] and "MVL-WA17R4-T2" in summary["dropped_deps"][0]


def test_cli_writes_once_and_exit_codes():
    with TemporaryDirectory() as temp:
        out = Path(temp) / "p.json"
        code, summary, _ = _cli(plan_table, [FIX / "wa17_round2.md", "--out", out, "--dw"])
        assert code == 1 and summary["plan"] == out.as_posix() and json.loads(out.read_text())["dw"] is True
        code, _, err = _cli(plan_table, [FIX / "wa17_round2.md", "--out", out])
        assert code == 2 and "exists" in err
        code, _, err = _cli(plan_table, [FIX / "northgate_pad.md", "--run-id", "X-1", "--dry-run"])
        assert code == 2 and "no task table" in err


@contextlib.contextmanager
def _root():
    with TemporaryDirectory() as temp:
        root = Path(temp) / "swarm"
        (root / "manifests").mkdir(parents=True)
        (root / "scripts").mkdir()
        with patch.object(model_index, "SWARM", root), patch.object(run_queue, "SWARM", root), \
                patch.object(check_task, "SWARM", root), patch.object(run_queue.projects, "SWARM", root):
            yield root


def _project(root, run_id, prefix):
    name = "26999_Test"
    (root / name / "manifests").mkdir(parents=True)
    model_index.save_json(root / "manifests/project.json", {
        "project_number": "26999", "project_folder": f"swarm/{name}", "task_prefix": prefix, "apps": ["revit"],
        "revit_document_id": "C:/A.rvt", "acad_document_id": None, "run_id": run_id})
    return root / name / "manifests"


def test_queue_init_from_table_then_next():
    with _root() as root:
        man = _project(root, "20261211-WA17", "MVL")
        queue = man / "20261211-WA17.queue.json"
        code, out, err = _cli(run_queue, [queue, "init", "--from-table", FIX / "wa17_round2.md", "--dw"])
        assert code == 0, err
        assert out["stages"] == out["table"]["stages"] and Path(out["table"]["plan"]).is_file()
        code, out, err = _cli(run_queue, [queue, "next", "--no-briefs"])
        assert code == 0, err
        started = {row["stage"]: row for row in out["started"]}
        assert started["scout-MVL-WA17R5-T4"]["agent"] == "acad-scout"
        assert started["script-MVL-WA17R3-T1"]["agent"] == "scripter-revit"
        assert len(out["human"]) == 1 and out["human"][0]["stage"] == "gate-Q3"
        assert not any(row["lane"] == "revit" for row in out["started"])  # nothing Revit before its script
        code, _, err = _cli(run_queue, [queue, "init", "--from-table", FIX / "wa17_round2.md"])
        assert code == 2 and "already exists" in err


def test_plan_json_from_cli_feeds_init_and_add():
    with _root() as root, TemporaryDirectory() as temp:
        man = _project(root, "20261202-PSD", "AMB")
        plan = Path(temp) / "amara.plan.json"
        code, _, err = _cli(plan_table, [FIX / "amara.md", "--out", plan, "--prefix", "AMB-PSD-", "--tasks", "S1,T1"])
        assert code == 1, err  # T19 skipped
        queue = man / "q.json"
        code, out, err = _cli(run_queue, [queue, "init", plan])
        assert code == 0 and out["stages"] == 9, (out, err)  # S1 scout + T1 split chain (delete)
        more = Path(temp) / "more.plan.json"
        code, _, err = _cli(plan_table, [FIX / "amara.md", "--out", more, "--prefix", "AMB-PSD-", "--tasks", "T2",
                                         "--keep-deps"])
        code, out, err = _cli(run_queue, [queue, "add", more])
        assert code == 0 and out["added"] == 7, (out, err)  # no --dw: dryrun + write
        dw2 = json.loads(queue.read_text())["stages"]["dryrun-AMB-PSD-T2"]["after"]
        assert {"verify-AMB-PSD-T1", "visual-AMB-PSD-T1"} <= set(dw2), dw2  # --keep-deps: T2 waits for T1
        code, out, err = _cli(run_queue, [queue, "next", "--no-briefs"])
        assert code == 0 and {r["stage"] for r in out["started"]} >= {"scout-AMB-PSD-S1", "script-AMB-PSD-T1"}, out
