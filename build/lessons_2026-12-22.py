"""One-off: roll in the 24-071 OSB run (Reef sheets + letter, 2026-12-21) and Jeremy's J22-J24 on 2026-12-22.

Source: retro/20261221-OSB.md (its J24, dry-run waiver scope, is an open question for Jeremy, not a rule; J24 here is
the model policy: build/gen_agents.py MODELS / TIER_EFFORT, .claude/settings.json, tools/run_queue.py ladder effort).
Idempotent. Text inserted into gen_agents*.py lands inside f-strings: no braces, no backslashes.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
changed = []


def rd(p):
    return (ROOT / p).read_text(encoding="utf-8")


def wr(p, s):
    path = ROOT / p
    crlf = b"\r\n" in path.read_bytes()
    path.write_bytes((s.replace("\r\n", "\n").replace("\n", "\r\n") if crlf else s).encode("utf-8"))
    changed.append(p)


def insert(p, anchor, text, before=False):
    s = rd(p).replace("\r\n", "\n")
    marker = text.strip().split("\n")[0]
    if marker in s:
        print(f"skip {p}: already has {marker[:60]!r}")
        return
    n = s.count(anchor)
    assert n == 1, f"{p}: anchor found {n}x: {anchor[:70]!r}"
    wr(p, s.replace(anchor, (text + anchor) if before else (anchor + text)))


def append(p, text):
    s = rd(p).replace("\r\n", "\n")
    marker = text.strip().split("\n")[0]
    if marker in s:
        print(f"skip {p}: already has {marker[:60]!r}")
        return
    wr(p, s.rstrip("\n") + "\n" + text)


def replace(p, old, new):
    s = rd(p).replace("\r\n", "\n")
    if new in s:
        print(f"skip {p}: already replaced {new[:60]!r}")
        return
    assert s.count(old) == 1, f"{p}: old text found {s.count(old)}x: {old[:70]!r}"
    wr(p, s.replace(old, new))


G = "build/gen_agents.py"
P67 = "build/gen_agents_p67.py"
UP = "build/gen_agents_upgrade.py"
CS = "build/gen_agents_cscheck.py"
SL = "claude/skills/revit-conventions/references/scripting-lessons.md"
SK = "claude/skills/revit-conventions/SKILL.md"
MK = "MARKUP_SWARM_PROMPT.md"
LS = "LESSONS.md"
RV = "build/gen_agents_review.py"

insert(G, "         Delete gates (R226): dependents of the target minus dependents of the kept element, never sheet-wide seeds.\n", """\
       * 2026-12-22 (24-071 OSB, LESSONS R235): a callout label shared by several elements (HB-1) goes in Type Mark, never
         the same instance Mark (the duplicate-Mark dialog froze the bridge 300 s). Every script that commits attaches a
         failure handler that records and dismisses warnings; a rolled-back dry run never shows the commit dialog.
""")
insert(CS, "  causes: overrule only with a reason.\n", """\
- 2026-12-22 (24-071 OSB; LESSONS R235): major = the same instance Mark set on several elements, or a commit with no
  failure handler that records and dismisses warnings.
""")
insert(G, "  use {LIBRARY}/revit/export-view-images.cs (several sheets/views per call); PDFs only for a plot Jeremy asked for.\n", """\
- 2026-12-22 (24-071 OSB; LESSONS O102): the dry run of a set plot reports Document.IsModified, sheets with no viewport,
  schedule or note, and sheets with PLACEHOLDER / TBD / FLAG text. Report them; the orchestrator decides before the run.
""")
insert(RV, "   still said 6,000).\n", """\
7. Filed set (2026-12-22, LESSONS Q33, 24-071 OSB): match each "added/revised/removed/shown" statement to text or a crop
   of the exact PDF being filed; no match = must-fix (the Reef letter claimed a water riser that was a placeholder, and
   cited a sheet that printed blank). Sheet count and numbers come from that PDF. Energy report or mechanical comments
   answered in a plumbing letter = should-fix, remove (J22).
""")
insert(P67, "not yet on the sheets go into a separate review list for Jeremy.\n", """\
Plumbing letters (LESSONS J22, Jeremy 2026-12-21; he also calls the letter "the narrative"): answer plumbing comments only.
Leave out mechanical energy / energy report comments and list them in your reply so Jeremy can check that mechanical's
letter answers them; this overrides the other_discipline rule for those comments. Keep each response short.
""")
insert(MK, "  Verify does not lapse under speed: PKP had no verify.json after QA-T1; run tools/verify_gaps.py before each sync (O100).\n", """\
- OSB (2026-12-22; J22-J24, O101-O104, R235/R236, Q33):
  Excel general sheets, calcs and schedules go into Revit with Syncora, not Ideate Sticky (J23). Jeremy approved driving
  it for the Pacific Edge Reef workbooks only: ask for other jobs. Edit the workbook (backup first), then reload. Before
  an insert check that the named range covers the last row and border; after it take a screenshot and log workbook,
  range, view id and x,y in <RUN>-SYNC.write.json: the API cannot tell a Syncora view from any other (R236).
  Set plots (O102): the export dry run lists blank sheets, placeholder text and an unsynced model; these go to Jeremy
  BEFORE filing. Letters are matched to the exact PDF being filed (Q33), so the letter follows the plot, not the reverse.
  PDF-only edits (a date over the stamp) are written in STATUS.md as a post-export step and repeated on every replot;
  seal or signature edits only on Jeremy's explicit word (O103).
  verify_gaps.py finds gaps: run the verifier first, then sync. When Jeremy orders the sync, sync and log the gap (O104).
""")
replace(MK, "DIALOG CHECK [O23]:", "BRIDGE STILL DEAD after the dialogs are closed and dialog_check is clear [O101]: ask Jeremy to switch the Revit MCP\n"
            "  switch off and on, probe with one read, reconcile read-only; only then /mcp reconnect or a Revit restart.\n"
            "DIALOG CHECK [O23]:")
insert(SK, '  "Pacific Edge parking PKP".\n', """\
  2026-12-22 (24-071 OSB): shared labels in Type Mark, a warning-dismissing failure handler on every commit (R235);
  Syncora inserts are range-checked, screenshotted and logged (R236).
""")
append(SL, """
## Pacific Edge Reef sheets OSB (2026-12-22 roll-in; swarm/LESSONS.md R235, R236, O101-O104; retro/20261221-OSB.md)
- Three hose bibbs with the same instance Mark "HB-1" raised a duplicate-Mark dialog at commit and the call timed out at
  300 s: use Type Mark, and a failure handler on every commit (R235). The rolled-back dry run could not show it.
- Syncora (firm add-in, own MCP): syncora_status, syncora_list_excel_sheets, syncora_insert_excel (named range, "x,y"
  inches, top-left) work; syncora_list_sheets gave no reply on R25. Views are linked and reload from the live workbook;
  a range one row short drops the bottom border (R236). Old sticky placements are removed, the shared schedules stay.
- A sync can wait on "Instance of link needs Coordination Review" past 300 s and still go through: check IsModified.
""")
insert(LS, "| J21 | No plotting or re-filing until Jeremy says so, and not while hand items are open. | Jeremy 2026-12-12, WA17 | → orchestrator prompt |\n", """\
| J22 | Plumbing response letters ("the narrative") skip mechanical energy / energy report comments and keep responses short. | Jeremy 2026-12-21, 24-071 OSB | → response-writer, letter-auditor |
| J23 | Excel general sheets feed Revit through Syncora, not Ideate Sticky. Approved for the Pacific Edge Reef workbooks; ask for other jobs. | Jeremy 2026-12-21, 24-071 OSB | → orchestrator prompt |
| J24 | Models: sonnet agents run Sonnet 5.6 at extra high effort, opus agents Opus 5.6 at medium, the orchestrator Opus 5.6 at extra high. Replaces the low/medium efforts of the 12-11 speed pass (O90) for those agents. | Jeremy 2026-12-22 | → build/gen_agents.py, .claude/settings.json, run_queue ladder, orchestrator prompt |
""")
append(LS, """
## 2026-12-22 roll-in: 24-071 OSB, Reef sheets + letter (retro/20261221-OSB.md)
- R235 Shared callout labels go in Type Mark; every commit has a failure handler that records and dismisses warnings.
  R227 recurred: the rolled-back dry run could not show the dialog. (HB-T2, 300 s timeout)
- R236 Syncora inserts: named range covers the last row and border, screenshot after, one log entry each. (16 inserts, none
  logged; borders cut on several tables)
- O101 Bridge still dead after the dialogs are closed: Revit MCP switch off/on, probe, reconcile, before a restart.
- O102 A set plot's dry run lists blank sheets, placeholders and an unsynced model before filing. O87/O88 recurred. (Transout
  #69 first plot: R-P0.01 blank, riser placeholder, unsynced)
- O103 PDF-only edits are a logged post-export step repeated on every replot. (stamp date, 13 sheets)
- O104 Gaps from verify_gaps.py are verified before the sync; an ordered sync goes ahead with the gap logged. O100
  recurred: 2 of 17 model writes had a verify.json (the run started before the tool existed).
- Q33 Every letter statement is matched to the exact PDF being filed. Extends P9/O86. (water riser, stamp date, R-P0.01)
- Rolled into: scripter-revit, script-checker, revit-writer, letter-auditor, response-writer, revit-conventions,
  MARKUP_SWARM_PROMPT sections 1, 8 and 13. Model policy J24 in the generator; fail-cycle prints the effort.
- Open, Jeremy decides: does "skip dry runs" also cover deletes and geometry? R54 says never skip; writers did it three
  different ways (SET-T1, NAM-T1, RMV-T2/T3). Suggested: skip only for renames, parameter sets and grouping.
- Open: O102 checks in a library plot script; a revit_cs_check lint for R235.
- Files: build/lessons_2026-12-22.py; backup build/backup_2026-12-22/.
""")

print("changed:", sorted(set(changed)))
