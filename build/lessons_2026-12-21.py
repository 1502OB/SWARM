"""One-off: roll in the 24-071 PKP run (parking PC2, 2026-12-15..17) and Jeremy's 12-16 working rules on 2026-12-21.

Sources: retro/20261215-PKP-A.md, retro/20261215-PKP-B.md, the in-session LESSONS section, memory feedback notes.
Part B's R240-R247 / Q35 / O110 were renumbered R227-R234 / Q32 / O100; the in-session "J13" (taken) is J16.
Built alongside: O98 hook + generator lookup, O99 lints L17-L19, tools/verify_gaps.py, library/revit/export-view-images.cs.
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

# ============================================================ superseded rules, changed in place
replace(G, "Annotation with a dry-run clash (R191) is NOT created in the real run: it stays on the HAND list in\n"
           "         write.json.",
        "Annotation with a dry-run overlap IS created and the overlap reported (J17 replaces R191): a small\n"
        "         follow-up move fixes it from a screenshot; fit or overlap is never a NO_GO.")
replace(G, "     - Source model (R92): when the detached arch document is not open, fall back to the loaded link\n"
           "       (RevitLinkInstance.GetLinkDocument, identity transform checked) and say which one was used.",
        "     - Source model (R92, narrowed by R229): routing and edit scripts never call GetLinkDocument; link coordinates\n"
        "       come from the scout. Only a scout, or a cross-model copy task planned that way, reads the link document\n"
        "       (identity transform checked, say which one was used).")
replace(SK, "annotation that clashes in the dry run is not created;",
        "annotation that overlaps in the dry run is created, reported and moved after (J17, was R191);")
replace(SL, "- Clashing annotation is not created (R191,",
        "- SUPERSEDED 2026-12-16 by J17 (create, report the overlap, then move). Was: clashing annotation is not created (R191,")
replace(SL, "- Reading the arch model: when the detached arch document is not open, fall back to the loaded link",
        "- Reading the arch model (scouts and planned cross-model copies only, R229): when the detached arch document is not open, fall back to the loaded link")
replace(MK, "- Visual checks (export protocol, the only one):\n",
        "- Visual checks [J19, Jeremy 2026-12-16: \"do not plot, check screenshots to save time\"]: Revit checks use PNG\n"
        "  screenshots of the changed sheets/views from library/revit/export-view-images.cs (one revit-writer export stage,\n"
        "  several views per call), not PDF plots and no check-plot sets. The PDF protocol below is for plots Jeremy asked\n"
        "  for and for AutoCAD.\n"
        "- Plot / export protocol (the only one):\n")
replace(MK, "verifier per task and ONE batch visual pass (visual-verifier batch mode) on the final plot set of the batch,\n"
            "  exported once per affected sheet;",
        "verifier per task and ONE batch visual pass (visual-verifier batch mode) on one screenshot per affected sheet\n"
        "  (AutoCAD: the final plot set);")
replace(MK, "- SYNC B right after each verifier-PASS batch (never after a FAIL) [O35].",
        "- SYNC B right after each verifier-PASS batch (never after a FAIL) [O35]. Only when a write of ours is unsynced:\n"
        "  never right after Jeremy reopens the model, and a sync he asked for before a restart is void [J18]. Before the\n"
        "  sync run `python tools/verify_gaps.py <manifests> <PREFIX>`; name any gap in STATUS.md [O100].")
replace(MK, "- Done means plotted: before telling Jeremy a batch is finished, plot EVERY sheet it touches (or the whole issue)\n"
            "  and review it yourself with",
        "- Done means seen: before telling Jeremy a batch is finished, every sheet it touches has a reviewed screenshot.\n"
        "  Plot or file a set only on his word, never while hand items are open [J21]. When he asks for the plot, plot EVERY\n"
        "  sheet of the issue and have it reviewed with")

# ============================================================ revit-scout
insert(G, "    viewport outline vs the schedule extents, and whether the legend row belongs to a schedule an earlier task commits.\n", """\
- 2026-12-21 (24-071 PKP; LESSONS R211/R217/R231-R234):
  * Schedule tasks (R211): every sheet each schedule is placed on (ScheduleSheetInstance map), and the ViewSchedule id
    next to the ScheduleSheetInstance id, labelled (R217: one was used as the other).
  * Routing tasks (R231): footprints of stairs, shafts and walls near the route, from the model, not a screenshot.
  * Every Z is labelled with its basis (internal / ProjectElevation or survey); a script uses internal only (R232).
  * Family placement (R233): one existing instance's host type, writable offset parameter, Z and connector positions.
  * Piping systems (R234): each PipingSystemType with its SystemClassification ("22 wst__V - VENT" is Sanitary).
  * Free areas on a sheet are read from a screenshot; viewport outlines miss the title block's inner border (R218).
""")

# ============================================================ scripter-revit
insert(G, "         never rely on the return for cleanup ids or exact numbers.\n", """\
       * 2026-12-21 (24-071 PKP, LESSONS J17/R211-R234; scripting-lessons "Pacific Edge parking PKP"):
         Place, then adjust (J17): the first script is minimal (create + place + core data). Fit, overlap, widths, merges
         and styles are reported and fixed in small follow-up edits; an optional step that throws is skipped and reported.
         Shared schedules (R211/R213): list every placement; NO_GO when one is outside the run's sheets unless task.json
         allows it, or when none is on the run's sheets. Cells are found by row label + column header, never by index
         (R212); a value often sits twice (equipment row + check block). A copied template schedule: dump every
         non-empty cell to the ids_file and set, clear or list each one (R214/R222). Report cell text length vs column
         width and shorten or grow in the same write (R223).
         Baselines (R220): "before" counts and id lists are captured by THIS script just before its transaction with the
         collector the verifier will use, and saved to a file; scout counts are not baselines.
         New elements (R224/R232): the dry run lists per element the target viewports that will show it and its sheet
         XY, its workset (R219) and its Z as level name (ProjectElevation) + offset; a Z outside the named levels' band
         is NO_GO. A family is probe-placed once in a rolled-back SubTransaction first (R233).
         NO_GO text (R225): stage, observed ids, names and counts; compare id sets, never bare counts.
         Commit (R227/R228): skip grouped annotation (GroupId set) as HAND, since a rolled-back dry run does not prove
         commit; gather ids before Commit; after it, measuring runs in its own try and returns "COMMITTED, measure failed"
         with the ids_file, never FAILED.
         Hangs (R229): no GetLinkDocument, failure handlers capped at 3 rounds, routing scripts with a time budget (60 s).
         Systems (R234): assert name AND classification; leave an OtherPipe connector unconnected (it retypes the pipe).
         Delete gates (R226): dependents of the target minus dependents of the kept element, never sheet-wide seeds.
""")

# ============================================================ revit-writer
insert(G, "  file, never from the capped return.\n", """\
- 2026-12-21 (24-071 PKP; LESSONS R230/R228/J19): send the real run only if the dry run has failed=0 and every skip is
  listed as HAND/skip in expected.json; otherwise NO_GO with the skip reasons (QA-T5, EZ-T5). A return "COMMITTED,
  measure failed" is status success with the failed measure in the log: never re-run it. Screenshots for visual checks
  use {LIBRARY}/revit/export-view-images.cs (several sheets/views per call); PDFs only for a plot Jeremy asked for.
""")

# ============================================================ verifier
insert(G, "  writer's ids_file when the write log names one (O95).\n", """\
- 2026-12-21 (24-071 PKP; LESSONS R220/R221/R216): "unchanged" items use the baseline file the write script saved, not a
  scout count. Schedule items: find the row by its label and the column by its header, read the WHOLE row, and check the
  old value is gone from the schedule (R39-T1 passed while the pump rows still printed 100 GPM). '<name> InternalN'
  ViewSchedules made by a second placement are expected. Always leave valid JSON (R34-T1.verify.json did not parse).
""")

# ============================================================ script-checker
insert(CS, "  to X\" with no baseline value = major (the verifier cannot prove it).\n", """\
- 2026-12-21 (24-071 PKP; LESSONS J17/R211/R212/R225-R229): major = a NO_GO or rollback for fit or overlap of placed
  notes, tags or schedules (J17); a schedule edit with no placement check (R211) or with cells by fixed index and no
  label check (R212); GetLinkDocument in a routing/edit script or an uncapped failure handler (R229); measuring after
  Commit inside the main try (R228); annotation edits that do not skip grouped elements (R227); a NO_GO without observed
  ids (R225). Lints L17 (Level.Elevation as Z), L18 (link overrides by instance id), L19 (read after Delete) are real
  causes: overrule only with a reason.
""")

# ============================================================ script-debugger
insert(UP, "with the same logic is a spec question for the orchestrator, not a new script (R200).\n", """\
2026-12-21 causes (24-071 PKP): "Changes to groups are allowed only in group edit mode" at commit = grouped annotation
(R227); InvalidObjectException after Commit = the write landed, fix only the measure (R228); a dry run hanging minutes =
link-document reads or an uncapped failure handler (R229, cause not proven); 'Line is too short' = the picker chose the
wrong riser or fitting; a cascade "shared" by two title blocks was the script's own seed list (R226).
""")

# ============================================================ visual-verifier
insert(UP, "   previous PDF (O88).\n", """\
   2026-12-21 (24-071 PKP; LESSONS J19/Q31/Q32): Revit checks arrive as PNG screenshots: Read the PNG, and zoom with
   `python {TOOLS_DIR}/visual_crop.py "<png>" 1 <x0,y0,x1,y1> <task-id> --units frac`; the orchestrator has matched file
   to sheet, you confirm the title block. The brief names changed items with sheet XY, what stays unchanged or unprinted,
   and a control sheet or before image: a defect also on the control is a note, not a FAIL (Q31). Detail you cannot
   resolve, or an element you cannot see, is UNCONFIRMED in "reason" with status "unavailable", not FAIL (Q32). Report
   clipped or "..." cell text (R223) and leftover template text or other-job names (R214/R222).
""")
replace(UP, "You are visual-verifier. Work from the exact PDFs in your brief.",
        "You are visual-verifier. Work from the exact PNG screenshots or PDFs in your brief.")

# ============================================================ revision-planner
insert(P67, "    columns; README queue section); the orchestrator runs `run_queue.py <q> init --from-table` (O94).\n", """\
- 2026-12-21 (24-071 PKP; LESSONS O97/R211/R217/R221/R231-R234/J17):
  * Give ids, not display names, for views, levels and schedules (R217). Schedule items in expected.json are row label +
    column header + value, taken from the request, never from the script's cell map (R221).
  * A schedule placed on other buildings' sheets is an Open question or a duplicate swapped onto our sheet (R211/R214).
  * Routing tasks carry the standing constraints (vertical vents only at walls/columns, no runs over stairs) and the
    scout's footprints; a new kind of routing is one pilot first (R231/J6). A family whose Z cannot be set is a question.
  * Placement is two tasks: minimal place, then adjust from a screenshot (J17).
  * New sets: the full-set text sweep (O97) runs before the plan.
""")

# ============================================================ response-writer
insert(P67, "numbers that need Jeremy. In final mode docx_check.py must report no bracketed text at all.\n", """\
Shared documents (LESSONS J20, Jeremy 2026-12-16): response text that goes into a document others open (the architect's
MEP response file, a letter sent out) follows final mode too: no PENDING or ASSUMED tags and no highlights. Statements
not yet on the sheets go into a separate review list for Jeremy.
""")

# ============================================================ skills
insert(SK, "  (R201); link plan views listed by level (R202); add-in DLL compile errors = restart Revit, not a debug (O82).\n", """\
  2026-12-21 (24-071 PKP): place first, adjust after from a screenshot, never NO_GO on fit (J17/J19); shared sticky
  schedules checked for placements and edited by row label (R211-R214, R221-R223); baselines from the write script (R220);
  a committed write never returns FAILED (R228); no link-document reads or uncapped handlers in write scripts (R229);
  Z printed as level + offset (R232); piping types by name and classification (R234). Details in scripting-lessons
  "Pacific Edge parking PKP".
""")
append(SL, """
## Pacific Edge parking PKP (2026-12-21 roll-in; swarm/LESSONS.md R208-R234, J17-J19; retro/20261215-PKP-A.md, -B.md)
Sticky schedules
- One ViewSchedule sits on several buildings' P0 sheets: map ScheduleSheetInstances before any edit (R211/R213; six edits
  leaked). Parking-only values go in a duplicate swapped onto our sheet; clean every cell of it (R214/R222).
- Find cells by row label and column header (R212); edit the check block too. They do not recalculate: write results (R219).
- A new ViewSchedule header is 1 x 1; InsertColumn leaves column 0 at width 0: grow from live counts, then set every
  header width (R218). A second placement creates '<name> InternalN' schedules (R216).
Title blocks, revisions, views
- Duplicate title block delete: gate on dependents of the target minus those of the kept one; allow a revision-schedule
  viewport with SheetId -1. It works by script (R208 corrected by R226; PKP-R53-T1).
- A letter revision needs a single-value sequence ('B'); print the number in the dry run (R209).
- Tags stay when a view filter hides their pipes: delete by connected system type, not family name (R215).
- Sheet-owned linework is not copied by Duplicate: copy it, without images (R216).
- Get/SetLinkOverrides take the link TYPE id. Grids or colour still printing are often HOST elements (R219).
Pipes and families
- Script-made pipes land on the active workset: set the equipment's workset (R219/R22).
- Z: 25 gas elements were 112.18 ft low and passed; print level (ProjectElevation) + offset (R232).
- Roof drains landed 0.55 ft high with no writable offset after 9 versions: probe one instance first (R233).
- '22 wst__V - VENT' is classified Sanitary; an OtherPipe connector retypes a vent pipe (R234).
- MEP_TAG can exist twice with different GUIDs: compare the parameter by GUID, not name (extends R185).
Runs
- Grouped annotation fails only at commit (R227). Measure after Commit in its own try (R228).
- A 15 min dry-run hang ended in an out-of-memory crash; the version without link reads and with a 3-round handler cap ran
  in 2 s (R229; which of the two caused it is not proven).
""")

# ============================================================ orchestrator prompt (section 13)
insert(MK, "  When the coordinator changes an intended value mid-task, expected.json and CHECK are regenerated together (A74).\n", """\
- PKP (2026-12-21; J16-J21, O97-O100, Q31/Q32, R211-R234):
  Open decisions go on the tracker as questions; what no script can do goes in its manual list (J16). Once Jeremy says
  "stop asking", decide from his earlier answers and log each choice in ASSUMPTIONS_<run>.md (item, decision, precedent, undo).
  At intake of a new set run a full-set text sweep: internal notes, other editions, other jobs, contradictions (O97).
  Placement: write first, then adjust from a screenshot (J17). Visual briefs give sheet XY, what must not change and a
  control image (Q31); a "not visible" finding is confirmed by an API visibility query or a before/after pixel diff
  before any fix task (Q32: GWVIS-T1 spent 4 versions on a misread).
  Verify does not lapse under speed: PKP had no verify.json after QA-T1; run tools/verify_gaps.py before each sync (O100).
""")

# ============================================================ LESSONS
replace(LS, "## 2026-12-15/16 run 20261215-PKP (24-071 parking PC2, R25) - open, not yet rolled in",
        "## 2026-12-15/16 run 20261215-PKP (24-071 parking PC2, R25) - rolled in 2026-12-21 (section below)")
replace(LS, "- J13 Jeremy 12-16: no assumptions", "- J16 (first logged as J13, already taken) Jeremy 12-16: no assumptions")
replace(LS, "3 NO_GOs (v1-v3), nothing landed; parked for hand delete.",
        "3 NO_GOs (v1-v3), nothing landed. CORRECTED by R226: the script route worked the next morning (PKP-R53-T1).")
insert(LS, "Open and unverified items go in a separate internal claims checklist next to the letter. | Jeremy 2026-11-11, 25-076 | → response-writer (final mode), orchestrator |\n", """\
| J16 | Open decisions go on the tracker as questions, even overnight; unfixable items in its manual list. After "stop asking": decide from his past answers and log every assumption with its undo. | Jeremy 2026-12-16, 24-071 PKP | → orchestrator prompt |
| J17 | Place, then adjust: placement scripts write first and report fit/overlap; fix it in small follow-up edits. Never a NO_GO for fit. Replaces R191. | Jeremy 2026-12-16, PKP-EJ-T1 | → scripter-revit, script-checker, revision-planner, revit-conventions |
| J18 | No empty syncs: sync only when a write of ours is unsynced; never right after a reopen; a sync asked for before a restart is void. | Jeremy 2026-12-16, PKP | → orchestrator prompt |
| J19 | Visual checks use screenshots of the changed views/sheets, not PDF plots; no check-plot sets. | Jeremy 2026-12-16, PKP | → orchestrator prompt, visual-verifier, revit-writer (library/revit/export-view-images.cs) |
| J20 | Response text in shared documents is clean: no PENDING/ASSUMED tags or highlights; open statements go in a separate review list. | Jeremy 2026-12-16, PKP | → response-writer |
| J21 | No plotting or re-filing until Jeremy says so, and not while hand items are open. | Jeremy 2026-12-12, WA17 | → orchestrator prompt |
""")
append(LS, """
## 2026-12-21 roll-in: 24-071 PKP (retro/20261215-PKP-A.md, -B.md; part B ids renumbered)
- R220 Verify baselines (counts, id lists) are captured by the write script just before its transaction, with the
  verifier's collector; scout counts are not baselines. Extends O85/R166. (SP-T1/T2/T6/T9 verify FAIL)
- R221 Schedule items in expected.json are row label + column header + value from the request; the verifier reads the
  whole row and checks the old value is gone. (R39-T1 PASS while EJ-1/SP-1 still printed old values)
- R222 A duplicated template schedule: every non-empty cell is dumped, then set, cleared or listed. Extends R214. (R50, P0)
- R223 Cell text length vs column width is reported and fixed in the same write. (R47, R51, EJ-T2, P0-T6)
- R224 The dry run lists which target viewports will show each new element, with sheet XY. R22 recurred. (M1-M4, WH-T2)
- R225 Every NO_GO returns stage, observed ids, names, counts; id sets, not counts. Extends R184/R116. (SP-T5, EJ-T1, R48)
- R226 Corrects R208: the "shared element" was the script's own seed list; both title blocks were deleted by script (R53-T1).
- R227 Grouped annotation fails only at commit: skip GroupId elements as HAND. Limits R99: a rolled-back dry run does not
  prove commit. (QA-T1)
- R228 A committed write never returns FAILED: measure after Commit in its own try. Extends R116/R119. (RD-T1)
- R229 Routing/edit scripts do not read link documents, cap failure handlers at 3 rounds and carry a time budget. Narrows
  R92. (VNT-T3 hang + Revit crash; cause not proven)
- R230 The writer sends the real run only with failed=0 and every skip declared in expected.json. (QA-T5, EZ-T5)
- R231 Routing tasks get stair/shaft/wall footprints and standing constraints before modeling. Extends J6. (VNT-T4, WH-T4)
- R232 Dry runs print Z as level (ProjectElevation) + offset; outside the band = NO_GO. R34 recurred. (GAS-T1, 112 ft)
- R233 Probe-place a family once (host, offset parameter, Z, connectors) before the script. Extends R74/R124. (RD-T1..T5)
- R234 Piping system types are picked by name AND classification; OtherPipe connectors retype pipes. (GW-T2, OE-T2)
- Q31 Visual briefs give sheet XY, expected non-changes and a control image. (R54 v1, R53 v1, LV-T1)
- Q32 "Not visible" is confirmed (API query or pixel diff) before a fix task; unresolved detail = UNCONFIRMED. (GWVIS-T1)
- O98 FIXED: bash_allowlist_guard accepts the letter skill under plugins/synced and skills/synced; gen_agents_p67 looks
  the folder up instead of hard-coding it; 4 guard tests.
- O99 Recurring API lessons became lints in revit_cs_check: L17 Level.Elevation as Z (R34), L18 link overrides by instance
  id (R158), L19 read after Delete (R119). On 951 past scripts they flag 24. A lesson that recurs becomes a lint.
- O100 No verify.json after PKP-QA-T1 (O85 recurred): tools/verify_gaps.py lists writes without a newer verify.json; run it
  before each sync.
- Superseded in place: R191 (J17), R92 (R229), R208 (R226), the per-check PDF export and "done means plotted" (J19/J21).
- Rolled into: revit-scout, scripter-revit, revit-writer, verifier, script-checker, script-debugger, visual-verifier,
  revision-planner, response-writer, revit-conventions SKILL.md + scripting-lessons, MARKUP_SWARM_PROMPT sections 7 and 13.
- 20261218-SGO: one clean task, no findings. 20261221-OSB was live during this roll-in and is not covered.
- Open: export-view-images.cs has compiled but not run live (its source PKP-IMG-T1 did); a crop box for it (Q32); a precheck
  for read-only library exports that stays valid across tasks (O66: screenshots NOT_RUN on EZ-T2/T5/T8).
- Files: build/lessons_2026-12-21.py; backup build/backup_2026-12-21/.
""")

print("changed:", sorted(set(changed)))
