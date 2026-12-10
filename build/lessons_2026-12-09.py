"""One-off: roll in the 24-071 R25 link display (RLV) + POC exhibit lessons on 2026-12-09.

Sources: LESSONS.md section "2026-11-30 run 20261130-RLV" (R158-R163, O65-O68; written in-session 11-30..12-07,
renumbered from O59/O61/O62/O63 which collided with the 11-30 roll-in).
Targets: scripter, revit-scout, revit-writer and verifier briefs (gen_agents.py), revision-planner brief
(gen_agents_p67.py), visual-verifier brief (gen_agents_upgrade.py), revit-conventions SKILL.md + scripting-lessons,
MARKUP_SWARM_PROMPT item 26, LESSONS.md. tools/dialog_check.ps1 got the #32768 menu check (O65) by hand.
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


G = "build/gen_agents.py"

# ============================================================ scripter brief (gen_agents.py)
insert(G, "         LevelId, the reference level or INSTANCE_SCHEDULE_ONLY_LEVEL_PARAM.\n", """\
       * 2026-12-09 (24-071 RLV + POC exhibit, LESSONS R158-R163; scripting-lessons "Link display RLV + POC exhibit"):
         Link display (R158): V/G Revit Links has a TYPE row (RevitLinkType: custom/linked view, on/off) and INSTANCE
         rows; copy GetLinkOverrides/SetLinkOverrides and IsHidden/HideElements for every non-nested RevitLinkType AND
         every RevitLinkInstance; retarget LinkedViewId by view name in the link document. Hidden state is
         Element.IsHidden(view), not part of the overrides.
         Annotation (R159): a script that creates annotation in a view first reads View.AreAnnotationCategoriesHidden
         (NO_GO when true unless the task says to switch it on); count view-owned annotation with
         ElementOwnerViewFilter, never FilteredElementCollector(doc, viewId); a symbol's rotation comes from
         GetTransform().BasisX (LocationPoint.Rotation throws).
         Label layouts (R160/R163): the script never searches for label spots: every label centre is pinned in the
         spec (checked offline against the LIVE notes-block extent: line count x 3.2 ft from its top at 1:192), the
         script places exactly and gates on live geometry (TextNote Width, leader End). A new leader to an existing
         label uses TextNote.AddLeader.
         Viewports (R161): a different view placed "like" an existing one gates on model-point alignment and the
         drawing area, never on equal viewport boxes.
         TextNote edits (R162): read each line's B/U/I first; all-plain notes are rewritten through TextNote.Text from
         the kept original lines (deleting a whole line through GetFormattedText/TextRange corrupted the next line);
         gate every line by read-back; moved notes gate against LIVE centres, never a layout file's boxes.
""")

# ============================================================ revit-scout brief (gen_agents.py)
insert(G, "  them (R133).\n\n{harden_scout(\"revit\")}\n", """\
- 2026-12-09 (24-071 RLV + POC; LESSONS R158/R159/R163): before a view gets annotation, report
  View.AreAnnotationCategoriesHidden (V/G "Show annotation categories in this view") along with the per-category
  hidden flags; count view-owned annotation with ElementOwnerViewFilter. For link display report the TYPE row
  (RevitLinkType: overrides, IsHidden, LinkedViewId by name) and each instance row separately. For a label re-layout
  report each notes block's LIVE line count and top point (labels are laid out from it).
""", before=True)

# ============================================================ revit-writer brief (gen_agents.py)
insert(G, "  recorded as status \"skipped\" with reason \"dry run only, held for Jeremy\" and COUNTS done=0 (never \"success\").\n", """\
- 2026-12-09 (24-071 POC; LESSONS O65/O67/O66): a bridge TIMEOUT with tools/dialog_check.ps1 CLEAR is not over:
  dialog_check now reports "MENU OPEN" for a #32768 popup/context menu; on MENU OPEN or a stall with ~0 Revit CPU,
  stop and report it (Jeremy presses Esc), then the orchestrator reconciles read-only; never resend. Save the bridge
  reply as <task>.<req>.reply.txt, never to a path the script writes (scripts own <task>.<mode>.<req>.result.txt;
  overwriting it lost POC-CLN R5's full-precision record). A task.json edited after its precheck makes that precheck
  stale: report NOT_RUN and ask for a fresh precheck.
""")

# ============================================================ verifier brief (gen_agents.py)
insert(G, "  snapshot / scout; with no baseline say \"needs a baseline count\", not a bare null.\n", """\
- 2026-12-09 (24-071 POC; LESSONS O68/R159/R158): a label/exhibit task needs a CONTENT check: every label's text
  matches its source (an arrow moved off the model exit says 'EST. INV.', not 'INV.') and every notes-block claim is
  re-tested against the labels; count view-owned annotation with ElementOwnerViewFilter. Link display items read the
  RevitLinkType row AND each instance row.
""")

# ============================================================ revision-planner brief (gen_agents_p67.py)
insert("build/gen_agents_p67.py", "  workset visibility of the views that will show copied elements (R156).\n", """\
- 2026-12-09 (24-071 POC; LESSONS R160/R163/O68): an exhibit / label re-layout plan pins every label centre in the
  spec (no search in the script), from the LIVE notes-block extent; it states which labels need a second leader
  (TextNote.AddLeader) where a lane edge has no room, and that two arrows under ~5 ft apart get labels on opposite
  sides. When an arrow moves off the model exit its invert text changes to 'EST. INV.' in the same task, and the
  notes block is re-tested in the same round.
""")

# ============================================================ visual-verifier brief (gen_agents_upgrade.py)
insert("build/gen_agents_upgrade.py", "   \"not inspected\"); for a move, check that every viewport frame has its content (schedules, legends, notes print\n   text, not empty frames) before judging line weights.\n", """\
   2026-12-09 (24-071 POC; LESSONS O68/R159/R160): a blank view where annotation was added = annotation categories
   hidden (FAIL, name it); on an exhibit read every label against its arrow (crossing leaders, a label across a lane
   on the wrong building, a leaderless note within ~7 ft of another label's symbol reads as pointing at it), and
   read the notes block for claims the labels contradict.
""")

# ============================================================ revit-conventions SKILL.md
SK = "claude/skills/revit-conventions/SKILL.md"
insert(SK, '  23-30 in scripting-lessons "Parking move VPK + pipe copy VPP".\n', """\
  2026-12-09 (RLV + POC exhibit, R158-R163): link display = TYPE row + instance rows; read
  AreAnnotationCategoriesHidden before annotating; count annotation by ElementOwnerViewFilter; pin label centres
  offline from the live notes block, never search in the script; viewports "like" another gate on model points;
  plain TextNotes are rewritten via TextNote.Text, not line deletes through TextRange. Details in scripting-lessons
  "Link display RLV + POC exhibit".
""")

# ============================================================ scripting-lessons.md
append("claude/skills/revit-conventions/references/scripting-lessons.md", """
## Link display RLV + POC exhibit (2026-12-09 roll-in; swarm/LESSONS.md R158-R163, O65-O68; runs 20261130-RLV and 20261203-POC, PLMB-24220-R25)
- Link display: V/G Revit Links has a TYPE row (RevitLinkType: "Custom" + linked view, link on/off) and instance rows
  under it. v3 copied instance rows only and the view stayed "By host view". Copy GetLinkOverrides/SetLinkOverrides
  and IsHidden/HideElements for every non-nested RevitLinkType AND RevitLinkInstance; retarget LinkedViewId by name in
  the link document; GetLinkOverrides does not carry the hidden state (R158; scripts/R25-LV-T1.v4.cs).
- Annotation in a view whose "Show annotation categories" is off is created but invisible: the baseline plot is blank
  and FilteredElementCollector(doc, viewId) counts 0 (visibility, not ownership). Read View.AreAnnotationCategoriesHidden
  first; count with ElementOwnerViewFilter; symbol rotation from GetTransform().BasisX (LocationPoint.Rotation throws)
  (R159; library/annotate-poc-exhibit-POC-ANN-T1.cs).
- Label layout: a script that searches for label spots failed 4 dry runs (labels across a lane on the wrong building,
  a 3-ray leader approximation missed a crossing). Pin every centre in the spec, check offline (box overlap/gap,
  leader-box, leader-leader with top/mid/bottom attach and +/-8% width), mock it up over the last plot, script places
  exactly and gates on live TextNote Width / leader End. 1/8" DINBek at 1:192 = 1.31-1.58 ft per character, 3.2 ft
  per line (R160; scripts/POC-REL-T1.v6.cs). Use the LIVE notes-block extent (R163); a leader stays 2.5 ft clear of
  other symbols; no room at a lane edge = TextNote.AddLeader on the existing label.
- A different view placed "like" an existing viewport: gate on model-point alignment and the drawing area, not on box
  equality (the POC view had annotation above its crop). Title block border lines are not in GetInstanceGeometry of the
  RDC E1 block (R161).
- TextNote line deletes through GetFormattedText/TextRange corrupted the neighbouring line; for all-plain notes rewrite
  TextNote.Text from the kept lines and gate each line; moved notes gate against live centres (R162).

Exhibit / annotation checklist additions (RLV, POC):
31. Link display: type row + instance rows, LinkedViewId by name (R158).
32. AreAnnotationCategoriesHidden read before annotating; ElementOwnerViewFilter counts (R159).
33. Label centres pinned and checked offline from the live notes block; script never searches (R160/R163).
34. Content pass on every label and notes-block claim (O68).
""")

# ============================================================ MARKUP_SWARM_PROMPT.md item 26
insert("MARKUP_SWARM_PROMPT.md", "       the v1 FAIL record: copy the old file aside (<task>.precheck.v1.json) yourself before re-prechecking.\n", """\
26. 24-071 R25 link display + POC exhibit, runs 20261130-RLV / 20261203-POC (2026-12-09 roll-in, LESSONS R158-R163,
    O65-O68):
    a. Writer TIMEOUT with dialog_check CLEAR: re-run tools/dialog_check.ps1 (it now reports MENU OPEN for a #32768
       popup/context menu); ask Jeremy to press Esc, then reconcile read-only before any resend (O65).
    b. task.json follows schemas/task.schema.json exactly (extra keys go in 'change'); any task.json edit makes its
       precheck stale: re-precheck before the writer (O66).
    c. Writers save replies as <task>.<req>.reply.txt; scripts own their result.txt (O67).
    d. Exhibit/label rounds: pin label centres offline (R160/R163) and run a CONTENT pass, not only a visual (O68).
    e. Writer briefs quote the params array / mode word verbatim from task.json and the script's line-2 header (O72);
       before each dispatch after a pause, check the active document title against the task (O73).
    f. Visual briefs list every task written to those sheets since their last plot (O75); every annotation task
       lists its sheets so the visual pass crops it (Q30).
    g. Plan-check rounds: audit our previous letter's claims against the live drawing at intake (P9); before copying
       to L:, a same-purpose file by someone else = stop, diff, ask Jeremy, back it up (O71).
    h. AutoCAD: xref-hosted values are two tasks; "WARN modal-risk" from PLAN goes to Jeremy before RUN; the xref
       reload is the writer's last RUN call (A69/A70); give acad-writer the snapshot path explicitly (O69).
""")

# ================================================================================================ 24-071 SRF/SCO/VSC
# retro/20261208-SRF.md P1-P7 -> R164-R167, O72-O74

insert(G, "         gate every line by read-back; moved notes gate against LIVE centres, never a layout file's boxes.\n", """\
       * 2026-12-09 (24-071 SRF/SCO/VSC sheet organisation, LESSONS R164-R167):
         Sheet deletes (R164): a sheet with a title-block revision schedule cascades to its SketchPlane, the title
         block, the revision-schedule view + ScheduleSheetInstance, Viewports and view-owned GraphicsStyles; allow
         exactly the ids whose OwnerViewId is the sheet or that schedule, NO_GO any other owner, and the dry run
         classifies and returns EVERY cascade id (category, class, owner) before deciding, never the first reject
         (SRF-SHT-T1 took 3 dry runs, one new class each).
         Set-parameter / collection scripts (R165): old and new values may be empty strings or InvalidElementId; the
         dry run applies the undo (swap old/new) once on one sheet inside the rolled-back transaction.
         The header carries a one-line example params array; mode is exactly `dryrun` or `write` (O72).
""")

insert(G, "  them (R133).\n\n{harden_scout(\"revit\")}\n", """\
- 2026-12-09 (24-071 SRF; LESSONS R164/R166/R167): for sheet delete / renumber / grouping tasks report, per affected
  AND neighbouring sheet: id, number, name, collection id, SHEET Group/Subcategory/Category and viewport ids (the
  planner copies them into expected.json); the delete cascade by OwnerViewId incl. view-owned GraphicsStyles of the
  title-block revision schedule; and every sheet whose number prefix disagrees with its SHEET Group (a decision item).
""", before=True)

insert(G, "  stale: report NOT_RUN and ask for a fresh precheck.\n", """\
- 2026-12-09 (24-071 SRF; LESSONS O72/O73): the params array and mode word come verbatim from task.json "operation"
  (`dryrun` | `write`); before each dispatch after a pause, read the active Document.Title and compare it with the
  task's document: a mismatch = stop, report "activate <model>" (SRF-SHT D3 ran against the wrong model's title).
""")

insert("build/gen_agents_upgrade.py", "     in your reply so the verifier's collateral items are not left null.\n", """\
   - 2026-12-09 (R166): for sheet delete / renumber / grouping runs also record per affected and neighbouring sheet:
     id, number, name, collection id, SHEET Group/Subcategory, viewport ids (revit.sheet_baseline).
""")

insert("build/gen_agents_p67.py", "- Anything you classified with low confidence goes under Open questions; plan only the confident changes.\n", """\
- 2026-12-09 (24-071 SRF; LESSONS R166/R167/R164): a sheet organisation spec is frozen only after the scout's prefix
  vs SHEET Group list is decided (fix or leave, sister model too; the spec says which wins); expected.json carries
  the per-sheet baseline; a sheet delete plans its whole cascade (revision schedule, sketch plane, view-owned styles).
""", before=True)

insert(SK, '  "Link display RLV + POC exhibit".\n', """\
  2026-12-09 (SRF/SCO/VSC, R164-R167): sheet deletes allow only ids owned by the sheet or its revision schedule and
  list the whole cascade in one dry run; set-parameter undo handles empty values; per-sheet baselines in
  expected.json; Group vs number prefix decided before the spec. Active document re-read before each dispatch (O73).
""")

append("claude/skills/revit-conventions/references/scripting-lessons.md", """
## Sheet organisation SRF/SCO/VSC (2026-12-09 roll-in; swarm/LESSONS.md R164-R167, O72-O74; retro/20261208-SRF.md)
- Sheet delete cascade (R164): D1 NO_GO on the revision schedule 23003153 + sketch plane, D2 on view-owned GraphicsStyle
  23003239; the scout's GetDependentElements list (13) missed 2 styles; final cascade 16 ids, all owned by the sheet or
  its revision schedule. Allow by OwnerViewId (sheet or that schedule), NO_GO anything else (project styles have
  OwnerViewId -1), and return every cascade id classified in ONE dry run. Extends R50, R75, R152.
- Set-parameter library scripts (R165): empty strings / InvalidElementId in old and new; the dry run exercises the undo.
- Per-sheet baselines (R166): id, number, name, collection, SHEET Group/Subcategory, viewport ids for affected and
  neighbouring sheets, in expected.json, so the verifier diffs instead of writing null.
- Group vs prefix (R167): 7 F-P sheets had a SHEET Group that disagreed with the number prefix; list them before the
  grouping spec is final and let Jeremy pick.
""")

# ================================================================================================ 26030 Aritzia ATZ
# retro/20261209-ATZ.md P1-P11 -> R168-R177, Q30

insert(G, "         The header carries a one-line example params array; mode is exactly `dryrun` or `write` (O72).\n", """\
       * 2026-12-09 (26030 Aritzia run 20261209-ATZ, LESSONS R168-R177; scripting-lessons "Aritzia 26030 ATZ 12-09"):
         Family swaps (R168): map old vs new connectors (domain, size, relative position, direction) per rotation;
         a pipe-connected connector that moves > 1 ft = swap + reroute or HAND, never a plain swap.
         Schedules on sheets (R169): a row insert also moves every ScheduleSheetInstance the growth would hit, then the
         overlap gate runs. Annotation targets (R170/R175): from the scout's element id or a geometry + size search at
         the leader end, never a connector walk; a re-pointed leader whose candidate is a large cluster or does not
         contain the named target is HAND. Multi-part scripts gate each part (PARTIAL_GO). Tag moves (R171) accept
         pipe, fitting and family-instance hosts or split equipment tags into their own task.
         Sheet notes by viewports (R172): every viewport's title (GetLabelOutline, sanity-checked) is an obstacle; an
         uncropped drafting viewport anchors on its box min corner; note height = max(lines x size x 1.7, Height after
         Regenerate). Obstacle collectors skip OST_SectionBox and hidden elements/categories (R174).
         Revision API (R173): ReorderRevisionSequence is invalid with per-sheet numbering; GetProjectionToSheetTransform
         throws on drafting-view viewports (use GetBoxOutline). Revisions that print in date order are created in date
         order (R176). Deleting a wye/tee that joins two pipes = delete + rejoin in the same group, slope checked; two
         such targets = two dry-run GOs before either commits (R177).
""")

insert(G, "  title-block revision schedule; and every sheet whose number prefix disagrees with its SHEET Group (a decision item).\n", """\
- 2026-12-09 (26030 ATZ; LESSONS R168/R171/R173): for a family swap list old and new connectors (domain, size, position
  relative to the insertion point, direction); for tag moves each tag's host category/family; for revision tasks the
  document's revision numbering mode (per project / per sheet).
""")

insert("build/gen_agents_upgrade.py", "   read the notes block for claims the labels contradict.\n", """\
   2026-12-09 (26030 ATZ; LESSONS R172/R176/Q30): every task that creates or moves a TextNote, tag or leader gets a
   crop of its sheet (PASS_API_ONLY on such a task stays open until you have seen it); notes must clear viewport
   titles; title-block revision rows print in date order (renaming an old revision into a later slot reorders them).
""")

insert("build/gen_agents_p67.py", "- Anything you classified with low confidence goes under Open questions; plan only the confident changes.\n", """\
- 2026-12-09 (26030 ATZ; LESSONS R168/R169/R176/R177/Q30): a family swap whose connectors move > 1 ft is planned as
  swap + reroute or HAND; a schedule row insert names the schedules it pushes; revision changes keep date order and
  plot the title block in the same task; two wye/tee deletes = two dry-run GOs; every annotation task lists its sheets
  in task.json so the visual pass crops them.
""", before=True)

insert(SK, "  expected.json; Group vs number prefix decided before the spec. Active document re-read before each dispatch (O73).\n", """\
  2026-12-09 (ATZ, R168-R177, Q30): family swaps map connectors first; schedule growth moves neighbours; annotation
  targets never by connector walk; viewport titles and section boxes in obstacle rules; per-sheet revision numbering
  blocks ReorderRevisionSequence; revisions in date order; every annotation task gets a plot crop before it closes.
""")

append("claude/skills/revit-conventions/references/scripting-lessons.md", """
## Aritzia 26030 ATZ 12-09 (2026-12-09 roll-in; swarm/LESSONS.md R168-R177, Q30; retro/20261209-ATZ.md)
- Family swap (R168, ATZ-R31-T4): the new family's connectors did not line up with the old pipe ends; map connectors per
  rotation first, > 1 ft = swap + reroute or HAND.
- Schedule growth (R169, ATZ-R32): a row insert pushed a schedule into its neighbour; move the ScheduleSheetInstances in
  the growth path in the same transaction, then gate overlap (extends R97/R98).
- Annotation targets (R170, ATZ-R40): never by connector walk from a fitting seed (R95 for annotation too); gate parts
  separately (PARTIAL_GO). Tags on equipment (R171, ATZ-R42): the move script rejected non-pipe hosts in the dry run.
- Notes beside viewports (R172, ATZ-R43 visual FAIL P5.00): 'PLENUMS' note over the detail 3 title; title outlines are
  obstacles, drafting viewports anchor on the box min corner, note height from line count x 1.7 or TextNote.Height.
- Revision API (R173, ATZ-R49): ReorderRevisionSequence fails with per-sheet numbering; GetProjectionToSheetTransform
  throws on drafting viewports. Revisions in date order (R176): a renamed older revision printed out of order.
- Section boxes (R174, ATZ-R52): view-scoped collectors return OST_SectionBox from other views; skip them and hidden items.
- Leader re-point (R175, ATZ-R45): the leader went to the nearest block, not the named one; cluster > 0.1 ft = HAND.
- Wye delete (R177, ATZ-R53): delete + rejoin in one group, slope checked (< 1/4 in/ft reported).
""")

# ================================================================================================ 26001 Amara Bay PSD
# retro/20261202-PSD.md P1-P13 -> R178-R187, O75-O76 (P12 merged into O72)

insert(G, "         such targets = two dry-run GOs before either commits (R177).\n", """\
       * 2026-12-09 (26001 Amara Bay pool-deck storm, run 20261202-PSD, LESSONS R178-R187; 14 NO_GO dry runs, 11 debug
         cycles; scripting-lessons "Amara Bay pool deck PSD"):
         Pipe-delete cascades (R178) also allow OST_SpotElevations / OST_SpotSlopes hosted on the deleted pipes; read
         each spot (view, xy, value, host) after the simulated delete and write a SPOT log BEFORE the real delete; a
         guard fix is patched into every sibling script of the run in the same pass.
         Self-check counts (R179) come from ids tracked at creation (returns, GetAddedElementIds), never Comments
         prefixes; "nothing left" checks (R180) are scoped to the edited system, others are INFO rows. Protect lists
         (R181) are split at start into present / already-absent; only present ids are re-checked. Lookup keys in
         Comments (R182) stay at the START of Comments; later text goes after them.
         Combo wye '120D_Wye 8th Bend Tee Reducing' (R183): 90-deg branch, places at 6 in, Nominal Radius does not
         resize it; probe the real fitting in a rolled-back SubTransaction first; each wye entry in its own
         SubTransaction, a failure leaves the arm OPEN with Comments '<task> <arm> HAND CONNECT TO LEADER <n>'
         (counted, not a failure). PLAN/CHECK never early-return (R184): collect every error, return all; caps are
         computed in the dry run, never guessed. Tags (R185): never write work notes into Comments when the tag type
         prints Comments. IndependentTag.ChangeTypeId returns InvalidElementId when it retyped in place = success
         (R186); read id + GetTypeId back; save LeaderEndCondition in the restore file.
""")

insert(G, "  task's document: a mismatch = stop, report \"activate <model>\" (SRF-SHT D3 ran against the wrong model's title).\n", """\
  The script's line-2 header declares its parameter contract (mode word, request id, R101_GO token, flags such as
  skip_drains); send exactly that vector (PSD T16 RUN-1 / T23 mode word).
""")

insert(G, "  document's revision numbering mode (per project / per sheet).\n", """\
- 2026-12-09 (26001 PSD; LESSONS R185/R183): before a tag task, for each target family read the tag type's label
  parameters, whether the host family has the tagged parameter (MEP_TAG) and what an existing tag of that type prints
  on the target sheet; for a new fitting family, probe-place it in a rolled-back SubTransaction and report its branch
  angle and placed size.
""")

insert("build/gen_agents_upgrade.py", "   titles; title-block revision rows print in date order (renaming an old revision into a later slot reorders them).\n", """\
   2026-12-09 (26001 PSD; LESSONS O75): the brief lists every task written to your sheets since the previous plot;
   elements from those tasks are expected-new, not "unidentified" (T13c FAIL was another zone's pipe).
""")

insert("build/gen_agents_p67.py", "- Anything you classified with low confidence goes under Open questions; plan only the confident changes.\n", """\
- 2026-12-09 (26001 PSD; LESSONS R187/R182/R185): for every main compute available fall (start invert - POC invert)
  against minimum slope x length (+ reducer drops) from the scout inverts; a main that cannot make it is a gate
  question (slope relaxation, ties, invert change) before scripts (T22 15in spine NO_GO at 0.116 in/ft). List every
  Comments key a downstream task reads; tag tasks name the tag type and what it prints.
""", before=True)

insert(SK, "  blocks ReorderRevisionSequence; revisions in date order; every annotation task gets a plot crop before it closes.\n", """\
  2026-12-09 (PSD, R178-R187): pipe-delete cascades allow hosted spots and log them first; counts by tracked ids;
  scoped "nothing left" checks; Comments keys first; combo wye probed and HAND CONNECT fallback; PLAN collects all
  errors; tag types checked for what they print; ChangeTypeId -1 = retyped in place; fall budget per main at plan time.
""")

append("claude/skills/revit-conventions/references/scripting-lessons.md", """
## Amara Bay pool deck PSD (2026-12-09 roll-in; swarm/LESSONS.md R178-R187, O75-O76; retro/20261202-PSD.md, manifests/20261202-PSD.pilot_lessons.md)
- Spot cascades (R178, T7/T9h/T21/T23h): deleting pipes takes hosted Spot Elevations / Spot Slopes (T21 cascaded 6:
  2 spot elevations, 4 spot slopes); allow them, log them before the real delete, patch every sibling script.
- Tracked-id counts (R179, T20 v2), scoped "nothing left" checks (R180, T14h/T14a v1), protect lists split into
  present/absent at start (R181, T16 DRY-3; ChatGPT-adopted, passed), Comments keys kept first (R182, pilot DRY-2: T2
  overwrote 'PSD A36' so T3 could not find A36).
- Combo wye (R183, T0pilot c1/c2): 90-deg branch, 6 in placement, not resizable by Nominal Radius; probe first; each wye
  entry its own SubTransaction; failure = open arm + HAND CONNECT comment; tees on 1/8 in/ft arms: one retry with the run
  connectors swapped.
- Collect all PLAN errors (R184, T3 v1-v4, T16 DRY-1/2; DECK_CAP 20 guessed vs 59 real).
- Tags print what their type labels (R185, T10/T11 visual FAIL, T27): firm 'Z164' has MEP_TAG, the arch Zurn drain does
  not; 'M_Tag - Pipe' appends Comments in all types, so Comments work notes print.
- ChangeTypeId (R186, T27-DRY-1): InvalidElementId = retyped in place (success).
- Fall budget per main (R187, T22: 15 in spine -10.43 to POC -13.33 over 235 ft = 0.116 in/ft): compute at plan time.
""")

# ================================================================================================ 25-021 Lehi WA16
# retro/20261207-WA16.md P1-P9 -> R188-R195 (R194 open), A73; P0 -> O77 (open)

insert(G, "         (R186); read id + GetTypeId back; save LeaderEndCondition in the restore file.\n", """\
       * 2026-12-09 (25-021 Morning Vista WA16, run 20261207-WA16, LESSONS R188-R195; scripting-lessons "Morning Vista
         WA16"):
         Meter FU (R188): a type edit (CWFU) on a water meter whose connectors both flow Out does not refresh pipe
         Fixture Units: DisconnectFrom each pair in one committed transaction, ConnectTo the same partners in a
         second, verify the connection snapshot is identical, read pipe FU after the commit; probe
         GetAssociateFamilyParameterId first (an associated connector's AssignedFixtureUnits cannot be set).
         Clouds (R189/R190): never in a 3D view (a sheet-owned cloud around the viewport content instead); a cloud
         delete cascades to its delta tag, sketch lines and sketch dimensions (~22 ids): allow those classes only;
         merges gate overlap on the verifier's box (vertex bbox in view axes incl. arc margin).
         Annotation with a dry-run clash (R191) is NOT created in the real run: it stays on the HAND list in
         write.json. Type parameters (R192): read the Definition data type; electrical specs take internal units
         (UnitUtils.ConvertToInternalUnits: 230 V = 2475.699); report spec, written and read-back; a leftover 0/blank
         is FAIL. A task built from a HAND line starts with the script's read-only find mode (R193).
""")

insert("build/gen_agents_p67.py", "- Anything you classified with low confidence goes under Open questions; plan only the confident changes.\n", """\
- 2026-12-09 (25-021 WA16; LESSONS R189/R191/R193/R195): a change seen only in a 3D view gets a sheet-owned cloud
  (expected owner = sheet); an annotation item whose dry run clashes is "not created" in expected.json (a fix that
  needs a moved neighbour is its own task); a follow-up built from a HAND line starts with a read-only find,
  reconciled with the verifier's values; recreated fittings are checked by role ("a 3/4 x 1/2 transition joins
  regulator X and pipe Y"), never by the old ids.
""", before=True)

insert(G, "- 2026-11-30 (VPP; LESSONS R156/R157/O62): after a model-element copy compare", """\
- 2026-12-09 (25-021 WA16; LESSONS R195/R191): recreated fittings are checked by role and connection, not by id; an
  annotation item the write.json lists as HAND / not created is not an overlap FAIL.
""", before=True)

insert(SK, "  errors; tag types checked for what they print; ChangeTypeId -1 = retyped in place; fall budget per main at plan time.\n", """\
  2026-12-09 (WA16, R188-R195): meter FU refresh by disconnect/reconnect; no clouds in 3D views (sheet-owned instead);
  cloud merges gate on the verifier's box; annotation that clashes in the dry run is not created; type parameters
  by spec with read-back; HAND-line follow-ups start with a find; recreated fittings verified by role.
""")

append("claude/skills/revit-conventions/references/scripting-lessons.md", """
## Morning Vista WA16 (2026-12-09 roll-in; swarm/LESSONS.md R188-R195; retro/20261207-WA16.md)
- Meter FU (R188, T2/T3): CWFU type edit did not reach the downstream pipe Fixture Units; disconnect (commit) and
  reconnect (commit) the same pairs, then read FU (T2 PROBE-R2: GetAssociateFamilyParameterId first).
- No revision clouds in 3D views (R189, T4/T8): sheet-owned cloud around the viewport content, same revision.
- Cloud merge (R190, T6/T9/T13): delete cascade ~22 ids (delta tag, sketch lines, sketch dims); gate overlap with
  the verifier's box incl. the arc margin, against every cloud in the view.
- Clashing annotation is not created (R191, T3/T4/T5 verify FAIL on overlaps the dry run had reported).
- Type parameter specs (R192, T5/T6/T9): 230 V = 2475.699 internal; Number/Integer plain; read back; 0 left = FAIL.
- HAND-line follow-ups start with find (R193, T7 was a NO_OP: T4 had already recreated the transitions).
- Recreated fittings by role (R195, T4).
""")

ASK2 = "claude/skills/acad-conventions/SKILL.md"
s_ = rd(ASK2).replace("\r\n", "\n")
OLD_UNDO = "  it created (by handle) and is wrapped in one UNDO group; a published PDF or reissued set is a new dated file,\n"
if OLD_UNDO in s_:
    wr(ASK2, s_.replace(OLD_UNDO, "  it created (by handle); RUN has its own rollback (entmod restore, entdel of made entities, verified by\n"
                                  "  entget), no UNDO group: (command ...) in any form cannot run under the bridge (A73, lsp_lint E5); a\n"
                                  "  published PDF or reissued set is a new dated file,\n"))

append("claude/skills/acad-conventions/references/scripting-lessons.md", """
## Morning Vista WA16-T21 (2026-12-09 roll-in; swarm/LESSONS.md A73)
- The Contract used to promise an UNDO group; WA16-T21 opened it with (vl-catch-all-apply 'command (list "_.UNDO"
  "_Begin")), which the bridge cannot run, and lsp_lint missed the quoted form. RUN's rollback is its own (entmod
  restore, entdel of made entities, verified by entget). tools/lsp_lint.py E5 now rejects command / command-s /
  vl-cmdf passed as a value (A73).
""")

# ================================================================================================ AutoCAD
# OVV78 (A65-A68, O69-O70, 2026-11-25, never rolled in) + DTL PC#4 (retro/20261130-DTL.md -> A69-A72, P9, O71)

# acad-scout brief
insert(G, "  height) separately as zone splits with coordinates, not as content; the orchestrator writes zone bounds from them.\n", """\
- 2026-12-09 (OVV78 + DTL; LESSONS A65/A66/A69/A71): scout from a plot of the CURRENT DWG (ask for a before-plot), not
  the last issued PDF (OVV: the DWG had been hand-edited since). Whole-model searches iterate vlax-for ModelSpace +
  GetBoundingBox; ssget fence/crossing only sees on-screen objects and group-10 filters miss OCS objects. When a
  value lives only inside an xref (nested name XREF/HANDLE, e.g. DTL XP_1F/73BE MLEADER), say so and name the xref
  DWG; report copies of the value in blocks that are never inserted / never plotted as a separate list.
""")

# scripter-acad brief
insert(G, "       clash for placement, not content that makes the zone \"not empty\". Take zone bounds from the scout's split lines.\n", """\
     2026-12-09 (OVV78 + DTL, LESSONS A66-A72; acad-conventions scripting-lessons "OVV78 + DTL PC#4"):
     - Searches (A66): vlax-for ModelSpace + GetBoundingBox, never ssget fence/crossing (on-screen only) for a
       whole-model search. Saved originals for CHECK keep full precision (rtos 8 decimals), never vl-prin1-to-string
       (A67: CHECK false-failed on edited labels). Label clouds wrap the whole label incl. the size AND FU lines;
       cap symbols >= 1/4in on paper (A68).
     - Xref values (A69): a value inside an xref is edited in the xref DWG as its own task; the host task only
       reloads and plots, and its expected.json is the plotted text. Never edit the host to fake it.
     - Modal risk (A70): PLAN that finds unresolved xrefs or proxy objects returns "WARN modal-risk" (not "PLAN ok");
       an xref reload is the LAST bridge call of a RUN, CHECK is a separate call.
     - Leftover copies (A71): CHECK counts plotted copies and unplotted copies (blocks not inserted) separately;
       expected.json lists each unplotted copy as "left alone" (id, value, reason).
""")

# acad-writer brief
insert(G, "  not reload or edit around it yourself.\n\n{COMMON.replace(\"Never save, sync, or close the Revit model or the DWG.\", ACAD_SAVE_RULE)}\n", """\
- 2026-12-09 (DTL + OVV78; LESSONS A70/A72/O69): a PLAN reply with "WARN modal-risk" (unresolved xrefs, proxy
  objects: Proxy Information modal) goes back to the orchestrator before RUN; an xref reload is your last call of the
  RUN; then stop, the orchestrator runs tools/dialog_check.ps1 and Jeremy dismisses any modal; CHECK is a separate
  call (DTL-PC4-T5 timed out on CHECK after a reload). AUDIT counts are not readable through the bridge: write
  post_warnings null with "audit not readable" and record DBMOD at the first and last call. If the snapshot lives
  in the project folder, use the path the orchestrator gives (O69), never swarm/snapshots/ by default.
""", before=True)

# verifier brief: AutoCAD
insert(G, "- 2026-11-30 (VPP; LESSONS R156/R157/O62): after a model-element copy compare", """\
- 2026-12-09 (DTL; LESSONS A71/A72): an AutoCAD "old value gone" item counts plotted copies only and lists the
  unplotted ones the expected.json marks "left alone"; an "unchanged" item compares with the pre-run count from
  expected.json (no count there = "needs a baseline count"), and post_warnings null "audit not readable" is accepted.
""", before=True)

# revision-planner brief
insert("build/gen_agents_p67.py", "- Anything you classified with low confidence goes under Open questions; plan only the confident changes.\n", """\
- 2026-12-09 (OVV78 + DTL; LESSONS A65/A69/P9): AutoCAD plans start from a plot of the CURRENT DWG; a value that
  lives in an xref is two tasks (edit + save the xref DWG; reload + plot the host). At a new plan-check round, list
  every "revised/added/deleted" claim of OUR previous response letter and check it against the live drawing: an
  unmade claim becomes a task and is named in the new letter (DTL: PC#3 claimed 2,240 MBH on P1.01/P4.02; not done).
""", before=True)

# letter-auditor brief
insert("build/gen_agents_review.py", "5. Consistency: project name/address/plan check and application numbers, dates (letter date vs title-block issue\n   row), revision delta number.\n", """\
6. Previous letter (2026-12-09, LESSONS P9, 26005 DTL): when the orchestrator gives the previous round's letter, check
   each of its "revised/added/deleted" claims against the current set; a claim that was never made true is a
   must-fix item (type "wrong") for the new letter (DTL PC#3 claimed 2,240 MBH on P1.01 + P4.02; the sheets
   still said 6,000).
""")

# acad-conventions SKILL.md + scripting-lessons
ASK = "claude/skills/acad-conventions/SKILL.md"
insert(ASK, "  vla-GetBoundingBox; annotative objects are right at every annotation scale; the test plot shows the change.\n", """\
  AutoCAD post_warnings is null "audit not readable" (AUDIT returns nothing through the bridge): record DBMOD first
  and last, and every "unchanged" item carries its pre-run count from the scout (A72, 2026-12-09).
""")
append("claude/skills/acad-conventions/references/scripting-lessons.md", """
## OVV78 + DTL PC#4 (2026-12-09 roll-in; swarm/LESSONS.md A65-A72; runs 20261125-OVV78 (24-054 P130) and 20261130-DTL (26005 P1.01/P4.02))
- Scout and plan from a plot of the CURRENT DWG (publish a before-plot), not the last issued PDF: the OVV DWG had a
  main and a sub-meter removed by hand since Bulletin 1; three scouts hunted entities that no longer existed (A65).
- Whole-model searches: vlax-for ModelSpace + vla-GetBoundingBox; ssget fence/crossing only sees on-screen objects
  (CTAB was a paper layout), group-10 filters miss OCS objects (A66).
- Saved originals for CHECK keep full precision (rtos x 2 8), not vl-prin1-to-string (6 significant digits): OVV T3
  CHECK false-failed on edited labels (A67).
- Label clouds wrap the whole label (size + WSFU lines); cloud copied leaders by their text box; cap symbols
  >= 1/4in on paper (24in in model at 1:96) (A68).
- A value that lives in an xref (DTL: the riser label was MLEADER 73BE in xref 02_X_Model/XP_1F.dwg): edit and save
  the xref DWG as its own task, then a host task reloads and plots; the host expected.json is the plotted text (A69).
- Proxy Information / unresolved-xref modals: PLAN returns "WARN modal-risk" when it finds unresolved xrefs or proxy
  objects; the xref reload is the last call of RUN; dialog_check, Jeremy dismisses, then CHECK as its own call
  (DTL-PC4-T5: "Timeout waiting for result" on CHECK and on a trivial CTAB call) (A70).
- Unplotted copies of the old value (DTL: block A$C1afa4168, never inserted, still held 6000/2000 MBH): CHECK reports
  plotted and unplotted counts separately; expected.json lists each unplotted copy as left alone (A71).
- AUDIT via execute_lisp returns no count: post_warnings null "audit not readable", DBMOD first/last; "unchanged"
  items need the scout's pre-run count in expected.json (A72).
""")

# ============================================================ LESSONS.md
append("LESSONS.md", """
## 2026-11-30 run 20261130-DTL (26005 Erewhon DTLA PC#4, AutoCAD; retro/20261130-DTL.md)
- A69 A value that lives only inside an xref (P1.01 '6000 MBH' = MLEADER 73BE in xref XP_1F.dwg) is two tasks: edit +
  save the xref DWG, then reload + plot the host; the host's expected.json is the plotted text. (DTL-PC4-T4/T5)
- A70 PLAN that finds unresolved xrefs or proxy objects returns "WARN modal-risk" (DTL PLAN said "PLAN ok" with 5
  unresolved xrefs); the xref reload is the writer's last RUN call; dialog_check + Jeremy, then CHECK separately.
  (DTL-PC4-T5 timeout on CHECK after -XREF Reload: Proxy Information modal)
- A71 CHECK separates plotted from unplotted copies of an old value; expected.json lists each unplotted copy as left
  alone (block A$C1afa4168 kept 6000/2000 MBH). (DTL-PC4-T5)
- A72 AutoCAD post_warnings null "audit not readable" is the accepted value (AUDIT returns nothing via the bridge);
  record DBMOD first/last; "unchanged" items carry the scout's pre-run count. (DTL-PC4-T2/T4 verify I4/I9 null)
- P9 At a new plan-check round, audit every "revised/added/deleted" claim of our PREVIOUS letter against the live
  drawing; an unmade claim becomes a task and is named in the new letter. (PC#3 letter claimed 2,240 MBH; not done)
- O71 Before copying a letter/set to L:, list the folder (O44); a same-purpose file by another author = stop, diff
  (hash + docx_text), ask Jeremy, back up the other copy before any replace (O16). (Letter#4_12022026 by another
  author beside ours, 12-01)
""")

# ============================================================ LESSONS.md
append("LESSONS.md", """
## 24-071 sheet organisation, runs 20261130-VSC / 20261207-SCO / 20261208-SRF (+SRF-SHT) (retro/20261208-SRF.md)
- R164 Sheet delete with a title-block revision schedule cascades to its SketchPlane, title block, the revision
  schedule view + ScheduleSheetInstance, Viewports and view-owned GraphicsStyles: allow ids owned (OwnerViewId) by the
  sheet or that schedule, NO_GO any other owner, and return EVERY cascade id classified in one dry run. Extends R50,
  R75, R152. (SRF-SHT-T1 D1/D2 NO_GO, one new class per round)
- R165 Set-parameter / collection library scripts take empty strings and InvalidElementId as old or new values; the
  dry run exercises the undo once in the rolled-back transaction. (SRF-GRP)
- R166 Sheet delete / renumber / grouping tasks carry a per-sheet baseline (id, number, name, collection, SHEET
  Group/Subcategory, viewport ids) for affected and neighbouring sheets in expected.json. Extends O62, R85.
- R167 Before a grouping spec is frozen, list every sheet whose number prefix disagrees with its SHEET Group (also in
  the sister model) as a decision item. (7 F-P mismatches, Jeremy: "fix the 7 mismatches")
- O72 Writer briefs quote the params array and mode word verbatim from task.json / the script's line-2 parameter
  header (`dryrun` | `write`, request id, R101_GO token, flags); never typed from memory. Extends O66. (SRF "run" vs
  "write"; PSD T16 RUN-1, T23)
- O73 Before each writer/ops dispatch after a pause, read the active Document.Title and compare it with the task's
  document; mismatch = ask Jeremy to activate it. Extends O37/O43. (SRF-SHT D3 refused, wrong model)
- O74 Open: an agent-run PDF set checker (tools/pdf_set_check.py: pages, size, colour pixels, bookmarks vs title
  block text, required string per page) for the visual-verifier; today these are orchestrator hand checks (6 in SRF).

## 26030 Aritzia, run 20261209-ATZ (retro/20261209-ATZ.md)
- R168 Family swap: map old vs new connectors (domain, size, relative position, direction) per rotation; a
  pipe-connected connector moving > 1 ft = swap + reroute or HAND. (ATZ-R31-T4)
- R169 A row insert in a schedule on a sheet moves every ScheduleSheetInstance the growth would hit, then gates
  overlap. Extends R97/R98. (ATZ-R32)
- R170 Annotation targets come from the scout's id or a geometry + size search at the leader end, never a connector
  walk; multi-part scripts gate parts separately (PARTIAL_GO). Extends R95. (ATZ-R40-T1)
- R171 Tag-move scripts accept pipe, fitting and family-instance hosts, or equipment tags are their own task; the
  scout lists tag hosts. (ATZ-R42-T1)
- R172 Sheet notes beside viewports treat viewport titles as obstacles; uncropped drafting viewports anchor on the box
  min corner; note height = max(lines x size x 1.7, TextNote.Height after Regenerate). (ATZ-R43 visual FAIL P5.00)
- R173 ReorderRevisionSequence is invalid with per-sheet numbering; GetProjectionToSheetTransform throws on drafting
  viewports (use GetBoxOutline). (ATZ-R49-T1 v2)
- R174 Annotation obstacle collectors skip OST_SectionBox and hidden elements/categories. (ATZ-R52-T1 v2)
- R175 A re-pointed leader whose candidate target is a large cluster or does not contain the named symbol is HAND.
  (ATZ-R45-T1)
- R176 Revisions that print in date order are created in date order; plot the title block in the same task. (batch)
- R177 Deleting a wye/tee that joins two pipes = delete + rejoin in one group with a slope check; two targets = two
  dry-run GOs before either commits. (ATZ-R53-T1)
- Q30 Every task that creates or moves a TextNote, tag or leader gets a sheet crop in the visual pass; PASS_API_ONLY
  on such a task stays open until seen. Extends Q17/Q25/O27.
- Process miss: R32-T1 and R53-T1 changed script versions without a debug.json (R117).

## 26001 Amara Bay pool deck storm, run 20261202-PSD (retro/20261202-PSD.md)
- R178 Pipe-delete cascades allow hosted Spot Elevations / Spot Slopes; log each (view, xy, value, host) before the
  real delete; patch every sibling script of the run when one guard is fixed. (T7/T9h/T21/T23h)
- R179 Self-check counts come from ids tracked at creation, never Comments prefixes. (T20 v2)
- R180 "Nothing left" checks are scoped to the edited system; others are INFO rows. Extends R89. (T14h/T14a v1)
- R181 Protect lists are split at start into present / already-absent ids. (T16 DRY-3, ChatGPT-adopted)
- R182 Comments lookup keys stay at the START of Comments. (pilot DRY-2, A36)
- R183 Combo wye '120D_Wye 8th Bend Tee Reducing': 90-deg branch, 6 in placement, not resizable; probe it first; each
  entry in its own SubTransaction, failure = open arm + HAND CONNECT comment. Extends R79/R80/R124. (T0pilot c1/c2)
- R184 PLAN/CHECK collect every error before returning; caps computed in the dry run, never guessed. (T3 v1-v4, T16)
- R185 Before a tag task read what the tag type prints and whether the host has the tagged parameter; no work notes in
  Comments when the tag prints Comments. (T10/T11 visual FAIL, T27)
- R186 IndependentTag.ChangeTypeId returns InvalidElementId when it retyped in place (success); read back. (T27-DRY-1)
- R187 Fall budget per main at plan time (available fall vs min slope x length); a main that cannot make it is a gate
  question. Extends R48. (T22: 0.116 in/ft over 235 ft)
- O75 Visual briefs list every task written to the sheets since their last plot. Extends R140. (T13c visual FAIL)
- O76 Open (Jeremy): compose zone/UG harness files with a committed tool (tools/compose_harness.py) instead of
  requested splice scripts; needs a new tool + guard allowlist. (T0pilot v2, T9h.v3, T23h.v4)

## 25-021 Morning Vista WA16, run 20261207-WA16 (retro/20261207-WA16.md)
- R188 Meter FU after a type edit refreshes only by DisconnectFrom (commit) + ConnectTo (commit) of the same pairs;
  probe GetAssociateFamilyParameterId first. (T2/T3)
- R189 No revision clouds in 3D views: a sheet-owned cloud around the viewport content. (T4/T8)
- R190 Cloud delete cascades ~22 ids (delta tag, sketch lines, sketch dims); merges gate overlap on the verifier's box
  incl. the arc margin. Extends R25/R75. (T6/T9/T13)
- R191 Annotation that clashes in the dry run is not created; it stays HAND in write.json and "not created" in
  expected.json. Extends R27/R67/R85. (T3/T4/T5)
- R192 Type parameters by spec: electrical specs in internal units (230 V = 2475.699); read back; leftover 0 = FAIL.
  (T5/T6/T9)
- R193 A task built from a HAND line starts with a read-only find; writers delete HAND lines they resolved. (T7 NO_OP)
- R194 Open (Jeremy to confirm the cause in a plan-view test): plan-view delta tag heads 0.03-0.09 in off the firm
  offset; read back after Regenerate and correct once. (T3)
- R195 Recreated fittings are verified by role and connection, not by id. Extends R123. (T4)
- A73 No (command ...) in any form under the bridge, incl. 'command via vl-catch-all-apply (WA16-T21 UNDO group);
  the acad Contract no longer promises an UNDO group; tools/lsp_lint.py E5 rejects command passed as a value.
- O77 Open (Jeremy): validate.py's task_id message should show the expected pattern (WA16-T1, MVL-WA16-PDF-T1
  invalid_manifest). Covered by O26/O70.

## 2026-12-09 roll-in: RLV/POC, OVV78, DTL, SRF, ATZ, PSD, WA16 (Jeremy: "roll in agent lessons and push to git")
- Id fixes: RLV/POC O59/O61/O62/O63 -> O65-O68; OVV78 O43/O44 -> O69/O70 (both collided with older ids).
- Rolled into: scripter-revit (R158-R193 except R194), scripter-acad (A66-A71), revit-scout (R158/R159/R163-R168/
  R171/R173/R183/R185), acad-scout (A65/A66/A69/A71), revit-writer (O65-O67/O72/O73), acad-writer (A70/A72/O69),
  verifier (O68/A71/A72/R191/R195), revision-planner (R160/R163/R164/R166-R169/R176/R177/R182/R185/R187/R189/R191/
  R193/R195/A65/A69/P9/Q30), visual-verifier (O68/O75/Q30/R172/R176), snapshot-taker (R166), letter-auditor (P9),
  revit-conventions SKILL.md + scripting-lessons (5 new sections), acad-conventions SKILL.md (A72, A73 Contract) +
  scripting-lessons (OVV78 + DTL, WA16-T21), MARKUP_SWARM_PROMPT 26.
- Tools: dialog_check.ps1 "menu open" for #32768 (O65); lsp_lint.py E5 (A73) + 3 tests.
- Open: O74 PDF set checker, O76 harness compose tool (Jeremy), O77 validate.py message, R194 delta-tag offset.
- Files: build/lessons_2026-12-09.py.
""")

print("changed:", sorted(set(changed)))
