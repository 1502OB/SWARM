# Scripting lessons (Revit)

Moved here 2026-11-05 from the scripter prompt (build/gen_agents.py) so the guardrails live in the skill (AU CS2138).
Read before writing or fixing a script. New lessons go here, plus a one-line pointer in swarm/LESSONS.md.

## Compile and API facts (Bakersfield 26032, 2026-11-02)
- Known API facts: TransformWithBoundary has GetModelToProjectionTransform() (no GetTransform()); for
  NewTransitionFitting pass the PIPE connector first (a family connector first fails "owner should be flex duct or
  pipe"); a plumb branch off a 1/4 in/ft sloped pipe fails NewTeeFitting/NewTakeoffFitting angle checks: place the
  tee family manually, BreakCurve, ConnectTo; ElementId(long) / .Value on Revit 2024.
- Never hard-code a level, view or type NAME copied from another model (Pad 10's "PLUMBING - WV - FLOOR PLAN" is
  not in Pad 11): resolve levels by elevation and types by family + type name found in THIS model, and abort in
  preflight if not found. Firm-template system types can carry odd classifications (storm types classed
  SupplyHydronic): match system types by name as well as classification.
- Safety guards that compare before/after counts must exclude the ids the task deliberately deletes.
- Keep every return under ~3 KB: the bridge truncates longer returns and the writer loses the tail. Put long lists
  as counts plus first N ids.
- FormattedText has no Replace(): edit TextNote text with GetFormattedText(), find the index, then
  SetPlainText(new TextRange(start, len), newText) and SetFormattedText (keeps the formatting).
- New elements land on the ACTIVE workset. In the creating script set ELEM_PARTITION_PARAM on every new element to
  the workset of the elements it extends (storm piping = STORM), resolved by name in THIS model. Preflight checks each
  target view's range (cut/bottom/depth vs the new elements' elevations) and the workset's visibility in that view,
  and expected.json gets one "visible in view <name>" item per target view, not just "exists" (R22).

## Pad 11 lessons (Bakersfield 26032, 2026-11-02; swarm/LESSONS.md R23-R27)
- Rotating a plan view: setting View.CropBox with a rotated transform does NOT rotate the view (RightDirection stays
  +X, and the script deleted and recreated the clouds anyway). Rotate the crop region element (category Element,
  same name as the view; verify it in preflight) with ElementTransformUtils.RotateElement about a vertical axis
  through the crop center, with CropBoxVisible temporarily on. Keep the viewport box centre on the sheet unchanged.
  Before rotating, record each plan cloud's corners in MODEL coordinates; after, map them back to sheet coordinates
  and recreate each cloud clockwise with a new delta tag. expected.json checks RightDirection.
- After a 180 deg view rotation, check every keynote diamond and tag reads upright: diamonds need HandOrientation
  -X in a 180-rotated view (a "6" read as "9"). Report and flip the +X ones in the same batch.
- Revit revision cloud + delta tag (Jeremy standard): one "Revision Tag" per cloud, head at (cloud right edge
  - 0.17 in, cloud top + 0.08 in) paper, so the tag's bottom touches the top line outside the cloud. A new cloud and
  its tag box must not touch or overlap another cloud and must not cut a text line or a tag: grow it to enclose the
  text, or merge touching clouds into ONE rectilinear outline cloud with one delta (T10 "outline"). Cloud only
  changed items; use the revision named in the task.
- Elements returned by Connector.Owner become invalid after a delete in the same transaction: keep ElementIds and
  re-fetch with doc.GetElement. The API has no spot slope (manual list). Spot elevations work:
  NewSpotElevation with Reference.ParseFromStableRepresentation(doc, pipe.UniqueId + ":9:LINEAR"), then set
  "Display Elevations" = Bottom.
- Moving a tag/keynote/note off a clash: try both axes and take the smallest move that clears everything, and cap
  the move (default 6 ft model / 1 in paper); over the cap, abort that item and report it (T10b chose a 13 ft move
  along the long axis when 1.6 ft up was clear).
- Section/elevation heads whose view is on no sheet: hide them in the plumbing sheet views (they print as blank
  heads). Never delete the section.

## Revit lessons (Garden 25-088; swarm/LESSONS.md)
- Creating tags with leaders runs at about 1 tag/s; more than ~100 tags in one call passes the 300 s bridge timeout
  (the transaction still commits). If a task would create more, say so in your reply so it is split (2-3 views each).
- Tags placed in a dependent view belong to its parent and show in every dependent: tag through one view per parent
  and dedupe by distance (<= 2 ft), never by rounded coordinates (rounding to 1 ft made 131 duplicates).
- Locate targets by their exact current text/value, check the old value before changing it, and throw (rolling back
  the whole batch) on any mismatch. Never address schedule rows or cells by index: rows shift.
- The API cannot retarget view references or match lines, edit tag label formats, or set general Project Units
  accuracy other than 1E-06. Do not attempt these; reply "manual: <what>" so they go on Jeremy's worklist.
- Before any model-wide change (project units, a system type, a shared type), the task must cite a read-only side
  effect scan (0-decimal units would have misreported fractional WSFU 0.75/1.125/2.5 in 185 schedules). Stacked or
  odd tag labels usually come from the tag type's Yes/No label switches: fix by type parameter, not a new family.
- "Computed" values (DFU/FU, flow) settle only after commit. Never put a count or value the script computed inside
  its own transaction into expected.json; write the check and let the verifier read the settled value.
- Export/print by sheet number, never by sheet name (duplicate names overwrote each other's PDFs).

## Pacific Edge 24-071 lessons (2026-11-04..10; swarm/LESSONS.md R30-R46)
Bridge and script shape
- The script is the BODY of a method: no `class` declarations (CS1513 "} expected" / "Type or namespace definition ...
  expected"). Local functions and lambdas are fine. Interfaces that need an implementing class (IFailuresPreprocessor)
  cannot be written. IFamilyLoadOptions: use the Reflection.Emit helper in scripts/TB-T1.cs; writer_guard allows only
  `typeof(IFamilyLoadOptions).GetMethod("OnFamilyFound"|"OnSharedFamilyFound")` and blocks all other reflection (R40).
- The bridge hides thrown messages ("Exception has been thrown by the target of an invocation"). When a check fails
  BEFORE any change, `return "FAILED <task>: <reason>"`; throw only to roll back after changes, and put the reason in
  the message anyway. Wrap each risky call (Delete, NewFamilyInstance, NewTeeFitting) in try/catch and return
  ex.GetType().Name + ex.Message (R31).
- Plumbing types need full names in some bridge builds: `Autodesk.Revit.DB.Plumbing.Pipe`, `.PipeType`,
  `.PipingSystemType`, `.PlumbingUtils` (a `using` line is not allowed).
- EditFamily, LoadFamily and Document.Export(PDF) need transactionMode "none" (the project must not be modifiable);
  open your own Transaction inside the family document (R41).
Matching and editing
- Text matching: TextNote.Text contains "\r" line breaks; normalise with
  `Regex.Replace(t, @"\s+", " ").Trim().ToUpperInvariant()` before comparing (R30).
- Pinned elements throw on Delete: `if (e.Pinned) e.Pinned = false;` in the same transaction, then delete (R32).
- Workshared cloud model: an element borrowed by another user (WorksharingUtils.GetCheckoutStatus ==
  OwnedByOtherUser, e.g. Project Information owned by the architect) makes Revit raise an editing-request DIALOG that
  blocks the bridge until someone answers it (300 s timeout, every later call times out). The dryrun must check the
  checkout status of every element it will modify and RETURN FAILED with the owner name (R42).
Elevations and placement
- Level.Elevation can be survey-based (Elevation Base = Survey Point): in PLMB-24220-R25, Elevation 57.66 =
  internal 169.84. Internal Z = Level.ProjectElevation in that case. Never type an elevation; read it from the Level
  and check it against an existing element on that level (R34).
- Work-plane-based families (FamilyPlacementType.WorkPlaneBased): `NewFamilyInstance(sketchPlane.GetPlaneReference(),
  ...)` fails "Failed to create family instance on face"; `NewFamilyInstance(level.GetPlaneReference(), pt,
  XYZ.BasisX, symbol)` works. Check the family's connector classification in the dryrun: the 120D combo roof drain
  connector is SupplyHydronic, so SD pipes cannot connect to it (R35, R46).
- Sloped branch into a vertical riser: NewTeeFitting fails ("angle between connectors"); a second leader ending
  0.2-0.4 ft above an elbow-trimmed riser top cannot be teed either; leave those for a manual drag-join (see R20).
Views, templates, links
- New elements and links can be invisible because their WORKSET is hidden by default and the view uses
  UseGlobalSetting (24-071: A-OCEAN NORTH held the arch link, A-STORM the new storm pipes): set
  `view.SetWorksetVisibility(wsId, WorksetVisibility.Visible)` (template views: on the template) (R33).
- View templates cannot be View.Duplicate'd (CanViewBeDuplicated = false). Make a copy with
  `viewUsingTemplate.CreateViewTemplate()`, rename it, copy `GetNonControlledTemplateParameterIds()` from the
  original, and re-point only the target views. Since 2026-12-09 (Jeremy, 24-071 VCL) a change for one building's
  views goes into the SHARED template with a preserve step (copy its values onto the other views first, read back),
  not into a per-building copy (R36/J10 as changed).
- RevitLinkGraphicsSettings exposes only LinkVisibilityType, LinkedViewId, ViewRange, ObjectStyles, NestedLinks,
  ViewFilterType, ColorFill: no per-category control. "By Linked View" shows whatever the linked view shows (grids
  included). To hide linked grids keep the same LinkedViewId with LinkVisibilityType = Custom and hide OST_Grids in
  the host view (24-071 F-P2.04 test, then 18 views) (R37).
- Match a host plan view to the arch background view by level ProjectElevation (within 1 ft) and building prefix,
  not by level name (arch "SURF - LEVEL 1 (BEACH)" vs host "SURF - BEACH LEVEL"); use "BACKGROUND FLOOR PLAN", not
  the RCP backgrounds (R37).
Schedules and parameters
- ScheduleFilter Contains/BeginsWith work only on string fields; ElementId fields (Level) reject them with "The field
  and filter type cannot be used to filter this ScheduleDefinition"; filters are AND-only. Tag a string field
  (e.g. Comments) or filter Equal on an ElementId (R38).
- Schedule titles: a dark fill with white text prints black-on-dark in grayscale/black-line plots; use a white cell
  with black bold text. Set TableCellStyleOverrideOptions (BackgroundColor, FontColor, Bold = true) before
  SetCellStyle. Column headings live in Body row 0; turn group ShowHeader/ShowFooter off for a one-row-per-type
  count schedule (R39).
- Consultant shared parameters (BIMxP): ParameterUtils.DownloadParameter with "parameters.<guid>:1.0.0" threw
  ArgumentException. Recreate with the architect's exact GUID: temp shared parameter file
  (ExternalDefinitionCreationOptions.GUID), BindingMap.Insert(def, InstanceBinding(Sheets), GroupTypeId.Data), restore
  Application.SharedParametersFilename in finally. Delete a same-name NON-shared project parameter first. A
  linked-model schedule reads sheet parameters by GUID (R43).
Plotting
- MCP batch_export: paper sizes only (no colour, no sheet size), and its replies lag by one call. Find each PDF on
  disk and confirm the sheet number text is on the page. For deliverable sets use Document.Export(folder, sheetIds,
  PDFExportOptions{ColorDepth = GrayScale, PaperFormat = ExportPaperFormat.Default (sheet size), Combine = true,
  FileName, Hide* = true}) (scripts/P71-PDF-T1.cs) and add bookmarks with tools/bookmark_set.py (R44).

## Pacific Edge 24-071 P71 lessons (2026-11-10 afternoon; swarm/LESSONS.md R47-R58, Q27; retro/20261110-p71.md)
Dry runs
- A dry run must reach Commit. transactionMode "none": TransactionGroup.Start(); Transaction.Start(); ...;
  t.Commit(); group.RollBack(). Capture commit-time failures with a lambda on
  document.Application.FailuresProcessing (record GetSeverity, GetDescriptionText, GetFailingElementIds; on errors
  SetProcessingResult(ProceedWithRollBack)); remove the handler in finally. No class is needed. Return
  "commit: Committed|RolledBack failureTotal=<n>" and the failure list in BOTH dry run and real run. A pre-Commit
  dry run passed P71-SAN-T1 v2; the real Commit then failed ("Line is too short", "opposite direction") and Revit
  crashed (R47).
- Stage irreversible deletes/moves (stage A) apart from new geometry (stage B); each stage is idempotent and gets
  its own dry run (parameters ["dryrun","A"|"B"|"AB"]).
- Self-checks before Commit roll back only on hard faults (< 0.1 ft, flipped direction, no fall); "preferred"
  lengths are info. Always build the full report, then roll back (R49).
- Report every property expected.json checks per element (level, workset, symbol, host, Z) and name every
  cascade-deleted id (Document.Delete return) by category + type before the rollback (R50).
- Cosmetic calls are non-fatal: FormatOptions.IsValidAccuracy / UnitUtils.IsValidForSpec first; plain counts use
  UnitTypeId.Fixed (General with Accuracy 1.0 threw and rolled back the whole schedule build, P71-SIDX-T1) (R54).
Piping (extends R20)
- Branch to a sloped main: level stub, perpendicular tee, or a tee family + PlumbingUtils.BreakCurve + ConnectTo.
  Never NewTeeFitting / NewTakeoffFitting from a sloped or vertical pipe ("angle too small or too large"; takeoff:
  "No routing preference for takeoff set for this PipeType"); never tee a vertical into a horizontal header.
- Spacing: >= 2.0 ft between tees, >= 1.5 ft horizontal runs, >= 0.5 ft drops, no X jog shorter than 2x the fitting
  take-off, a diagonal is one straight run. Budget the fall first (1/4 in/ft from the tie up); a leg with no fall is
  reported, not drawn. Pattern: swarm/library/revit/pipe-branch-to-main.cs (from P71-SAN-T1.v6.cs, written clean:
  35 pipes, 26 fittings, 0 failures) (R48).
Elements and ids
- CopyElement keeps the SOURCE element's level/host (a WC copied on BEACH LEVEL landed on PARKING - LEVEL B2): set
  FAMILY_LEVEL_PARAM and restore Z with INSTANCE_ELEVATION_PARAM (scripts/P71-SAN-T2.cs) (R50).
- Return all ids the commit created (before/after id sets over the categories touched), incl. Revit-spawned
  fittings; never "id > N": other users edit the model at the same time (R51).
- Warnings are not counted in the script (before regeneration: 476 -> 476 in-script, 476 -> 505 real). The writer
  calls get_warnings before and after (R52).
- Fully qualify EVERY type in Autodesk.Revit.DB.Plumbing / .Mechanical / .Electrical, enums too:
  Autodesk.Revit.DB.Plumbing.PipeSystemType.Sanitary ("'PipeSystemType' is inaccessible due to its protection
  level"). revit_api_check.py does not test this (R56).
Schedules
- A schedule made in the same session reads blank from TableSectionData.GetCellText until regenerated: check cell
  text and row counts on the sheet PDF (visual-verifier), not via the API (R55).

## 23-073 Blocks 6&7, 25-076, 26036 CFA, 25-061 WF lessons (2026-11-09..16; swarm/LESSONS.md R59-R85, O34, O37)
Returns, size, dry runs
- The bridge truncates returns at ~3 KB: `done=/skipped=/failed=` and cleanup_params first, capped detail after; <= 2.3 KB
  on every path (R59). Writers retype nothing: since 2026-11-25 they send the FILE (send_code_to_revit codeFile +
  expectSha256 from the gate + expectMarker = the line-1 "// <task-id> v<n>"), so length is not a transcription risk
  (R70/R72). Still stage by concern (delete vs create, one dry run each); over ~1500 lines needs a reason. One long
  script per writer (R62).
- SAFETY (R77): a commit-then-rollback dry run PERSISTED view edits (rename, crop, HideElements, viewport
  SetBoxCenter, detail curves; CFA T16a v3); pipes rolled back fine. Check grp.Start()/grp.RollBack() statuses, re-read
  the model after RollBack, return ROLLBACK_FAILED on leftovers. View/sheet/annotation dry runs are read-only.
  Viewport crop/scale/SetBoxCenter can move LabelOffset: restore it.
- Simulate a risky step inside a rolled-back SubTransaction in the dry run; T9a dry runs said GO, real runs failed (R73).
Parameters and names
- Parameter.Set(string) on a generic-annotation 'Note Text' reads back the OLD value until document.Regenerate()
  (CB6-R1-T3 v3 rolled back a good edit). Compare after Regenerate; report Set()==false separately (R63).
- Formula-driven family values (GI 'Holding Capacity') are read-only: change the driving dimension (R68).
- Names exactly: built-in line styles '<Thin Lines>'; LookupParameter is case-sensitive (LENGTH/WIDTH/HEIGHT) (R71).
- Revision tag in IMEG-based models: family 'MEP_Tag_Revision', type 'Revision Tag' (R64).
  RevisionNumberingSequenceId cannot be set to InvalidElementId (throws): skip it (R66).
Annotation placement
- Clash-check against MEP element boxes (pipes: centre line + radius; fittings, accessories, equipment), not only
  text/tags; size clouds from boxes measured after Regenerate; cloud the text only, never the equipment it points to
  (R67). TextNote.get_BoundingBox(view) spans its leader: box leadered notes from Coord/Width/Height/alignment and
  test the leader as segments (R69).
- Model/view point -> sheet = vp.GetBoxCenter() + ((P - cropCentre) . view.Right, (P - cropCentre) . view.Up) /
  view.Scale. GetProjectionToSheetTransform on model points gave ~(147, 209) ft twice (WF-R1-T1 v1, v2). Assert the
  point is inside vp.GetBoxOutline(). Helper: swarm/library/revit/model-to-sheet.cs (R82).
- Viewport.GetLabelOutline can be far off (off-sheet Y) right after a scale/crop change, even after Regenerate (R76).
- Clouds on schedule rows: inset by the arc sagitta; tags clear of in-viewport text, tags and title-block borders (R84).
- FilledRegion.Create is not allowed on a ViewSheet: opaque-background TextNoteType or a scale-1 drafting view (R61).
Pipes, systems, families
- SetSystemType on a pipe connected to another system retypes the WHOLE network (25-076: building drain -> VENT, 0 FU).
  Disconnect, retype the isolated pipes, reconnect, verify both systems (R60). Per-pipe RBS_PIPING_SYSTEM_TYPE_PARAM
  Set returns true and reverts after Regenerate: divide the PipingSystem, retype the system element (R73).
- Deleting a pipe/fitting cascades to its centerline sub-element: class Element, OST_PipeCurvesCenterLine (-2008045) /
  OST_PipeFittingCenterLine (-2008072), not OST_CenterLines; allow exactly these in cascade guards (R75).
- Leg length between fittings = routing-preference take-offs + 0.5 ft (rolled-back probe), never planned C-C (R81).
- Wye-only pipe type: vent off a horizontal drain = 45deg wye rolled up + 1/8 bend (R79); off a sloped 3 in main no
  tee variant works: riser unconnected, tie manual; never move the main (R80).
- Work-plane-based floor drains: NewReferencePlane + GetReference (a SketchPlane reference fails "on face"; a level
  plane can't be moved off the level); P-traps placed by point lie flat: no trap families (R78).
- Hosted families ignore MoveElement in Z: use INSTANCE_FREE_HOST_OFFSET_PARAM / Elevation from Level, find the sign
  live, check connector Z after Regenerate (R74).
Scouting and bridge
- A scout "not found" lists its exact search; schedules: Header, Body and Footer sections; text: every TextNote on every
  sheet and every view on the named sheets (R83). An index from another document is not evidence (O34).
- The bridge picked a stale mcp-port.txt (2026 file, 8081) over the live Revit 2024 (8080): confirm Document.Title and
  version on the first call (O37). Since 2026-11-25 the patched server skips a port file whose port does not answer
  (revit_instance status shows portFiles / liveFallbackPort); with two live Revits use revit_instance select.

## Village 24-071 VSV lessons (2026-11-19; swarm/LESSONS.md R76/R77/R82/R86-R92, O39; run 20261119-VSV)
Dry runs
- A commit-then-rollback dry run of a view/sheet script persisted AGAIN (VSV-P1-T1 attempt 3: title block types, sheet
  names, key plans, a deleted TB and viewport centres stayed, though the return said "group rolled back"); the ENL dry
  runs rolled back. View/sheet/viewport/name edits: read-only dry run. Writers probe read-only after EVERY dry run
  (counts of created things, one changed value per kind) and stop on any leftover (R77/R86).
Cross-document sheet placement (arch sheet -> plumbing sheet)
- The viewport box centre is not a match: the box includes annotation crop and annotations outside the crop, so its
  size differs between documents (S-P1.01 was 43 in off with annotation crop off).
- Align by a model point: P = source view crop centre (world XY);
  delta = srcVp.GetProjectionToSheetTransform().OfPoint(P) - tgtVp.GetProjectionToSheetTransform().OfPoint(P), sheet XY;
  tgtVp.SetBoxCenter(current + delta) keeping Z; Regenerate; read back <= 0.01 in (fatal > 0.05). Verified 0.0005 in on
  15 + 14 sheets, plots matched (R87).
- Reconciling with R82: GetProjectionToSheetTransform takes projection-space points; an ABSOLUTE sheet position from a
  raw model point was nonsense on 25-061 WF (~147, 209 ft): use library/revit/model-to-sheet.cs for those. The
  DIFFERENCE of the same model point through two viewports is valid when both are unrotated plan views at the same
  scale and the link transform is identity (check all three; any projection-space offset cancels).
- Compare points across documents in XY only: GetBoxCenter Z differs between documents (attempts 1-2 rolled back on a
  3D DistanceTo of equal XY points).
- View titles: after alignment set LabelLineLength = source, copy LabelOffset, then correct LabelOffset by the
  sheet-XY difference of the GetLabelOutline() lower-left corners (up to 3 passes). LabelOffset is relative to the
  box, so a plain copy lands wrong (R76).
Templates, types, source model
- A copied view template used by views of several scales must list VIEW_SCALE, VIEW_SCALE_PULLDOWN_IMPERIAL and
  VIEW_SCALE_PULLDOWN_METRIC in SetNonControlledTemplateParameterIds; set View.Scale AFTER assigning the template and
  read it back (B-P6.21 restroom came out 1:48 instead of 1:24) (R90).
- Viewport types (and their title family) missing in the target: ElementTransformUtils.CopyElements from the source
  document in preflight, after a name pre-check (an existing name raises a duplicate-types dialog) (R91).
- Reading the arch model (scouts and planned cross-model copies only, R229): when the detached arch document is not open, fall back to the loaded link
  (RevitLinkInstance.GetLinkDocument), after checking the link transform is identity; report which was used (R92;
  written into VSV-ENL-T1.cs attempt 6, ran from the link).
Exports, warnings, bridge
- Visual PDFs: a read-only Document.Export script (scripts/VSV-ENL-PDF.cs: PDFExportOptions per sheet, Combine, file
  named by sheet number with '&'/spaces replaced, File.Exists + size in the return), run alone. batch_export run twice
  at once wrote nothing, then stuck on a stale reply, and Revit crashed while a verifier queried in parallel (O39, R65).
- get_warnings caps at 500: equal counts at the cap prove nothing; compare ids/descriptions (R52).
- After a send_code timeout replies can lag one call: put a marker in the first return token and check it; confirm
  state with Document.IsModified or an id count (R88). Scope queries to the task's ids: a model-wide callout-parent
  scan timed out and jammed the queue for later calls (R89).
- Revit's 'Changes Not Synchronized with Central' reminder blocks the bridge mid-run; Cancel lets it continue (O23).

## Erewhon 26021 ECM lessons (2026-11-20; swarm/LESSONS.md R37/R52/R58/R66/R67/R75/R93-R99, O39; run 20261117-ECM)
Dry runs for layout and sheet changes
- Own-Transaction pattern (transactionMode none): one Transaction; the dry run performs everything, measures
  (positions, extents, overlaps, margins), then Transaction.RollBack() and checks the returned status. It rolled back
  cleanly on every ECM run and is the only real test for layout/sheet changes. Never Commit inside a TransactionGroup
  and then group.RollBack() (R86). The writer still probes after the dry run (R77). revit_cs_check's L5
  'dryrun-order' warning fires on this pattern: a known false positive (R99).
Sheet text and schedules
- Anchor notes to a NAMED ScheduleSheetInstance / element id from a scout, never a guessed table title: on P001 the
  'FIXTURE UNIT REFERENCE' table lived inside one 'Sticky-P0.5 Design Criteria' schedule. Drawing-area edges come from
  the exported PDF's border line (measure it), not the title-block bbox plus a guess (the B01 note crossed the thick
  left border). Keep >= 0.02 ft margin to every limit in layout checks. A heading needs a bold 1/8 in text type:
  create it when absent (R93).
- Sticky (text) schedules hold their text in HEADER section cells; get_schedule_data reads the body (blank). Edit with
  schedule.GetTableData().GetSectionData(SectionType.Header).SetCellText(r, c, text). Before splitting text across
  cells, check which cells print (P000: r5c1 printed, a twin schedule's r4c1 did not). A range delete removes the whole
  table body, titles AND their rows; verify on the export (R96).
- Schedule width is driven by the BODY columns: when trimming header columns, scale the body column widths to the
  kept header width. Header row heights do not auto-fit (a small SetRowHeight stays small and clips): compute from text
  length / column width (~10 chars/in at 3/32 in text, 0.17 in per line + 0.08 in) and only ever shrink (R97).
- Moving content between sheets: ScheduleSheetInstance.Create on the target sheet, then delete the old instance; text
  notes one at a time with ElementTransformUtils.CopyElements(srcView, ids, dstView, Transform.Identity, opts) + delete
  the original. Combine/renumber sheets in ONE own-Transaction script with a full dry run that rolls back (R98;
  scripts/ECM-CMB-T1.cs).
Revisions, links, matching
- New revision on a no-delta issue: copy RevisionNumberingSequenceId from an existing row (its value was
  InvalidElementId; copying it worked and blanked the '1'), never construct it (R66; scripts/ECM-D1-T2.cs).
- RevitLinkGraphicsSettings.LinkedViewId lives in link.GetLinkDocument(); host document.GetElement returns null and the
  .Name call throws a bare 'target of an invocation' (R37).
- Cleanouts: name contains "CO" or "CLEANOUT", case-insensitive (storm COs are 'FloorCleanout_Round1 | TWO-WAY').
  'West/east stubs' map by scout XY, never by network numbering (R94).
- Annotation obstacles: pipe centrelines buffered by OD/2 + 1/16 in paper, fixtures/accessories and all view
  annotations (R67).
Pipe resize (scripts/ECM-GAS-T1.v6.cs, 6 attempts)
- Explicit element list from the scout; no connector walk through FamilyInstances (v1 escaped through gas meters and
  tenant boxes into other networks).
- Connector.Radius only when Shape == ConnectorProfileType.Round && Domain == Domain.DomainPiping (v2 threw).
- Resizing pipes does not resize generic fittings: set their writable 'Nominal Radius' (Double; any spec, not only
  Length: v4 skipped it); recreate transitions; delete redundant ones and ConnectTo (v3, v6).
- Deleting a fitting cascades to its own centerline sub-element (OST_PipeFittingCenterLine): benign (R75; v5's gate
  rejected it). Compare connector snapshots as unordered sets (v5 compared in connector order) (R95).
Exports, warnings, API checks
- Never batch_export, for checks or sets: it returned the previous path three times on an idle bridge. Document.Export
  + PDFExportOptions, one sheet per call, Combine=true so FileName is honoured (scripts/ECM-D2-T1.cs). Export never
  overwrites (it appends -1): delete or move stale files first and check name + size (O39, R65).
- get_warnings returning exactly 500 is its cap: count with document.GetWarnings().Count (R52).
- revit_api_check.py does not index enum members (BuiltInParameter.*, BuiltInCategory.* report NOT FOUND): grep
  revit-api references/db-b-c.md for " NAME = "; the revit_cs_check compile decides (R58).

## Aritzia 26030 ATZ lessons (2026-11-25 roll-in; swarm/LESSONS.md R101-R124, O53-O56; run 20261120-ATZ)
Script shape
- One top-level try around EVERYTHING, pre-checks included; its catch returns "FAILED @<stage>: <type>: <message> |
  <first frame>". R2-T1 and R13-T1 v1 threw before their try and returned a bare 'Object reference' / 'target of an
  invocation'; each cost a debug cycle (R116; revit_cs_check L16 is an error on writing scripts).
- A change task whose dry run would edit 0 is NO_OP = failed; the dry run states would_edit=<n> (R27 v2 targeted the
  wrong schedule and logged success with done=0) (R122).
- Never commit a DELETE stage before its REBUILD stage has a dry-run GO; pair them in one TransactionGroup or dry-run
  the rebuild against the deleted state in a rolled-back group (R20: the 2x1-1/2 reducer could not be recreated, the
  model was recovered by discard and reopen) (R101).
- After document.Delete or a RollBack, read nothing from a pre-captured wrapper (Pipe, Line, Connector): capture ids,
  diameters and XYZ first. A rollback re-read takes each id in its own try/catch (unreadable created id = gone);
  ROLLBACK_FAILED only on a readable mismatch (R25 v2/v3 reported ROLLBACK_FAILED on a clean model) (R119).
Pipes and fittings
- Setting size/radius on a fitting connected in a network can raise "The family is connected in a network and can no
  longer keep the connectivity. Disconnect the family from the network?" (OK/Cancel), a modal that FailuresProcessing
  never sees (R17 v1 timed out until Jeremy answered). Delete and recreate instead, or register
  UIApplication.DialogBoxShowing (OverrideResult Cancel, log DialogId, dry run NO_GO on any dialog). With that handler
  in place, resizing a connected wye branch via 'Nominal Radius 2' inside a delete+rebuild group worked (R118/R109).
- Plan connections from the scout's connector list: size, BasisZ, joined to pipe / fitting / free, neighbouring pipes
  < 0.3 ft (R17: 3488613 was a 0.05 ft stub; R15-T2: DW-1's connector points (0,0,-1); R20-T2: vent connector 2 in > the
  1-1/2 in route, which needs the reducer kept, CPC 703.2) (R123/R103).
- A geometry probe cannot say GO for a fitting: create it in a rolled-back SubTransaction and report Revit's answer
  (R13-T2 / R19 probes said GO, NewTeeFitting then refused "angle between them is too small or too large") (R124/R106).
- 45-deg wye on a sloped horizontal main (R107, R13-T2 A.v4 from the ChatGPT second opinion, manifests/ATZ-WYE.chatgpt.md):
  place the wye FamilyInstance, set 'Nominal Radius n' from an explicit sizeMap ("1,2|3" = run|branch for
  120D_Wye 45 Deg Tee Reducing), 3D-align the run to the main's flow vector and roll about it for arm grade,
  BreakCurve after placement, trim to port origins, ConnectTo, check |Nport+Nend|.
- Document.LoadFamily(path) returned false with no exception for 3 complete library .rfa files on L:. Copy to a local
  temp folder and LoadFamily(localPath, out Family) in the script's own Transaction (mode none) with a logging dialog
  handler: all 3 (Revit 2021 families) loaded first try (R108/R110).
- Library accessories may size by TYPE params (filter: 'Connection RADIUS' drives the connector), and some regenerate
  only in their rated range (dual check 1/4-3/8 fails at 1/2): probe with a +0.01 driver search before placing (R112).
Views, links, tags, sheets
- RevitLinkGraphicsSettings ByHostView makes the link follow the host's phase filter (plans on 'Show All' then show the
  arch demolition): use Custom + SetPhase/SetPhaseFilter on the link ids, no LinkedViewId (R111).
- Tag matching: TagText reads "3.000000 FU"; match by regex 3(\.0+)?\s*FU on normalised text; test the tag's text box
  (not its head point) against the target rect; in iso views far tags project onto the same sheet spot, so they are
  obstacles; apply the resolved subset and list unresolved items (R12-T1/T2) (R121).
- Deleting a pipe piece deletes its size tags: scripts that split pipes record and re-create them (ACC-T2 v5/v6) (O55).
- Riser/isometric tag auto-layout did not converge in 5 versions (text box shifts 0.5-1.8 in with leader side): do
  not script it; at most offer duplicate-tag deletion (R113).
- View3D.Duplicate(WithDetailing) then a smaller section box leaves the copied tags/notes of hosts outside the box
  floating: delete that orphan annotation in the same task (R114).
- Tag/size stages skip and report views with crop off or an unlocked 3D view (O53).
- Schedule/sticky text: find each row's label column by scanning that row (R9-T1: row 13's label 'B.' was in col 0,
  not row 12's column) (R120); the OLD fragment can change in an earlier task of the run (R5 -> R26): re-derive it and
  give the script a read-only "find" mode (R104); scout which schedule prints the string (R27 v2 searched the symbol
  legend; abbreviations were in 'P5.00 ABBREVIATIONS') (R105).
- Title block date: scout which parameter the label reads (ATZ: sheet shared 'Project Start Date', GUID 3d21cc7a-...,
  not SHEET_ISSUE_DATE) (R102). 'Drawn By' may live in SHEET_DRAWN_BY, shared 'MEP_Drawn By' and a second 'Drawn By':
  set all by Definition.Name and check the printed sheet (R115).
- Packing viewports: measure GetBoxOutline + label first and try all orders; find the title-strip edge from geometry
  (it fell back to tbMinX + 3.6 ft) (O56).

## Village move VSM lessons (2026-11-25 roll-in; swarm/LESSONS.md R125-R134; run 20261123-VSM, PLMB-24220-R25 -> VILLAGE)
- Every cross-document CopyElements that brings a keynote-bearing element (schedule, keynote tag family, view template,
  detail item with a keynote param) raised a modal 'Duplicate Types' (Keynoting Settings : Standard) when the two
  models point at different keynote files: 4 timeouts, 4 Jeremy clicks. Compare keynote file + numbering first; align
  them only with Jeremy's OK (a model setting); even then expect the dialog: mark the script "dialog likely" (R125).
- A script that can hit a modal writes STARTED/DONE progress and its final return to
  manifests/<task>.<mode>.<requestId>.result.txt before returning; the writer rewrites write.json from it after the
  dialog clears (result_source "file") (R126).
- Never hard-code a count from the plan: R25 has 16 Village levels (an extra 'COAST - NEW BASEMENT LEVEL'); copy all
  that match and require the N the sheets use; scouts quote the query behind every count (R127).
- Sheet parameters: VILLAGE had 'Sheet Sort / Sheet Group / Sub-Discipline' while R25 had both 'SHEET Category' (filled)
  and 'Sheet Category' (empty); a case-insensitive match took the empty ones. Match exact-case; when two differ only
  by case, choose by non-empty count and say which (R128; extends R71).
- View graphics not driven by the template (RevitLinkGraphicsSettings per view, GetCategoryHidden /
  GetCategoryOverrides, filters, detail level, phase filter, view range) and project standards (object styles, line
  patterns, text and filled-region types) need their own task BEFORE sheets: SHT-T1 failed visual (grids printed,
  faint arch, 4x border bars) and VG-T1 changed 2,530 per-view settings afterwards (R129).
- The line weight table has no API: Jeremy's Transfer Project Standards (Object Styles + Line Weights) is the first
  manual step; do not script model-category object styles one by one (R130).
- Category.SetLinePatternId accepts only a LinePatternElement id or LinePatternElement.GetSolidPatternId():
  InvalidElementId threw ArgumentException (VG-T1 B failed=3) (R131).
- Create or map every filled-region, detail-group, detail-item and text type the copied annotation uses in LOAD; a
  group type clash only warned and made 'Setback (Don't Delete) 2'; area/room tags need the scheme and rooms: list them
  as hand items in the plan (R132).
- A view range that uses a level the target lacks (PARKING - LEVEL B1) is reported in the dry run as a hand item (R133).
- The dry run's FailuresProcessing must record warnings too; GO = failureTotal 0 for errors AND warnings (R134).

Cross-document sheet move checklist (retro 20261123-VSM; what must be copied besides sheets and views):
Plan these as LOAD/STANDARDS tasks BEFORE the sheet build; the ones marked [hand] have no API.

1. Project information (all values the title blocks print) and revision list/sequence. [R91 style copy]
2. Levels, scope boxes, grids (copy/monitor), through the link transform T (read both link positions live).
3. Title block families and types; viewport types and their title families ('RDC View Title').
4. View templates (non-controlled lists, incl. VIEW_SCALE entries - R90), view filters, phase filters.
5. Line patterns, line styles and object styles for annotation AND model categories; line weight table [hand: Transfer Project Standards, Line Weights + Object Styles, run first].
6. Text types, dimension types, filled-region types, detail-item/tag families and types, detail group types.
7. Keynote settings (file path, numbering) and the keynote schedule; expect Duplicate Types dialogs (P1).
8. Sheet, view and viewport parameters bound to Sheets/Views: names exact case, storage type, shared-parameter file and GUID (P4).
9. Per-view graphics NOT driven by the template: link display (RevitLinkGraphicsSettings), category visibility/overrides, view range with its levels, detail level, discipline, phase filter, annotation crop (P5, P9).
10. Schedule appearance: header text types, cell borders, show-headers flags, column widths.
11. Sheet browser organization (e.g. 'RDC Standard' folders) [hand]; sheet sort order.
12. Annotation that does not copy: tags that need source elements (pipe tags, spot elevations, dimensions), detail-item tags, area/room tags: list counts and names as a hand list at plan time.
13. Worksets and their view visibility (hidden-by-default worksets, R33); active workset for new elements (R22).
14. Link: type, position, workset; arch background views the plan views follow.
15. Cleanup of the target's template content last (sheets/views not on the new sheets), keeping view templates, browser views, and levels the target needs; the active view ({3D}) cannot be deleted.
16. Verify order: verifier (counts, params, alignment), export, visual-verifier on every sheet (Q25), then the manual list for Jeremy; sync after each verified batch (O35).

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

## Parking move VPK + pipe copy VPP (2026-11-30 roll-in; swarm/LESSONS.md R144-R157, O61-O64; runs 20261130-VPK and 20261130-VPP, PLMB-24220-R25 -> VILLAGE)
- Workset preflight: fail only when Workset.Owner is another user; an unowned workset is writable (Revit borrows on
  edit). Requiring IsEditable NO_GO'd VPK-LOAD-T1 on 'X-SHARED LEVEL & GRIDS' (R144, extends R42).
- Warnings: write the TOTAL (get_warnings total / GetWarnings().Count) after the commit in a separate call; a commit
  that reports failureTotal > 0 is reconciled with it. VPK-LOAD wrote 0 over 15; VPP reported a sample of 15 for 84 (R145, extends R52).
- Sections across documents: CreateSection from the source CropBox gave a mirrored frame (ViewDirection wrong); the
  box rotated 180 deg about Y (BasisX/BasisZ, Min/Max X and Z negated and swapped) matched. The new section also sat
  8-51 ft off: move the section viewer element to the source origin, then set CropBox (method that worked, residual
  0.001 ft); verify direction, origin, world box and far clip (R146).
- Annotation with a type clash: copy it with the destination type (Duplicate Types auto-OK keeps it); VPK stage B
  skipped 34 (match-line groups, RD-HATCH, a text type) and needed a fix task. Detail group types come out as
  'X 2'/'X 3': list a merge hand item (R147, extends R132).
- TextNotes in a 3D view do not copy view-to-view across documents ("view cannot be used as a source"): recreate with
  TextNote.Create (type by name, text, width, leaders) and compare with the source (R148).
- Tag types: LOAD copies every tag type the moved views' tags use (ROOF_AREA_TAG_R20 was missing: 31 tags waited for a
  second fix task); tag scopes find the host level from LevelId, the reference level or the Schedule Level parameter
  (2 fixtures had only Schedule Level: 85 counted vs 87 real) (R149).
- Dry-run probes test existence: a probe that read IsFilterApplied on a filter the rollback removed threw and reported
  a false ROLLBACK_FAILED. Missing id = rolled back; probe in its own try/catch; same collector as the script (R150).
- 3D viewports with crop off: box centres differ between documents (extent follows visible content); VPK placed the
  P2 isometrics off the sheet. Align by a model point: View.GetModelToProjectionTransforms() then
  Viewport.GetProjectionToSheetTransform(), source minus target, SetBoxCenter; check a second point (R151, extends R87).
- Family cleanups: Document.Delete of a Family deletes its placed instances too. Simulate each Delete in a rolled-back
  SubTransaction and refuse any cascade beyond the listed ids, their symbols and the pipe/fitting centerline categories
  (OST_PipeCurvesCenterLine -2008045, OST_PipeFittingCenterLine -2008072) (R152).
- Kept families: template families that differ from the source only in IfcGUID / Workset / Company_ID (+2 params) are
  kept (LOAD lists them; kept.txt final before the first COPY dry run). The pairing key reduces BOTH documents' family
  names to the kept stem: VILLAGE already had 'BEND - PVC - SCH 40 - DWV1' and the copy mapped onto it (6 HARD
  'TYPE DIFFERS' at d=0 until v2). The renamed-duplicate guard covers nested families (R153).
- Run flags come from the scout: level-hosted elements need allowdev, the gap budget allowgaps=<n>; put them in the
  task brief (R154).
- Pipe copies per level group (~250 elements, bottom up) with map json per group and cross-group join repair: VPP
  757 elements in 3 groups, 677 joins, 31 repaired across groups, 0 lost, max shift 0.008 ft; OSP's one 1487-element
  batch rolled back unexplained. Flow-calculation warnings (about one per copied system) are expected (R155).
- Per-view workset visibility is part of view graphics: R25 views hid pipes (workset visibility) that VILLAGE showed
  after the copy; VG copies it by workset NAME and verify compares visible counts per view (R156, extends R33).
- Tag compares check LeaderEndCondition only when HasLeader is true (R157).

Cross-document move / model copy checklist additions (VPK, VPP):
23. Workset guard = owned by another user only (R144).
24. Tag types of the moved views' tags in LOAD; host level by LevelId / reference / Schedule Level (R149).
25. Sections: 180-deg frame candidate + viewer move + full readback (R146); 3D crop-off viewports by model point (R151).
26. Type clashes copy with destination types; 3D view text recreated (R147/R148).
27. Gate: grid labels source vs target links, routing preferences (default keep target), copy groups, run flags (O61, R154, R155).
28. Kept families final before COPY; kept-stem key on both documents; cleanup simulates deletes (R152/R153).
29. Per-view workset visibility copied; visible-count compare per view (R156).
30. Warnings as totals; probes by existence with the script's collector (R145/R150).

## Link display RLV + POC exhibit (2026-12-09 roll-in; swarm/LESSONS.md R158-R163, O65-O68; runs 20261130-RLV and 20261203-POC, PLMB-24220-R25)
- Link display: V/G Revit Links has a TYPE row (RevitLinkType: "Custom" + linked view, link on/off) and instance rows
  under it. v3 copied instance rows only and the view stayed "By host view". CORRECTED 2026-12-09 (24-071 VCL):
  Get/SetLinkOverrides copies the rows (mode, linked view, phase) but not the V/G halftone or Jeremy's per-link
  annotation categories (pilot B-P1.03 plotted the arch black with WC-1/L-1/BT-1 tags). Copy with a temp template
  from the reference view controlling only VIS_GRAPHICS_RVT_LINKS, ApplyViewTemplateParameters on each target, then
  retarget LinkedViewId by name/level in the link document (last: the apply overwrites the whole row), delete the temp
  template; pilot one view and compare plots (VCL-VG-T2: 71 edits / 38 views). Hidden state = Element.IsHidden(view)
  (R158; scripts/R25-LV-T1.v4.cs is superseded for the halftone case).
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

## Morning Vista WA16 (2026-12-09 roll-in; swarm/LESSONS.md R188-R195; retro/20261207-WA16.md)
- Meter FU (R188, T2/T3): CWFU type edit did not reach the downstream pipe Fixture Units; disconnect (commit) and
  reconnect (commit) the same pairs, then read FU (T2 PROBE-R2: GetAssociateFamilyParameterId first).
- No revision clouds in 3D views (R189, T4/T8): sheet-owned cloud around the viewport content, same revision.
- Cloud merge (R190, T6/T9/T13): delete cascade ~22 ids (delta tag, sketch lines, sketch dims); gate overlap with
  the verifier's box incl. the arc margin, against every cloud in the view.
- SUPERSEDED 2026-12-16 by J17 (create, report the overlap, then move). Was: clashing annotation is not created (R191, T3/T4/T5 verify FAIL on overlaps the dry run had reported).
- Type parameter specs (R192, T5/T6/T9): 230 V = 2475.699 internal; Number/Integer plain; read back; 0 left = FAIL.
- HAND-line follow-ups start with find (R193, T7 was a NO_OP: T4 had already recreated the transitions).
- Recreated fittings by role (R195, T4).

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

## Morning Vista WA17 (2026-12-14 roll-in; swarm/LESSONS.md R203, R205-R207, O93, O95; retro/20261211-WA17.md)
- Copy-and-splice (R203): scout probe per connection (target pipe, port direction, margins, clearance) before the
  script; no taker = plan question. R4-T2 v17 / R4-T4 v21 were live tests of tee points.
- Broken-ref tags (R205): re-created tags are measured against the host; the old head is far away by design.
- Table/legend rows (R206): minimum row height and row index from the scout; a legend row in a schedule committed by
  an earlier task is a second task (R7-T1 -> R7-T2).
- Overlapping clouds (R207): merge in the script (delete + create, non-restorable, listed); read a rising warning
  count by description in the same task.
- Stale exports (O93): same byte size as the previous export after a change = stale; re-export to a new name.
- Prelude returns are capped (~2.3 KB): full ids and cleanup params are in the ids_file the return names (O95).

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

## Pacific Edge Reef sheets OSB (2026-12-22 roll-in; swarm/LESSONS.md R235, R236, O101-O104; retro/20261221-OSB.md)
- Three hose bibbs with the same instance Mark "HB-1" raised a duplicate-Mark dialog at commit and the call timed out at
  300 s: use Type Mark, and a failure handler on every commit (R235). The rolled-back dry run could not show it.
- Syncora (firm add-in, own MCP): syncora_status, syncora_list_excel_sheets, syncora_insert_excel (named range, "x,y"
  inches, top-left) work; syncora_list_sheets gave no reply on R25. Views are linked and reload from the live workbook;
  a range one row short drops the bottom border (R236). Old sticky placements are removed, the shared schedules stay.
- A sync can wait on "Instance of link needs Coordination Review" past 300 s and still go through: check IsModified.
