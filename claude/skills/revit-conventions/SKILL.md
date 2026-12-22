---
name: revit-conventions
description: Firm rules for changing a Revit model through the revit-mcp bridge (revision clouds and delta tags, grids, batched transactions, run safety). Use before writing, running or verifying any Revit script or MCP write; the exact API members are in the separate revit-api skill.
---

# Revit conventions

## Contract
- **Never:** Save, SynchronizeWithCentral, relinquish or close from a script (only the orchestrator's SYNC A/B
  template); hard-code an ElementId found in another model; delete an element without re-reading its id, owner
  view and text/value first; write without a snapshot for the current run id; put a cloud on an issued revision or
  invent a revision; edit an element another user has borrowed (check WorksharingUtils.GetCheckoutStatus in the
  dryrun: Revit raises an editing-request dialog that blocks the bridge); edit a view template shared by other views
  WITHOUT a preserve step (copy its values onto the other views first, read back none changed; J10/R36 as changed
  2026-12-09: Jeremy edits the shared template, no per-building copies); declare a class in a script (the code is a method body); skip the dry run (only on Jeremy's word, and only for renames,
  parameter values and grouping: J25), or write
  geometry/pipes/deletes after a dry run that stopped before Commit (it must commit inside a rolled-back
  TransactionGroup and report failureTotal=0: references/scripting-lessons.md "P71", R47/R54).
- **Irreversible, and how it is softened:** deletes cannot be undone by cleanup, so the restore point is the ACC
  version made by SYNC A (say so in the task's cleanup note); parameter and crop/position edits return the old
  values so a cleanup script can put them back; model-wide or shared-type changes need Jeremy's OK per batch.
- **Failure looks like:** a return starting `ROLLED_BACK`, `NO_GO` or `TIMEOUT`; done/skipped/failed counts that
  differ from expected.json; an element that exists but is not visible in its target view (wrong workset or view
  range); `skipped > 0` when nothing should already be in the target state. Report these; never call them a pass.
  A bare "Exception has been thrown by the target of an invocation" hides the real error: return FAILED strings
  before changes and catch/return ex.Message around risky calls. A trivial call timing out = a Revit dialog is open.
- **Done when:** the script returned `done=<n> skipped=<n> failed=0` with ids; an independent re-query (verifier)
  confirms every expected.json item; clouds are clockwise, tagged once, in the sheet's revision schedule; new
  elements are visible in every target view; the visual check of the exported sheet passed.

## Before writing or fixing a script
- Read `references/scripting-lessons.md` (compile and API facts, naming across models, worksets and view range,
  return size, Pad 11, Garden and Pacific Edge 24-071 lessons: elevation basis, ownership dialogs, templates, link
  display, schedule filters, shared parameters, grayscale PDF export). New Revit lessons go there.
- Check every API member in the `revit-api` skill.
- An index (cache/revit-index.json) from another document is not evidence; rebuild it (LESSONS O34).
- Stage scripts by concern (delete vs create; writers send by codeFile, so no ~450-line cap) with the return
  tail-first and <= 2.3 KB (R59/R72); view/sheet/annotation dry runs
  are read-only, and commit-then-rollback dry runs re-read the model after RollBack (R77).
- After EVERY dry run the writer probes read-only that nothing stayed (counts of what the task creates, one changed
  value per kind): a view/sheet dry run persisted again on 24-071 VSV-P1-T1 (R77/R86, 2026-11-19).
- Matching viewports across documents: align by one model point through both viewports' GetProjectionToSheetTransform
  (a difference; never box centres), titles by GetLabelOutline corners, all comparisons in XY (R87/R76; details in
  scripting-lessons "Village 24-071 VSV").
- One Revit job at a time, exports included; visual PDFs from a read-only Document.Export script, not batch_export;
  scoped queries only, no model-wide scans; after a timeout check each reply is the one you asked for (O39, R88, R89).
- Layout/sheet changes that must be measured use the own-Transaction pattern: transactionMode none, one Transaction,
  the dry run does everything, measures, then Transaction.RollBack() with its status checked (R99; L5 'dryrun-order'
  is a known false positive for it). Never batch_export, for checks or sets: Document.Export never overwrites (-1).
- Sheet text anchors to a named ScheduleSheetInstance; drawing-area edges from the plotted border; sticky schedule
  text is in Header cells; schedule width follows the body columns; header row heights never auto-fit (R93, R96,
  R97; details in scripting-lessons "Erewhon 26021 ECM").
- Every statement sits inside one top-level try whose catch returns "FAILED @<stage>: ..." (lint L16, R116). A change
  task whose dry run would edit 0 is NO_OP = failed (R122). Never commit a delete before its rebuild has a dry-run GO
  (R101). No size change on a network-connected fitting without a DialogBoxShowing Cancel handler; prefer delete +
  recreate (R118). Learn whether a fitting can be made by creating it in a rolled-back SubTransaction, not from
  geometry (R124). Details in scripting-lessons "Aritzia 26030 ATZ" (2026-11-25 (ATZ pass)).
- Moving sheets/views between models: follow the checklist in scripting-lessons "Village move VSM": Jeremy's line
  weights / object styles transfer first, LOAD of types, parameters and keynote settings, a view-graphics task before
  any sheet (R125-R134).
  2026-11-26 (OSM, R135-R143): cross-document copies auto-answer Duplicate Types (OverrideResult(1)); copy scope boxes
  and host grids with the levels; copy sticky schedules as ViewSchedules; compare a moved set with the source PDFs
  right after the sheets are built, by content not counts; checklist additions in scripting-lessons "Ocean South move OSM".
  2026-11-30 (VPK + VPP, R144-R157): unowned worksets are writable; cross-document sections need the 180-deg frame and
  a viewer move; type clashes copy with the destination type; tag types load with the views; 3D crop-off viewports
  align by GetModelToProjectionTransforms + GetProjectionToSheetTransform; family cleanups simulate deletes; kept-stem
  keys on both documents; pipe copies per level group; warnings are totals, not samples. Details and checklist
  23-30 in scripting-lessons "Parking move VPK + pipe copy VPP".
  2026-12-09 (RLV + POC exhibit, R158-R163): link display = TYPE row + instance rows, copied via a temp
  template + ApplyViewTemplateParameters (Get/SetLinkOverrides loses halftone, corrected 12-09); read
  AreAnnotationCategoriesHidden before annotating; count annotation by ElementOwnerViewFilter; pin label centres
  offline from the live notes block, never search in the script; viewports "like" another gate on model points;
  plain TextNotes are rewritten via TextNote.Text, not line deletes through TextRange. Details in scripting-lessons
  "Link display RLV + POC exhibit".
  2026-12-09 (SRF/SCO/VSC, R164-R167): sheet deletes allow only ids owned by the sheet or its revision schedule and
  list the whole cascade in one dry run; set-parameter undo handles empty values; per-sheet baselines in
  expected.json; Group vs number prefix decided before the spec. Active document re-read before each dispatch (O73).
  2026-12-09 (ATZ, R168-R177, Q30): family swaps map connectors first; schedule growth moves neighbours; annotation
  targets never by connector walk; viewport titles and section boxes in obstacle rules; per-sheet revision numbering
  blocks ReorderRevisionSequence; revisions in date order; every annotation task gets a plot crop before it closes.
  2026-12-09 (PSD, R178-R187): pipe-delete cascades allow hosted spots and log them first; counts by tracked ids;
  scoped "nothing left" checks; Comments keys first; combo wye probed and HAND CONNECT fallback; PLAN collects all
  errors; tag types checked for what they print; ChangeTypeId -1 = retyped in place; fall budget per main at plan time.
  2026-12-09 (WA16, R188-R195): meter FU refresh by disconnect/reconnect; no clouds in 3D views (sheet-owned instead);
  cloud merges gate on the verifier's box; annotation that overlaps in the dry run is created, reported and moved after (J17, was R191); type parameters
  by spec with read-back; HAND-line follow-ups start with a find; recreated fittings verified by role.
  2026-12-10 (VCL): shared templates are edited with a preserve step (J10/R36 changed by Jeremy); link display copies
  via temp template + ApplyViewTemplateParameters (R158 corrected); scout what each target template controls (R196);
  port 8080 is shared by Revit 2025 and 2026: check its owner after Jeremy opens a Revit (O78).
  2026-12-11 (VCB/B17): revision numbers via single-value sequences (R197); delete cascades accepted by relationship
  (R198); bump the marker on every edit (R199); counts by route (R200); title-block type from the target family
  (R201); link plan views listed by level (R202); add-in DLL compile errors = restart Revit, not a debug (O82).
  2026-12-21 (24-071 PKP): place first, adjust after from a screenshot, never NO_GO on fit (J17/J19); shared sticky
  schedules checked for placements and edited by row label (R211-R214, R221-R223); baselines from the write script (R220);
  a committed write never returns FAILED (R228); no link-document reads or uncapped handlers in write scripts (R229);
  Z printed as level + offset (R232); piping types by name and classification (R234). Details in scripting-lessons
  "Pacific Edge parking PKP".
  2026-12-22 (24-071 OSB): shared labels in Type Mark, a warning-dismissing failure handler on every commit (R235);
  Syncora inserts are range-checked, screenshotted and logged (R236).

## Revision clouds via the API
- Draw the boundary loop **CLOCKWISE**: bottom-left → top-left → top-right → bottom-right → back to bottom-left.
  Clockwise makes the cloud arcs bulge outward. Counterclockwise produces inverted clouds (arcs pointing in).
- Coordinates are in the view's plane. In a plan or drafting view, "clockwise" means clockwise seen from above
  (signed area of the loop in XY is negative).
- `RevisionCloud.Create(document, view, revisionId, curves)` needs a Revision. Clouds cannot be placed on an
  issued revision. For tests, create a temporary unissued revision and delete it during cleanup. For production
  work, take the target revision (sequence/description) from the task or scout manifest; never invent one.
- Sizing: a TextNote's `get_BoundingBox(view)` came back tiny (~0.08 x 0.02 ft) in testing, i.e. it does not
  reflect the printed text extent. Size cloud boundaries from `TextNote.Width` (paper feet) x `view.Scale`
  plus line count x text size x view.Scale, or from explicit coordinates given in the task. Margin = 1/4" paper
  (0.0208 ft x view.Scale) unless told otherwise.
- The signed-area check proves vertex order, not appearance. Confirm the clockwise rule visually once per
  Revit version; until then the verifier marks "bulges outward" as inferred (pass=null with a note).
- Verifying orientation: read the cloud's sketch curves (`RevisionCloud.GetSketchCurves()`) and compute the
  signed area of the loop from the curve endpoints in order. Negative (clockwise) = arcs bulge outward = pass.
  Report the vertex order you observed.
- Delta tag (Jeremy standard, Pad 11 2026-11-02): every cloud gets one tag of family "Revision Tag", head at
  (cloud right edge - 0.17", cloud top + 0.08") on the sheet, so its bottom touches the cloud's top line from
  outside. Not centred over the cloud.
- A cloud and its tag must not touch or overlap another cloud, and must not cut a text line or tag. A cloud on a schedule row is
  inset by the arc sagitta so its arcs stay inside the row band; the tag is also tested against in-viewport text,
  existing tags and the sheet/title-block border lines (R84). Map model/view points to the sheet with
  swarm/library/revit/model-to-sheet.cs, never GetProjectionToSheetTransform for an absolute position (R82; its
  difference between two viewports is fine for alignment, R87). Grow the
  cloud to enclose the text, or merge touching clouds into one rectilinear outline cloud with one delta.
  Cloud only the changed items.
- Rotated views: rotate a plan view by rotating its crop region element (setting View.CropBox with a rotated
  transform does not rotate it), and recreate plan clouds from corners recorded in model coordinates.

## Grids in plumbing models
- Grids are **copy/monitored** into the plumbing model, not displayed from the linked arch model.
- Arch link annotations stay **off** on plumbing sheet views. Do not turn on linked-model annotation categories
  (grids, tags, text) in plumbing views to "get grids back"; use the copy/monitored grids.

## Transactions
- Prefer one batched transaction over many single-element calls. Use one `send_code_to_revit` call
  (transactionMode "auto") that does the whole task, rather than a sequence of create_* tool calls.
- Look elements up by query inside the script (names, types, categories), not by hard-coded ElementIds.
- Never Save or SynchronizeWithCentral from a script. One exception: the swarm orchestrator (main session) syncs
  around write batches with the exact template in MARKUP_SWARM_PROMPT.md, which orchestrator_guard.py allows
  (Jeremy, 2026-11-02). Agents never sync.

## Swarm run safety (swarm-upgrade, Jeremy 2026-11-04)
- Every write batch runs inside one transaction group and rolls back entirely on any failure.
- Never run a write without a snapshot for the current run id.
- A revision cloud task is not complete until the revision is in the sheet's revision schedule and the cloud is tagged.
- Before the first Revit call of a run, confirm the bridge is on the intended document (Document.Title + Revit
  version vs the project copy / registry entry manifests/active/<task_prefix>.json); on a mismatch run revit_instance status/list (the patched server already skips a port file
  whose port does not answer) and check every Addins/<year>/revit_mcp_plugin/mcp-port.txt (LESSONS O37).
- Writers send scripts by path: send_code_to_revit codeFile + expectSha256 + expectMarker from
  `revit_cs_check.py --emit-file`, never retyped code (LESSONS R70/R72).
