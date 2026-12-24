"""2026-12-23: version stop, sync stop, review gate, crash rule, notice board, queue review stages (temp folders only)."""
import contextlib
import json
import os
import tempfile
import time
from pathlib import Path

from _util import REPO, TOOLS  # noqa: F401  (sys.path, SWARM_LOCKS_DIR, SWARM_BOARD_DIR)
import board
import crash_rule
import review_gate
import run_queue  # noqa: F401  (puts claude/hooks on sys.path)
import run_stops
import stops
import validate
from test_run_queue_next import RUN, _root, _rq, _setup, _task

RISKY = 'try { document.Delete(new ElementId(5L)); } catch (Exception ex) { return "FAILED"; }\n'


@contextlib.contextmanager
def _env(**names):
    old = {k: os.environ.get(k) for k in names}
    os.environ.update({k: str(v) for k, v in names.items()})
    try:
        yield
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


@contextlib.contextmanager
def _place():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        man = root / "projects" / "26999_Test" / "manifests"
        man.mkdir(parents=True)
        (root / "scripts" / ".emit").mkdir(parents=True)
        with _env(SWARM_LOCKS_DIR=root / "locks", SWARM_PROJECTS_DIR=root / "projects", SWARM_BOARD_DIR=root / "board"):
            yield root, man


def _w(path, data):
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8", newline="\n")
    return path


def _age(path, seconds):
    t = time.time() - seconds
    os.utime(path, (t, t))


# ---- which script is which
def test_script_key():
    k = run_stops.script_key
    assert k("// PKP-RD-T1 v3\nx", "C:/s/scripts/PKP-RD-T1.v3.cs") == "PKP-RD-T1"
    assert k("// PKP-RD-T1 v3\nx", "C:/s/scripts/.emit/PKP-RD-T1.v3.cs") == "PKP-RD-T1"
    assert k("// ATZ-R17-T1.A v6\nx", "C:/s/scripts/ATZ-R17-T1.A.v6.cs") == "ATZ-R17-T1.A"
    assert k("// PKP-RD-T1 v3\nx") == "PKP-RD-T1"
    assert k("; M18-R4-T1 v2\n", "C:/s/scripts/M18-R4-T1.v2.lsp") == "M18-R4-T1"
    assert k("// cleanup", "C:/s/scripts/PKP-RD-T1.cleanup.cs") is None
    assert k("// PKP-RD-T1 cleanup v1\nx") is None
    assert k("// PKP-CWV-T1 v3", "C:/s/scripts/PKP-CWV-T1.revert.cs") is None
    assert k("// PKP-RD-T1 v1", "C:/s/scripts/PKP-RD-T1.vprobe.cs") is None
    assert k("// PKP-IMG-T1 v1", "C:/s/library/revit/export-view-images.cs") is None
    assert k("return document.Title;") is None


# ---- version stop
def test_fourth_version_stops_until_jeremy_says_so():
    with _place():
        for n in "abc":
            assert run_stops.version_problem("PKP-X-T1", n) is None
            run_stops.record_version("PKP-X-T1", n)
        assert run_stops.version_problem("PKP-X-T1", "c") is None, "the same bytes are not a new version"
        assert "VERSION STOP" in run_stops.version_problem("PKP-X-T1", "d")
        assert run_stops.version_problem("PKP-Y-T1", "d") is None, "other tasks are not affected"
        assert run_stops.approve_version("pkp-x-t1", "ok one more") == 4
        assert run_stops.approve_version("PKP-X-T1", "ok one more") == 4, "asking twice adds nothing"
        assert run_stops.version_problem("PKP-X-T1", "d") is None
        run_stops.record_version("PKP-X-T1", "d")
        assert run_stops.version_problem("PKP-X-T1", "e")
        assert stops.status("PKP-X-T1") == {"task": "PKP-X-T1", "live_versions": 4, "limit": 4, "stopped": True}


# ---- sync stop
def _write(man, task, verify=None, status="success", app="revit"):
    w = _w(man / f"{task}.write.json", {"status": status})
    _w(man / f"{task}.task.json", {"app": app})
    if verify is not None:
        v = _w(man / f"{task}.verify.json", {"status": "PASS"})
        _age(v, -verify)
    return w


def test_sync_waits_for_verify_and_then_starts_a_new_count():
    with _place() as (_root_, man):
        _write(man, "PKP-A-T1", verify=5)
        _write(man, "PKP-B-T1")
        why = run_stops.sync_problem("PKP SYNC B (Claude)")
        assert "SYNC STOP" in why and "PKP-B-T1" in why and "PKP-A-T1" not in why
        _write(man, "PKP-B-T1", verify=5)
        assert run_stops.sync_problem("PKP SYNC B (Claude)") is None
        for f in man.glob("*.json"):
            _age(f, 3600)
        (man / "PKP-A-T1.verify.json").unlink()
        assert run_stops.sync_problem("PKP SYNC C (Claude)") is None, "already synced writes are not asked for again"


def test_sync_ignores_failed_exports_autocad_and_old_writes():
    with _place() as (_root_, man):
        _write(man, "PKP-A-T1", status="failed")
        _write(man, "PKP-IMG-T1")
        _write(man, "PKP-D-T1", app="acad")
        w = _write(man, "PKP-OLD-T1")
        os.utime(w, (run_stops.RULE_START - 60,) * 2)
        assert run_stops.sync_problem("PKP SYNC A") is None


def test_sync_approval_is_used_once():
    with _place() as (_root_, man):
        _write(man, "PKP-B-T1")
        run_stops.approve_sync("pkp", "sync it anyway")
        assert run_stops.sync_problem("PKP SYNC A") is None
        _write(man, "PKP-C-T1")
        _age(man / "PKP-C-T1.write.json", -5)
        assert "PKP-C-T1" in run_stops.sync_problem("PKP SYNC B")


def test_sync_of_one_project_is_not_held_by_another():
    with _place() as (root, man):
        other = root / "projects" / "26888_Other" / "manifests"
        other.mkdir(parents=True)
        _write(man, "PKP-A-T1", verify=5)
        _write(other, "MVL-A-T1")
        assert run_stops.sync_problem("PKP SYNC A") is None
        _write(man, "PKP-B-T1", verify=5)
        _age(man / "PKP-B-T1.write.json", -3)
        assert "Name this model's task prefix" in run_stops.sync_problem("SYNC B before batch 2")


def test_sync_that_cannot_be_checked_is_held():
    with _place() as (_root_, man):
        _write(man, "PKP-A-T1")
        real = run_stops.gaps_for
        run_stops.gaps_for = lambda *a: 1 / 0
        try:
            assert "could not check" in run_stops.sync_problem("PKP SYNC A")
        finally:
            run_stops.gaps_for = real


# ---- risk + review gate
def test_high_risk_kinds():
    r = run_stops.high_risk
    assert r("var p = Pipe.Create(document, a, b, c, d, e);") == ["new piping"]
    assert r("document.Delete(id);") == ["delete"]
    assert r("sec.SetCellText(0, 0, s);") == ["schedule cells"]
    assert r("v.ViewTemplateId = t;") == ["view template"]
    assert r("document.Create.NewFamilyInstance(p, s, l, n);") == ["family placement"]
    assert r('File.Delete(path); // document.Delete(x)\nvar s = "Pipe.Create";') == []
    assert r("if (v.ViewTemplateId == t) n++; p.Set(1);") == []


def _review(seat, verdict="RUN", findings=(), noticed=()):
    return {"run_id": RUN, "task_id": "PKP-X-T1", "seat": seat, "verdict": verdict, "findings": list(findings),
            "noticed": list(noticed)}


FINDING = {"line": 3, "what": "GetLinkOverrides takes the type id, not the instance id", "consequence": "null, stops",
           "confidence": "high", "action": "map the instance to its type id"}


def _both(man, script, **kw):
    for seat in run_stops.SEATS:
        f = _w(man / f"PKP-X-T1.{seat}.json", _review(seat, **kw))
        assert review_gate.finish(f, script) == [], seat


def test_real_run_needs_both_reviews_of_these_bytes():
    with _place() as (root, man):
        _w(man / "PKP-X-T1.task.json", {"app": "revit"})
        s = _w(root / "scripts" / "PKP-X-T1.cs", "// PKP-X-T1 v1\n" + RISKY)
        code = s.read_text(encoding="utf-8")
        ask = lambda p=("write", "r1"), path=s, c=code: run_stops.review_problem(  # noqa: E731
            "PKP-X-T1", c, str(path), list(p), run_stops.fingerprint(str(path), c))
        assert ask(("dryrun", "r1")) is None and ask(("probe",)) is None
        assert "review-code: missing" in ask() and "review-design: missing" in ask()
        assert ask(()) is not None, "no parameters is a real run"
        assert ask(("A", "dryrun")) is None and ask(("run", "r1")) is not None
        _both(man, s)
        assert ask() is None
        s2 = _w(root / "scripts" / "PKP-X-T1.v2.cs", code.replace("5L", "6L"))
        assert "other bytes" in ask(path=s2, c=s2.read_text(encoding="utf-8"))
        for seat in run_stops.SEATS:
            assert review_gate.carry(man / f"PKP-X-T1.{seat}.json", s2) == []
        assert ask(path=s2, c=s2.read_text(encoding="utf-8")) is None
        low = _w(root / "scripts" / "PKP-L-T1.cs", "// PKP-L-T1 v1\np.Set(1);\n")
        assert run_stops.review_problem("PKP-L-T1", low.read_text(), str(low), ["write"], "x") is None


def test_open_finding_holds_until_resolved():
    with _place() as (root, man):
        _w(man / "PKP-X-T1.task.json", {"app": "revit"})
        s = _w(root / "scripts" / "PKP-X-T1.cs", "// PKP-X-T1 v1\n" + RISKY)
        _both(man, s, verdict="FIX", findings=[dict(FINDING)])
        d = run_stops.fingerprint(str(s), "")
        assert "FIX with 1 open" in run_stops.review_problem("PKP-X-T1", s.read_text(), str(s), ["write"], d)
        assert review_gate.carry(man / "PKP-X-T1.review-code.json", s) != []
        for seat in run_stops.SEATS:
            assert review_gate.resolve(man / f"PKP-X-T1.{seat}.json", 1, "scout", "ok") != [], "evidence is needed"
            assert review_gate.resolve(man / f"PKP-X-T1.{seat}.json", 1, "scout", "PKP-S9.scout.json row 4") == []
        assert run_stops.review_problem("PKP-X-T1", s.read_text(), str(s), ["write"], d) is None


def test_carry_refuses_new_risk_and_edits_that_add_up():
    with _place() as (root, man):
        base = "// PKP-X-T1 v1\n" + RISKY
        s = _w(root / "scripts" / "PKP-X-T1.cs", base)
        f = _w(man / "PKP-X-T1.review-code.json", _review("review-code"))
        assert review_gate.finish(f, s) == []
        s2 = _w(root / "scripts" / "PKP-X-T1.v2.cs", base + "Pipe.Create(document, a, b, c, d, e);\n")
        assert "new kind of risk" in review_gate.carry(f, s2)[0]
        s3 = _w(root / "scripts" / "PKP-X-T1.v3.cs", base + "".join(f"int a{i} = {i};\n" for i in range(20)))
        assert review_gate.carry(f, s3) == []
        s4 = _w(root / "scripts" / "PKP-X-T1.v4.cs", base + "".join(f"int a{i} = {i};\n" for i in range(40)))
        assert "changed lines" in review_gate.carry(f, s4)[0]


def test_review_file_rules():
    e = review_gate.review_errors
    assert e(_review("review-code")) == []
    assert e(_review("review-code", "RUN", [dict(FINDING)])) and e(_review("review-code", "FIX"))
    crash = {"what": "a header cell holding only spaces throws IndexOutOfRange"}
    assert "J28" in e(_review("review-code", noticed=[crash]))[0]
    assert e(_review("review-code", noticed=[dict(crash, handled="line 62: cell skipped when blank")])) == []
    assert e(_review("review-code", noticed=[dict(crash, handled="line 170: outer catch returns FAILED @plan")]))
    assert e(_review("review-code", noticed=[dict(crash, handled="line 20: read-only export, outer catch reports")])) == []


# ---- crash rule
def test_crash_words():
    p = crash_rule.predicts_crash
    assert p("would throw on a blank cell") and p("NullReferenceException at line 5") and p("index out of range")
    assert not p("SetCellText cannot throw here") and not p("no exceptions seen") and not p("the note wraps badly")


def test_precheck_minor_crash_is_invalid():
    minor = {"severity": "minor", "file": "a.cs", "line": 4, "what": "Export would throw on a missing folder", "fix": "-"}
    assert validate.crash_rule_errors("X-T1.precheck.json", {"findings": [minor]})
    assert not validate.crash_rule_errors("X-T1.precheck.json", {"findings": [dict(minor, handled="line 9: created")]})
    assert not validate.crash_rule_errors("X-T1.precheck.json", {"findings": [dict(minor, severity="major")]})
    assert not validate.crash_rule_errors("X-T1.expected.json", {"findings": [minor]})


# ---- notice board
LINK = {"app": "revit", "fact": "Link overrides are keyed by the link type id; the instance id returns null.",
        "do": "Pass RevitLinkInstance.GetTypeId() to GetLinkOverrides and SetLinkOverrides.",
        "tags": ["GetLinkOverrides", "SetLinkOverrides"], "by": "debugger", "source": "PKP-LV-T2"}


def test_board_posts_matches_and_counts_repeats():
    with _place() as (root, _man):
        fid, what = board.post(dict(LINK))
        assert what == "posted" and (root / "board" / "tool" / f"{fid}.json").is_file()
        s = _w(root / "scripts" / "PKP-X-T1.cs", "var o = v.GetLinkOverrides(id);\n")
        assert "type id" in board.notes([s])[0]
        assert board.notes([_w(root / "scripts" / "PKP-Y-T1.cs", "p.Set(1);\n")]) == []
        assert board.notes([_w(root / "scripts" / "M18-X-T1.lsp", "(GetLinkOverrides)\n")]) == [], "other app"
        for src in ("OSM-VG-T1", "OSM-VG-T1", "ATZ-R2-T1"):
            assert board.post(dict(LINK, source=src)) == (fid, "repeat")
        assert [f["id"] for f in board.lint_candidates()] == [fid], "two different repeats ask for an automatic check"
        assert "happened again 2x" in board.notes([s])[0]


def test_board_model_facts_stay_with_their_model_and_age():
    with _place() as (root, _man):
        fact = {"app": "revit", "model": "PLMB-24220-R25", "fact": "Internal Z of PARKING - LEVEL 1 is 159.18, not 47.00.",
                "do": "Use Level.ProjectElevation for every Z.", "tags": ["ProjectElevation", "Pipe.Create"],
                "by": "probe", "source": "PKP-M4-T1"}
        fid, _ = board.post(fact, now=time.time() - 5 * 86400)
        assert (root / "board" / "model" / f"{fid}.json").is_file()
        here = _w(root / "scripts" / "PKP-X-T1.cs", 'SwDocGuard("PLMB-24220-R25"); Pipe.Create(document);\n')
        assert "RECHECK" in board.notes([here])[0]
        assert board.notes([_w(root / "scripts" / "MVL-X-T1.cs", "Pipe.Create(document);\n")]) == []
        assert board.main(["confirm", fid, "--source", "PKP-S9"]) == 0
        assert "RECHECK" not in board.notes([here])[0]


def test_board_refuses_vague_facts_and_reads_manifests():
    with _place() as (_root_, man):
        for bad in ({"fact": "bad"}, {"tags": []}, {"by": "me"}, {"app": "excel"}, {"source": ""}):
            try:
                board.post(dict(LINK, **bad))
                raise AssertionError(bad)
            except ValueError:
                pass
        f = _w(man / "PKP-X-T1.facts.json", {"run_id": RUN, "task_id": "PKP-X-T1",
                                             "facts": [{k: v for k, v in LINK.items() if k != "source"}, {"fact": "x"}]})
        rows = board.ingest(f)
        assert rows[0][1] == "posted" and rows[1][0] is None
        d = {"task_id": "PKP-Z-T1", "confidence": "high", "new_script": "a.v2.cs",
             "cause": "Viewport.Create returned null for a view just copied by CopyElements.",
             "lesson": "Regenerate before Viewport.Create when the view came from CopyElements."}
        assert board.ingest(_w(man / "PKP-Z-T1.debug.json", d))[0][1] == "posted"
        assert board.ingest(_w(man / "PKP-Q-T1.debug.json", dict(d, task_id="PKP-Q-T1", confidence="low"))) == []
        assert board.ingest(_w(man / "PKP-R-T1.debug.json", dict(d, task_id="PKP-R-T1", lesson="none"))) == []


# ---- queue
def test_queue_adds_the_two_reviews_and_holds_the_write():
    with _root() as root:
        q, man = _setup(root, [{"id": "script-NXT-A-T1", "task": "NXT-A-T1", "lane": "offline"},
                               {"id": "precheck-NXT-A-T1", "task": "NXT-A-T1", "lane": "offline",
                                "after": ["script-NXT-A-T1"]},
                               {"id": "dryrun-NXT-A-T1", "task": "NXT-A-T1", "lane": "revit",
                                "after": ["precheck-NXT-A-T1"]},
                               {"id": "write-NXT-A-T1", "task": "NXT-A-T1", "lane": "revit",
                                "after": ["dryrun-NXT-A-T1"]},
                               {"id": "script-NXT-B-T1", "task": "NXT-B-T1", "lane": "offline"}])
        _task(man, "NXT-A-T1")
        _task(man, "NXT-B-T1")
        _w(root / "scripts" / "NXT-A-T1.cs", "// NXT-A-T1 v1\n" + RISKY)
        _w(root / "scripts" / "NXT-B-T1.cs", "// NXT-B-T1 v1\np.Set(1);\n")
        code, out, err = _rq([q, "next", "--no-briefs"])
        assert code == 0, err
        code, out, err = _rq([q, "next", "--finish", "script-NXT-A-T1", "pass"])
        assert code == 0, err
        assert out["finished"]["reviews"]["risks"] == ["delete"]
        assert out["finished"]["reviews"]["held"] == ["write-NXT-A-T1"]
        started = {r["stage"]: r for r in out["started"]}
        assert started["review-code-NXT-A-T1"]["agent"] == "review-code"
        assert Path(started["review-design-NXT-A-T1"]["brief"]).is_file()
        code, out, err = _rq([q, "finish", "script-NXT-B-T1", "pass"])
        assert code == 0 and "reviews" not in out, err
        for name in ("precheck-NXT-A-T1", "review-code-NXT-A-T1"):
            assert _rq([q, "finish", name, "pass"])[0] == 0
        assert _rq([q, "start", "dryrun-NXT-A-T1"])[0] == 0 and _rq([q, "finish", "dryrun-NXT-A-T1", "pass"])[0] == 0
        assert _rq([q, "start", "write-NXT-A-T1"])[0] == 2, "the design review is still out"
        assert _rq([q, "finish", "review-design-NXT-A-T1", "pass"])[0] == 0
        assert _rq([q, "start", "write-NXT-A-T1"])[0] == 0


def test_approved_extra_cycle_raises_the_live_limit():
    with _place(), _root() as root:
        q, _man = _setup(root, [{"id": "write-NXT-A-T1", "task": "NXT-A-T1", "lane": "revit"}])
        for _ in range(3):
            code, out, _err = _rq([q, "fail-cycle", "NXT-A-T1", "--cause", "x"])
        assert code == 4 and "live_version_limit" not in out
        code, out, err = _rq([q, "fail-cycle", "NXT-A-T1", "--cause", "x", "--approved-extra", "one more"])
        assert code == 0 and out["live_version_limit"] == 4, err
