"""One-off: roll in the 24-071 VCB and 24-024 B17 retros on 2026-12-11.

Sources: retro/20261210-VCB.md P1-P9, retro/20261210-B17.md P1-P10.
New: O81-O88, R197-R202. Open (not rolled): make_task.py (B17 P10, closes O77), export-visual-sheet.cs sheet list
(VCB P9, needs Jeremy's 3-sheet test), pdf_set_check.py (O74).
Idempotent: insertions skip when their first line is present. Text inserted into gen_agents*.py lands inside
f-strings: no braces, no backslashes.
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


G = "build/gen_agents.py"
P67 = "build/gen_agents_p67.py"
UP = "build/gen_agents_upgrade.py"
CS = "build/gen_agents_cscheck.py"
SK = "claude/skills/revit-conventions/SKILL.md"
SL = "claude/skills/revit-conventions/references/scripting-lessons.md"
MK = "MARKUP_SWARM_PROMPT.md"

# ============================================================ revit-scout
insert(G, "  them (R133).\n\n{harden_scout(\"revit\")}\n", """\
- 2026-12-11 (24-071 VCB + 24-024 B17; LESSONS R198/R200-R202/O83/O87):
  * Delete tasks (R198): per target id a read-only probe of GetDependentElements with class, category, OwnerViewId
    and, for viewports, SheetId/ViewId, so the spec lists every cascade class before the first dry run.
  * "Fixtures of building X" counts (R200): count each route the script will use separately (host Level id,
    FAMILY_LEVEL_PARAM, SCHEDULE_LEVEL_PARAM fallback, nested) and list any extra schedule with the same name prefix.
  * Copy-sheet tasks (R201): per target building, its title-block FAMILY and that family's type names, and the type
    each reference sheet uses; flag a sheet on an older title-block family or an odd page width.
  * Link view tasks (R202): the arch link's plan views as (name, level, ProjectElevation), duplicates and double
    spaces shown; roof and basement named explicitly. Quote the earlier run's override table if one exists.
  * Revision-row tasks (O83): every revision's number as printed, date, description (case as stored), sequence id,
    issued flag; the bulletin/issue named in the request either matches a revision or is reported "does not exist".
  * Plot pre-flight (O87), before the FIRST plot of a set: per sheet Sheet Issue Date, every TextNote matching a date
    or a "SET" / "PROGRESS" banner, title-block family + page size, and sheets with no viewport/schedule/note (blank).
    Report only; never fix.
""", before=True)

# ============================================================ scripter-revit
insert(G, "         is FAIL. A task built from a HAND line starts with the script's read-only find mode (R193).\n", """\
       * 2026-12-11 (24-071 VCB + 24-024 B17, LESSONS R197-R201):
         Revision numbers (R197): to print a given number between existing revisions, one new single-value
         alphanumeric RevisionNumberingSequence per number (list ['3']), reused if it exists; never add to a shared
         sequence (it renumbers every revision on it). Dry run returns every revision's printed number before/after
         (only the target may change). A sequence assignment from none (-1) cannot be restored: cleanup says HAND.
         Delete cascades (R198): accept a cascade id by RELATIONSHIP (viewport whose SheetId is a deleted sheet or whose
         ViewId is a deleted schedule; element owned by a deleted sheet/view), not a class list from memory; any
         other id is NO_GO naming its target. Markers (R199): every edit after a NO_GO/FAIL bumps the line-1 marker
         (v<n+1>); one marker = one sha. Counts (R200): count by the same routes the scout counted, report each.
         Title blocks (R201): the type must exist in the TARGET sheet's family; on a miss the dry run prints the
         available types of EVERY family in one capped line (R59). Exports take the sheet list or prefix and return
         the count in the dry run, never an "expected failure" call to learn it.
""")

# ============================================================ revit-writer
insert(G, "  get_project_info health=true can fail \"no matching request marker\" on a working bridge: use the compact call.\n", """\
- 2026-12-11 (24-024 B17 + 24-071 VCB; LESSONS O82/O84/R199):
  * Add-in fault (O82): compile errors that name a missing add-in assembly (IdeateSticky.dll, any non-script DLL),
    or a known-good one-line script that also fails to compile = environment fault. Stop, no debug cycle; report
    "add-in fault: restart Revit" with the error. After the restart: one-line probe (Title), read-only reconcile.
  * One section per attempt in <task>.write.log.md (request id, script path, sha, line-1 marker, created ids);
    write.json is the LAST attempt and its ids equal that section (O84). Two dry runs with the same marker and
    different sha = stop and ask for a bumped marker (R199).
  * EXP-* / visual export tasks come to you, never to revit-scout (the read-only guard blocks Document.Export).
""")

# ============================================================ verifier
insert(G, "- Your reply: the status (PASS / PASS_API_ONLY / FAIL) and the list of failed item ids. Nothing else.\n", """\
- 2026-12-11 (VCB + B17; LESSONS O85): every write task gets a verify.json, PASS_API_ONLY included (VCB: 3 files for
  15 tasks). An "unchanged" item checks the baseline value in expected.json; with none write "needs a baseline" and
  name what the planner should have captured.
""", before=True)

# ============================================================ script-checker
insert(CS, "Severity: blocker = would change the wrong thing, change something in a dry run, not compile, or leave a partial\n", """\
- 2026-12-11 (VCB GEN-T5, B17 GAS-T1; LESSONS R199/O84/O85): the line-1 marker names THIS task id (an old id after a
  rename = major) and its version differs from the last marker in <task>.write.log.md when the sha differs (same
  marker, new bytes = major: GEN-T5 ran four scripts as "v1"). An expected.json item saying "unchanged" / "no change
  to X" with no baseline value = major (the verifier cannot prove it).
""", before=True)

# ============================================================ script-debugger
insert(UP, "NOT FOUND: grep the revit-api references/db-b-c.md for \" NAME = \" (R58).\n", """\
2026-12-11 (B17 + VCB; LESSONS O82/R199/R198/R200): compile errors that name a missing add-in DLL (IdeateSticky.dll)
are not a script cause: return "add-in fault: restart Revit", no new version (O82). Every fixed version bumps the
line-1 marker and writes its own <task>.debug.c<n>.json (R199); a third NO_GO on one task goes to the R100 ladder or
to Jeremy, never a silent fourth edit. A cascade NO_GO is fixed by relationship acceptance (R198); a count NO_GO
with the same logic is a spec question for the orchestrator, not a new script (R200).
""")

# ============================================================ visual-verifier
insert(UP, "   not close a VIS task.\n", """\
   2026-12-11 (B17 + VCB; LESSONS O83/O85/O87/O88): revision-row tasks are judged on a crop of OUR printed title
   block rows (number, date, description as printed: the title block may print capitals), not the API read-back.
   A plotted set gets <run>.batch.visual.json: page count, sheet number per page, page size, bookmarks, the required
   banner / issue date per page, no blank pages. A replot after Jeremy's edits lists the pages that differ from the
   previous PDF (O88).
""")

# ============================================================ revision-planner
insert(P67, "- Anything you classified with low confidence goes under Open questions; plan only the confident changes.\n", """\
- 2026-12-11 (24-024 B17 + 24-071 VCB; LESSONS O81/O83/O85/O86/R197/R200/R202):
  * The issue named in the request (bulletin, WA, revision) must match a model revision or the other discipline's
    latest Transout set before any task id or file name uses it; no match = Open question (B17 was Bulletin 14/WA18).
  * Matching another discipline's revision rows: a row table (number, date, description, case as printed) from
    their PDF beside ours, every difference (including probable errors in their set) an Open question for Jeremy;
    numbers between existing ones use single-value sequences (R197); any later text change is its own task.
  * Counts in expected.json carry the scout's route split (R200); "unchanged" items carry the baseline value
    (sheet/template/schedule counts, neighbouring ids, revision texts, cloud counts) (O85).
  * A task repeating an earlier run's operation copies that run's override table into task.json "change" (R202).
  * Narratives/letters are the LAST task, reading every value from verified manifests (O86).
""", before=True)

# ============================================================ revit-conventions SKILL summary + scripting-lessons
insert(SK, "  port 8080 is shared by Revit 2025 and 2026: check its owner after Jeremy opens a Revit (O78).\n", """\
  2026-12-11 (VCB/B17): revision numbers via single-value sequences (R197); delete cascades accepted by relationship
  (R198); bump the marker on every edit (R199); counts by route (R200); title-block type from the target family
  (R201); link plan views listed by level (R202); add-in DLL compile errors = restart Revit, not a debug (O82).
""")

append(SL, """
## Bahia/Seas/Lobby DD sets VCB + Paseo B17 (2026-12-11 roll-in; swarm/LESSONS.md R197-R202, O82; retro/20261210-VCB.md, retro/20261210-B17.md)
- Revision numbers (R197, B17-REV-T6): print '3' and '4' between existing rows with two single-value alphanumeric
  sequences 'B3' ['3'] and 'CS4' ['4']; the shared 'RFI044' sequence (5/10/12/14) was not touched. Dry run lists
  every printed number before/after. Assigning a sequence to a revision that had none (-1) cannot be undone: HAND.
- Delete cascades (R198, VCB-GEN-T5, 4 dry runs): 'Blank' viewports with owner -1 on deleted schedules and
  sheet-internal viewports were found one round at a time; accept by relationship (viewport SheetId/ViewId in the
  deleted set, OwnerViewId in the deleted set) and probe GetDependentElements at the scout.
- Markers (R199): GEN-T5 sent four different scripts as "// VCB-GEN-T5 v1"; one marker per sha.
- Counts by route (R200, VCB-GEN-T2): Bahia fixtures 145 = 82 by FAMILY_LEVEL_PARAM + 63 hosted matched by
  SCHEDULE_LEVEL_PARAM; the expected 80-90 counted one route.
- Title-block type (R201, VCB-GEN-T1): 'VERTICAL Standard Finish Floor - NO NOTES' missing in 'RDC Title Block Arch
  E1_BAHIA & LOBBY' (each building has its own TB family); 'GENERAL Blank' exists.
- Link plan views (R202, VCB-VG-T1): roof/basement have no level-name match: name them ('PROPOSED FLOOR PLAN - BAHIA
  & COAST ROOF PLAN', 'COAST - BASEMENT LEVEL FLOOR PLAN'); reuse the earlier run's override table.
- Add-in fault (O82, B17 12-11): an Ideate update removed IdeateSticky.dll and every send_code compile failed until
  Revit restarted; not a script cause.
""")

# ============================================================ MARKUP_SWARM_PROMPT
insert(MK, "  (check_task.py errors on another prefix); brief the scripter with the final id.\n", """\
  Issue name (O81, B17 12-10): before naming the run, task ids or files after a bulletin/WA/revision, check it
  against the model's revision list (scout) and the other disciplines' latest Transout; no match = one question to
  Jeremy first. A renamed task re-keys script, marker, cleanup, precheck and write.log (O84). Write task.json from
  the schema (task.schema.json), never free-form keys (O26/O77 recurrence: B17-T1 invalid_manifest).
""")

insert(MK, "       multi-building sets bookmark with tools/bookmark_multi.py <in> <out> <sheets.json> <prefix,prefix>.\n", """\
27. 24-071 Bahia/Seas/Lobby DD sets + Reef Tower plots (run 20261210-VCB) and 24-024 Paseo Bulletin 14/WA18 gas
    (run 20261210-B17) (2026-12-11 roll-in, LESSONS O81-O88, R197-R202; retro/20261210-VCB.md, retro/20261210-B17.md):
    a. Add-in fault (O82): compile errors naming a missing add-in DLL, or a known-good one-liner failing, = stop all
       writers, no debug cycle; ask Jeremy to restart Revit (and not to accept add-in updates mid-run); then probe
       Title, reconcile read-only (O31/O43), unsynced hand edits first (O40).
    b. Revision rows matched to another discipline (O83): row table from their PDF vs ours, differences to Jeremy
       before the script, closed by a visual crop of our printed rows; later text changes are logged tasks.
    c. Exports (EXP-*, visual sheets) go to revit-writer, never revit-scout (O39/R65 recurrence).
    d. Verify/visual close every task (O85): verify.json for every write (PASS_API_ONLY included), visual.json for
       every VIS/PDF task and plotted set, before the SYNC after it; "unchanged" items need scout baselines.
    e. Narrative/letter last (O86): build it after the matrix/revision tasks verify, every value read from verified
       manifests; a rebuilt file keeps the old one in output/backup and the old-name file is marked superseded.
    f. Plot pre-flight (O87): before the FIRST plot of any set, a read-only scout table per sheet (issue date, date /
       banner TextNotes, title-block family + page size, blank sheets); differences from the set's issue name/date,
       odd sizes and blank sheets go to Jeremy BEFORE the plot is filed (Reef Tower was plotted 3x: banner, date, blank).
    g. Replot after Jeremy's hand edits (O88): read-only reconcile of what changed, SYNC A with his edits, plot,
       then a page diff vs the previous PDF naming the changed pages; previous plots to <folder>_prev<n> first (O16).
    h. Three NO_GO rounds on one task = R100 ladder or Jeremy, never a silent fourth edit (R199).
""")

# ============================================================ LESSONS.md
append("LESSONS.md", """
## 24-071 Bahia/Seas/Lobby DD sets + Reef Tower plots, run 20261210-VCB (retro/20261210-VCB.md)
- R198 A delete task accepts cascade ids by RELATIONSHIP (viewport whose SheetId is a deleted sheet / ViewId a deleted
  schedule, element owned by a deleted sheet or view); the scout probes GetDependentElements per target first. Extends
  R164. (GEN-T5: 4 dry runs, 'Blank' viewports owner -1 found in round 3)
- R199 Every edit after a NO_GO/FAIL bumps the line-1 marker (one marker = one sha) and writes debug.c<n>.json;
  script-checker flags a same-marker/new-sha script; 3 NO_GO rounds -> R100 or Jeremy. Extends R117/R57/R70.
  (GEN-T5: four scripts as "v1", no debug file)
- R200 Expected counts "of building X" are counted by every route the script uses (FAMILY_LEVEL_PARAM, host level,
  SCHEDULE_LEVEL_PARAM fallback), split in expected.json; an out-of-range count with the same logic is a spec
  question, not a re-run. (GEN-T2: 145 = 82 + 63 vs expected 80-90)
- R201 Copy-sheet specs name a title-block type that exists in the TARGET sheet's family (each building has its own
  family); the dry run prints all families' types on a miss. Extends R91. (GEN-T1 D1 failed=24)
- R202 Link view tasks: the scout lists the arch link's plan views by (name, level, ProjectElevation); roof/basement
  named; a repeated operation reuses the earlier run's override table. Was VCL retro P4 (not rolled in). (VG-T1 roof
  candidates=0 again)
- O87 Plot pre-flight before the FIRST plot of a set: read-only per-sheet table (issue date, date/banner TextNotes,
  title-block family + page size, blank sheets) to Jeremy before filing; export scripts return the count in the dry
  run (no "expected failure" call). Extends J11/Q25/O74. (Reef Tower plotted 3x)
- O88 Replot after Jeremy's hand edits: reconcile read-only, SYNC A, plot, page diff vs the previous PDF naming the
  changed pages; old plots to _prev<n>. Extends O40/O16. (PDF-T1 x3, edits unsynced at plot time)
- O85 (shared with B17) verify.json for every write task, visual.json for every VIS/PDF task and plotted set, before
  the following SYNC; "unchanged" items carry scout baselines. Extends O79/R166/R85. (VCB: 3 files for 15 tasks)
- Open: export-visual-sheet.cs taking a sheet list (P9: 12 bridge calls for 6 sheets) after a 3-sheet test for
  stale replies (Jeremy).

## 24-024 Paseo Bulletin 14 / WA18 Bldg C West gas, run 20261210-B17 (retro/20261210-B17.md)
- O81 Check the requested issue (bulletin/WA/revision) against the model's revision list and the other disciplines'
  Transout before naming the run, ids or files; no match = one question to Jeremy. (Run named Bulletin 17; scouts
  said "does not exist"; real issue Bulletin 14 / WA18)
- O82 Compile errors naming a missing add-in DLL (IdeateSticky.dll after an Ideate update) or a known-good one-liner
  failing = environment fault: stop, no debug cycle, Revit restart, probe, reconcile. Extends O78. (12-11 16:20)
- O83 Matching another discipline's revision rows: row table from their PDF vs ours, differences (incl. their
  probable errors) to Jeremy before the script; evidence is a crop of OUR printed rows; later text edits are logged
  tasks. Extends J1/R53/Q30. (REV-T4 'Bulletin 14' silently back to upper case)
- R197 A specific revision number between existing ones = one single-value alphanumeric numbering sequence per number;
  never add to a shared sequence; an assignment from none (-1) cannot be restored (HAND). Extends R66/R173/R176.
  (REV-T6: B3, CS4)
- O84 A renamed/re-issued task re-keys script file, line-1 marker, cleanup, precheck; write.log has one section per
  attempt; write.json = last attempt. Extends O54/O66/R53/R70. (B17-T1 -> B17-GAS-T1 log/write.json disagree)
- O86 Narratives/letters are built last from verified manifests; a rebuild keeps the old file in backup and marks
  the old-name file superseded. Extends O45/P7. (narrative rebuilt after 8" W.C. and the bulletin rename)
- Recurrences (no new rule): O39/R65 export sent to the scout; R117 unlogged version bumps; O26/O66/O70/O77 hand-typed
  task.json (B17-T1 invalid_manifest).
- Open: tools/make_task.py (schema-valid task.json + expected.json skeleton; would close O77).

## 2026-12-11 roll-in: VCB + B17 retros (Jeremy: "roll in agent changes and push to git")
- Rolled into: revit-scout (R198/R200-R202/O83/O87), scripter-revit (R197-R201), revit-writer (O82/O84/R199, exports),
  verifier (O85), script-checker (R199/O84/O85), script-debugger (O82/R199/R198/R200), visual-verifier
  (O83/O85/O87/O88), revision-planner (O81/O83/O85/O86/R197/R200/R202), revit-conventions SKILL.md + scripting-lessons,
  MARKUP_SWARM_PROMPT Step 0 (O81/O84) and 27 a-h.
- Open: make_task.py (O77), export-visual-sheet.cs sheet list (Jeremy's test), O74 pdf_set_check.py, O76, O78 port 8081,
  R194; KRD (26034, paused) has no retro yet.
- Files: build/lessons_2026-12-11.py; backup build/backup_2026-12-11/.
""")

print("changed:", sorted(set(changed)))
