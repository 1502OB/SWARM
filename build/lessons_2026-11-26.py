"""One-off: roll in the 24-071 Ocean South move retro (run 20261125-OSM, retro/20261125-OSM.md P1-P13) on 2026-11-26.

New LESSONS: R135-R143, O58-O60 (R143 = P13 view range on a level that exists with another elevation).
Targets: scripter brief (gen_agents.py), revit-writer + verifier briefs (gen_agents.py), visual-verifier brief
(gen_agents_upgrade.py), revision-planner brief (gen_agents_p67.py), revit-conventions SKILL.md + scripting-lessons,
MARKUP_SWARM_PROMPT.md item 24, LESSONS.md status block.
Idempotent: every insertion is skipped when its first line is already present.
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


# ============================================================ scripter brief (gen_agents.py)
G = "build/gen_agents.py"
insert(G, "         group type 'Setback (Don't Delete) 2' surfaced only after commit).\n", """\
       * 2026-11-26 (OSM, LESSONS R135-R143; 24-071 Ocean South move 20261125-OSM, scripting-lessons "Ocean South move OSM"):
         start from the previous move's FINAL scripts (library/revit/ or the run's last versions), not its first ones.
         Duplicate Types (R135): every cross-document CopyElements script subscribes UIApplication.DialogBoxShowing and
         answers Dialog_Revit_PasteSimilarSymbolsPaste (or a message with "already exist but are different") with
         OverrideResult(1) = keep destination types, counts auto_ok in the return, logs every other dialog (unknown in a
         dry run = NO_GO) and unsubscribes in finally; Jeremy never clicks it.
         Levels (R136): CopyElements of Levels/Groups also copies the scope boxes they reference: copy per kind, scope
         boxes first, diff new volume elements per call, re-point or clear the level's Scope Box, delete strays in the
         same transaction; log a failed copy-all's exception message. Copy the host GRIDS with the levels (R142).
         Viewports (R137): after copying a drafting/legend/schedule view, Regenerate before Viewport.Create, null-check
         with one retry, one SubTransaction per non-plan viewport (failure = HAND line, failed stays 0).
         Crops (R138): find a plan view's crop region element by FilteredElementCollector(document, view.Id) +
         OST_CropBoundary, else the id-set difference with CropBoxVisible off/on after Regenerate, never
         GetDependentElements; log each strategy's count.
         Schedules (R139): move sticky/text schedules by CopyElements of the ViewSchedule, then
         ScheduleSheetInstance.Create at the source point and delete the old one; never rebuild header cells; count
         placements through ScheduleSheetInstance (GetAllPlacedViews misses them).
         Sheet/view parameters (R128 extended): one resolver in every script: exact case, else the single
         case-insensitive match bound to the category, else NO_GO; report the resolved name.
         View ranges (R143): set a range copied by level name only if the absolute elevations still satisfy
         top >= cut >= bottom >= depth; each view in its own SubTransaction with readback; a throw = HAND with both elevations.
         Every script that changes settings writes a full-precision restore.json before its Transaction and its cleanup
         restores from it (a no-op cleanup fails precheck).
""")

# ============================================================ revit-writer brief (gen_agents.py)
insert(G, "  (script or expected.json changed) is NOT_RUN \"precheck stale\": the orchestrator re-runs script-checker, never you.\n", """\
- 2026-11-26 (OSM; LESSONS R135/R142/O59): cross-document copy scripts answer the Duplicate Types dialog themselves
  (return line 'dlg auto_ok=<n> ids=[...]'): an id marked LEFT or unknown in a dry run is NO_GO. 'Grid is slightly off
  axis' warnings appear only after commit when grids are copied: report post-commit warnings by description and
  compare with the source model's count, not with 0. The gate's precheck must list every file you send (script AND
  cleanup); after a tools/ change the whole queue needs fresh prechecks (exit 3): report NOT_RUN, never patch it.
""")

# ============================================================ verifier brief (gen_agents.py)
insert(G, "- Your reply: the status (PASS / PASS_API_ONLY / FAIL) and the list of failed item ids. Nothing else.\n", """\
- 2026-11-26 (OSM; LESSONS R140): for a sheet/view move compare CONTENT per viewport against the source, not counts:
  schedule header + body cell text, owned element count per view, grid names per view, link LinkedViewId and visible
  categories. An item checked by counts only is null "PASS_COUNTS_ONLY: content not compared" (the OSM API verifies
  passed while 16 P0 sheets printed empty schedules).
""", before=True)

# ============================================================ visual-verifier brief (gen_agents_upgrade.py)
U = "build/gen_agents_upgrade.py"
insert(U, "   horizontally (a copy that kept a vertical source's rotation is a FAIL).\n", """\
   2026-11-26 (OSM; LESSONS R140): inspect EVERY sheet you are given individually (never "FAIL by expectation" or
   "not inspected"); for a move, check that every viewport frame has its content (schedules, legends, notes print
   text, not empty frames) before judging line weights.
""")

# ============================================================ revision-planner brief (gen_agents_p67.py)
P = "build/gen_agents_p67.py"
insert(P, "  \"Village move VSM\".\n", """\
- 2026-11-26 (OSM; LESSONS O58/R141/R140): at the gate list, per sheet group, the links/background models its views
  show in the source and the model geometry (pipes, fixtures, rooms) it needs; a group that needs links the target will
  not have, or geometry that is not copied, is excluded or marked "views only, cannot match" BEFORE any script (OSM
  built 10 site sheets, then deleted them). Plan the first source-vs-target PDF compare right after sheets + annotation,
  before view graphics and cleanup. A scout's root cause is a hypothesis: plan a read-only measure of the named
  settings on the exact views before a fix task (OSM-FIX-S2 blamed a missing LinkedViewId that was not missing).
""")

# ============================================================ revit-conventions skill
S = "claude/skills/revit-conventions/SKILL.md"
insert(S, "  any sheet (R125-R134).\n", """\
  2026-11-26 (OSM, R135-R143): cross-document copies auto-answer Duplicate Types (OverrideResult(1)); copy scope boxes
  and host grids with the levels; copy sticky schedules as ViewSchedules; compare a moved set with the source PDFs
  right after the sheets are built, by content not counts; checklist additions in scripting-lessons "Ocean South move OSM".
""")

SL = "claude/skills/revit-conventions/references/scripting-lessons.md"
append(SL, """
## Ocean South move OSM lessons (2026-11-26 roll-in; swarm/LESSONS.md R135-R143, O58-O60; run 20261125-OSM, PLMB-24220-R25 -> OCEANSOUTH)
- Duplicate Types (supersedes the R125 'Jeremy clicks OK' wording): subscribe UIApplication.DialogBoxShowing for the
  whole run; DialogId Dialog_Revit_PasteSimilarSymbolsPaste (or message "already exist but are different") ->
  OverrideResult(1) (keep destination types); count auto_ok; log others; unknown in a dry run = NO_GO; unsubscribe in
  finally. OSM: auto_ok=6 on LOAD, 0 timeouts (Village had 4) (R135).
- CopyElements of Levels (and Groups) drags in the scope boxes they reference as new elements: copy per kind, scope
  boxes first, diff new volume elements per call, re-point/clear the level Scope Box, delete strays; record a failed
  copy-all's message; expected.json lists only the scope boxes the copied views use (R136).
- Viewport.Create returns null (no throw) for a view just copied across documents: Regenerate, null-check, retry once,
  one SubTransaction per non-plan viewport, failure = HAND line (R137).
- Crop region element of a view made in the same transaction: GetDependentElements returns 0; use a view-scoped
  collector (OST_CropBoundary) or the id-set difference with CropBoxVisible off/on after Regenerate; log each count (R138, amends R23).
- Sticky/text schedules: CopyElements the ViewSchedule, place a new ScheduleSheetInstance at the source point/rotation,
  delete the old; rebuilding lost every header cell's text (49 schedules, 16 P0 sheets printed empty frames).
  GetAllPlacedViews misses ScheduleSheetInstances (R139, amends R96).
- Verify content, not counts: per viewport schedule cell text, owned element counts, grid names, link settings; and
  run the first source-vs-target PDF compare right after sheets + annotation, before view graphics/cleanup (R140).
- A scout's root cause is a hypothesis: measure the named settings on the exact views before scripting a fix; a
  measurement beats a digest (OSM-FIX-S2 'missing LinkedViewId' was wrong) (R141).
- Copy host grids in LOAD (checklist item 2) on the source workset name; 'Grid is slightly off axis' warnings show
  only after commit: compare with the source count (R142).
- View range copied by level name onto a level with another elevation can be invalid: check top>=cut>=bottom>=depth
  with absolute elevations; per-view SubTransaction + readback; throw = HAND with both elevations (R143, extends R133).
- Gate (O58): per sheet group list the links and model geometry its views need; site/overall sheets showing other
  buildings' links, isometrics/risers/enlarged pipe views cannot match in a sheets-and-views move.

Cross-document sheet move checklist additions (OSM):
17. Duplicate Types auto-OK handler in every copying script (R135).
18. Scope boxes and host grids copied with levels; stray scope boxes deleted (R136/R142).
19. Sticky schedules copied as ViewSchedules, never rebuilt (R139).
20. Links/geometry each sheet group needs settled at the gate; groups that cannot match are excluded (O58).
21. First PDF compare after sheets + annotation; verify by content (R140).
22. Settings-changing scripts write a full-precision restore.json; cleanup restores from it.
""")

# ============================================================ orchestrator prompt
M = "MARKUP_SWARM_PROMPT.md"
append(M, """24. 24-071 Ocean South move, run 20261125-OSM (2026-11-26 roll-in, LESSONS R135-R143, O58-O60, retro/20261125-OSM.md):
    a. Run start (O59/O60): one codeFile probe after confirming tools/patch_revit_mcp.py --codefile-only --check (a
       missing patch needs Jeremy's /mcp reconnect); list the tools the run needs (ArtifactData, Agent, Write, ChatGPT)
       and ask Jeremy once to add missing allow rules with /permissions (never edit settings files yourself: the
       classifier refuses it). Prechecks record script AND cleanup. Do not edit tools/ or hooks mid-run; after any
       toolchain change re-run every queued precheck in one batch before the next writer.
    b. Gate (O58): per sheet group, the links and model geometry its views need; exclude or mark "cannot match" before
       scripting (site sheets needing other links; isometrics/risers without pipes).
    c. Plot early (R140): first source-vs-target PDF compare right after sheets + annotation, before view graphics,
       cleanup and more syncs; verify content, not counts.
    d. Root causes (R141): a scout digest is a hypothesis; a measure script on the exact views decides before a fix task.
    e. Workflows: when Jeremy asks for a workflow, put the serial Revit chain (writers, verifier, revit-ops sync,
       exports) in pipeline order with the offline prechecks/visuals in parallel; a failed cached step replays on
       resume, so change that step's prompt to force a re-run.
""")

# ============================================================ LESSONS.md status block
L = "LESSONS.md"
append(L, """
## 2026-11-26 roll-in: OSM retro (24-071 Ocean South move 20261125-OSM)
- R135-R142, O58-O60 above plus R143 (view range on a level that exists with another elevation: check absolute
  elevations, per-view SubTransaction, HAND with both elevations; OSM-VG-T1 A2) rolled into: scripter (R135-R139,
  R142-R143, R128 resolver, restore.json), revit-writer (R135/R142/O59), verifier (R140), visual-verifier (R140),
  revision-planner (O58/R140/R141), revit-conventions SKILL.md + scripting-lessons "Ocean South move OSM" (checklist
  17-22), MARKUP_SWARM_PROMPT 24 (O59/O60/O58/R140/R141, workflows).
- Open: real cause of the 9 Reef Tower plan differences (arch link version?) and the ~100 missing section/callout
  markers; R125 'Jeremy clicks' wording is superseded by R135.
- Files: build/lessons_2026-11-26.py.
""")

print("changed:", *changed, sep="\n  ")
