"""tools/verify_gaps.py (LESSONS O100)."""
import json
import os
import sys
import tempfile
from pathlib import Path

import _util  # noqa: F401  (sys.path)
from _util import run_module_tests

import verify_gaps as vg  # noqa: E402


def _put(d, name, text, t):
    f = d / name
    f.write_text(text, encoding="utf-8")
    os.utime(f, (t, t))


def test_gaps():
    d = Path(tempfile.mkdtemp(prefix="vgaps_"))
    ok, bad = json.dumps({"status": "success"}), json.dumps({"status": "failed"})
    _put(d, "X-A-T1.write.json", ok, 1000), _put(d, "X-A-T1.verify.json", "{}", 1100)      # fine
    _put(d, "X-A-T2.write.json", ok, 1200)                                                  # no verify
    _put(d, "X-A-T3.write.json", ok, 1300), _put(d, "X-A-T3.verify.json", "{}", 1250)      # stale
    _put(d, "X-A-T4.write.json", ok, 1400), _put(d, "X-A-T4.verify.json", '{"a": "b" c}', 1500)  # broken JSON
    _put(d, "X-A-T5.write.json", bad, 1500)                                                 # failed write: not counted
    for t in ("X-IMG-T1", "X-PDF-T1", "X-GWVIS-T1", "X-A-T9pub"):
        _put(d, t + ".write.json", ok, 1600)                                                # exports: skipped
    _put(d, "Y-A-T1.write.json", ok, 1700)                                                  # other run
    n, gaps = vg.scan(d, "X")
    assert n == 4 and [g[0] for g in gaps] == ["X-A-T2", "X-A-T3", "X-A-T4"], (n, gaps)
    assert vg.scan(d, "X", since=1350)[1][0][0] == "X-A-T4"
    assert vg.main([str(d), "X"]) == 1 and vg.main([str(d), "Z"]) == 0 and vg.main(["nope"]) == 2


if __name__ == "__main__":
    p, f = run_module_tests(globals())
    sys.exit(1 if f else 0)
