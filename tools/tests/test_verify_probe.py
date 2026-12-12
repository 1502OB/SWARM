"""verify_probe.py: generate read-only verify probes from real expected.json files and compile them offline.

Compile tests need the revit_cs_check toolchain (.NET 8, plugin Roslyn, RevitAPI 2025); without it they pass with a
SKIP note. The read-only guard (claude/hooks/revit_readonly_code_guard.py) rules are checked on every probe.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import _util  # noqa: F401  (sys.path)
from _util import run_module_tests, TOOLS, REPO

import verify_probe as vp  # noqa: E402
import revit_cs_check as rc  # noqa: E402

sys.path.insert(0, str(REPO / "claude" / "hooks"))
import revit_readonly_code_guard as guard  # noqa: E402
from guardlib import strip_cs  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures" / "verify_probe"
REAL = ["PAD-R1-T2", "PAD-R1-T8b", "SCO-SET-T1", "SRF-GRP-T1", "ECM-SCH-T3", "R7-T1"]
_OUT = Path(tempfile.mkdtemp(prefix="swtest_vp_"))


def _toolchain():
    try:
        rc.env()
        return rc.CSC.is_file()
    except SystemExit:
        return False


def _gen(name):
    out = _OUT / f"{name}.cs"
    r = subprocess.run([sys.executable, str(TOOLS / "verify_probe.py"), str(FIX / f"{name}.expected.json"), "--out", str(out),
                        "--title", "TEST"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout), out


def _readonly_ok(code):
    m = guard.DENY.search(strip_cs(code))
    assert m is None, f"read-only guard would block '{m.group(1)}'"
    assert "Transaction" not in strip_cs(code)


def test_real_fixtures_probe_expected_kinds():
    want = {"PAD-R1-T2": {"prop", "exists"}, "PAD-R1-T8b": {"count_owned", "exists"}, "SCO-SET-T1": {"count_named"},
            "SRF-GRP-T1": {"multi"}, "ECM-SCH-T3": {"text"}, "R7-T1": {"cat_hidden"}}
    for name in REAL:
        res, out = _gen(name)
        kinds = {p["kind"] for p in res["probed"]}
        assert kinds == want[name], (name, kinds)
        n = len(json.loads((FIX / f"{name}.expected.json").read_text(encoding="utf-8"))["items"])
        assert len(res["probed"]) + len(res["manual"]) == n
        assert res["out"] and out.is_file() and res["marker"] == f"// swarm verify-probe {res['task_id']} v1"
        assert out.read_text(encoding="utf-8").startswith(res["marker"])


def test_return_items_are_manual():
    res, _ = _gen("SCO-SET-T1")
    reasons = {m["id"]: m["reason"] for m in res["manual"]}
    assert any("return" in r or "not model state" in r for r in reasons.values()), reasons


def test_synthetic_explicit_probes():
    res, out = _gen("SYN-PRB-T1")
    assert [p["id"] for p in res["probed"]] == [f"E{i}" for i in range(1, 11)], res["probed"]
    assert {m["id"] for m in res["manual"]} == {"M1", "M2"}
    code = out.read_text(encoding="utf-8")
    assert 'const string DEFAULT_TITLE = "TEST";' in code
    assert '"PLUMBING \\"A\\" \\\\ B"' in code  # C# escaping of quotes and backslash


def test_all_manual_writes_no_file():
    exp = {"task_id": "SYN-PRB-T2", "items": [{"id": "I1", "check": "free form", "expected_value": {"a": 1}}]}
    code, probed, manual, mark = vp.build(exp)
    assert code is None and not probed and manual[0]["id"] == "I1"


def test_inference_is_conservative():
    def kind(check, ev):
        s, why = vp.infer({"id": "I", "check": check, "expected_value": ev})
        return s and s["kind"]
    assert kind("FSP basin 20158870 no longer exists (doc.GetElement returns null)", "absent") == "exists"
    assert kind("15445698 row with Fixt. ID VTR-1 deleted; no cell equal to VTR-1 remains", "absent") is None
    assert kind("TextNote on sheet 15445339 (OwnerViewId) whose text is the heading", "PLUMBING FIXTURE COUNT") is None
    assert kind("Schedule 3547421 header section cell (0,0) text", "WATER PIPE SIZING CHART") == "text"
    assert kind("Script return ends with done=8 skipped=0 failed=0", "done=8 skipped=0 failed=0") is None


def test_probes_pass_guard_and_compile():
    names = REAL + ["SYN-PRB-T1"]
    paths = []
    for name in names:
        _, out = _gen(name)
        _readonly_ok(out.read_text(encoding="utf-8"))
        paths.append(str(out))
    if not _toolchain():
        print("  SKIP compile (no .NET 8 / plugin Roslyn / RevitAPI on this machine)")
        return
    res = rc.check(paths)
    bad = [(r["file"], r["compile"]["errors"][:2], r["lint"]["errors"][:2]) for r in res if r["status"] != "PASS"]
    assert not bad, bad
    for r in res:
        assert r["transaction_mode"] == "none", r["file"]


def test_library_probes_compile_and_readonly():
    lib = sorted((REPO / "library" / "revit").glob("probe-*.cs"))
    assert len(lib) >= 8
    for p in lib:
        code = p.read_text(encoding="utf-8")
        _readonly_ok(code)
        assert code.startswith(f"// swarm-lib {p.stem} v1"), p.name
    paths = [str(p) for p in lib] + [str(REPO / "library" / "revit" / "export-visual-sheets.cs")]
    if not _toolchain():
        print("  SKIP compile (no toolchain)")
        return
    bad = [(r["file"], r["compile"]["errors"][:2], r["lint"]["errors"][:2]) for r in rc.check(paths) if r["status"] != "PASS"]
    assert not bad, bad


if __name__ == "__main__":
    p, f = run_module_tests(globals())
    print(f"{p} passed, {f} failed")
    sys.exit(1 if f else 0)
