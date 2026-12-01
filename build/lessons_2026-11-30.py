"""One-off: roll in the 24-071 Parking move + parking pipe copy retros on 2026-11-30.

Sources: retro/20261130-VPK.md (P1-P11, run 20261130-VPK, 23 P- sheets R25 -> VILLAGE) and
retro/20261130-VPP.md (P1-P14, run 20261130-VPP, 757 parking pipes/fittings/fixtures + 87 tags R25 -> VILLAGE).
New LESSONS: R144-R157, O61-O64.
Targets: scripter, revit-writer and verifier briefs (gen_agents.py), revision-planner brief (gen_agents_p67.py),
snapshot-taker brief (gen_agents_upgrade.py), revit-conventions SKILL.md + scripting-lessons, MARKUP_SWARM_PROMPT
item 25, LESSONS.md.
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
insert(G, "         restores from it (a no-op cleanup fails precheck).\n", """\
       * 2026-11-30 (VPK + VPP, LESSONS R144-R157; 24-071 parking sheets + parking pipes into VILLAGE,
         scripting-lessons "Parking move VPK + pipe copy VPP"):
         Worksets (R144): a preflight fails only when another user owns the workset (Workset.Owner / GetCheckoutStatus);
         an unowned workset is writable (Revit borrows), never require IsEditable.
         Sections (R146): ViewSection.CreateSection from another document's CropBox comes out mirrored: also try the
         box rotated 180 deg about Y (BasisX/BasisZ and Min/Max X,Z negated), keep the candidate whose ViewDirection AND
         RightDirection match, then move the section's viewer element to the source origin and set CropBox; read back
         direction, origin, world box and far clip; a miss puts want/got vectors in the HAND line.
         Annotation (R147/R148/R149): a type clash is copied with the destination type (Duplicate Types auto-OK), never
         skipped; text in a 3D view is recreated with TextNote.Create (bulk copy says "view cannot be used"); LOAD copies
         every tag type the moved views' tags use (Detail Item / Area / keynote / MEP tags) before annotation.
         Rollback probes (R150): test existence (GetElement == null, counts) of ids the dry run created; a missing id
         means rolled back, the probe has its own try/catch; count with the same collector the script used.
         3D viewports with crop off (R151): align by one model point through View.GetModelToProjectionTransforms() then
         Viewport.GetProjectionToSheetTransform() (source minus target), never box centres.
         Family cleanups (R152): simulate each Delete in a rolled-back SubTransaction; any cascade beyond the listed ids,
         their own symbols and the pipe centerline categories = CLEANUP_REFUSED (placed instances die with a family).
         Kept families (R153): the renamed-duplicate guard (name + digits or '(n)') covers every new family incl. nested
         ones; the pairing key reduces BOTH documents' family names to their kept.txt stem (a template 'X1' that already
         exists in the target pairs with the source 'X'); report strict-equal and kept-stem pairs separately.
         Pipe copies (R155): one level group per call (about 250 elements), map json per group, cross-group join repair
         to earlier groups' maps, FailuresProcessing captured through Commit. Tag scopes (R149): a host's level is
         LevelId, the reference level or INSTANCE_SCHEDULE_ONLY_LEVEL_PARAM.
""")

# ============================================================ revit-writer brief (gen_agents.py)
insert(G, "  cleanup); after a tools/ change the whole queue needs fresh prechecks (exit 3): report NOT_RUN, never patch it.\n", """\
- 2026-11-30 (VPK/VPP; LESSONS R145/R154/O63): warnings are the TOTAL (get_warnings total or GetWarnings().Count) read
  in a separate call after the commit, never the length of a returned sample; if the commit return says
  failureTotal > 0, reconcile it with that total (never write post_warnings 0 over it). pre_warnings = the previous
  task's real post_warnings. Run flags (allowdev, allowgaps=<n>) come from the task brief / task.json, never from
  memory; a NO_GO line that names a flag goes back to the orchestrator. A dry-run-only task (held for Jeremy) is
  recorded as status "skipped" with reason "dry run only, held for Jeremy" and COUNTS done=0 (never "success").
""")

# ============================================================ verifier brief (gen_agents.py)
insert(G, "  passed while 16 P0 sheets printed empty schedules).\n", """\
- 2026-11-30 (VPP; LESSONS R156/R157/O62): after a model-element copy compare, per sheet view, the count of copied
  categories VISIBLE in the view (FilteredElementCollector(doc, viewId)) in source and target; a difference is an
  item for Jeremy (R25 hid pipes by per-view workset visibility that VG did not copy). A tag-twin compare checks
  LeaderEndCondition only when HasLeader is true. "No collateral" items compare with baseline counts from the
  snapshot / scout; with no baseline say "needs a baseline count", not a bare null.
""")

# ============================================================ revision-planner brief (gen_agents_p67.py)
insert("build/gen_agents_p67.py", "  settings on the exact views before a fix task (OSM-FIX-S2 blamed a missing LinkedViewId that was not missing).\n", """\
- 2026-11-30 (VPK/VPP; LESSONS O61/R153/R155/R154): gate decisions for a move or a model copy, asked once before any
  script: (1) grid labels: compare the source PDF's grid labels with the host and each link's grid names; if the
  source prints another link's grids that the target will not have, labels will differ (VPK kept the Village arch
  names); (2) routing preferences: default keep the target's (model-wide), a ROUTE task only on Jeremy's ask;
  (3) model copies: groups by level of about 250 elements, bottom up, with cross-group join repair; kept.txt final
  (template families differing only in IfcGUID/Workset/Company_ID) before the first COPY dry run; run flags
  (allowdev when the scout finds level-hosted elements, allowgaps=<n>) written into the task brief; (4) per-view
  workset visibility of the views that will show copied elements (R156).
""")

# ============================================================ snapshot-taker brief (gen_agents_upgrade.py)
insert("build/gen_agents_upgrade.py", "   - taken_at timestamp (ISO).\n", """\
   - 2026-11-30 (O62): when the orchestrator gives you baseline counts (levels, scope boxes, grids, worksets,
     families/symbols, pipe types, the run's copied categories, usually from the run's scout), copy them into
     revit.baseline_counts; if none are given and a library count script is missing, say "no baseline counts"
     in your reply so the verifier's collateral items are not left null.
""")

# ============================================================ revit-conventions SKILL.md
SK = "claude/skills/revit-conventions/SKILL.md"
insert(SK, '  right after the sheets are built, by content not counts; checklist additions in scripting-lessons "Ocean South move OSM".\n', """\
  2026-11-30 (VPK + VPP, R144-R157): unowned worksets are writable; cross-document sections need the 180-deg frame and
  a viewer move; type clashes copy with the destination type; tag types load with the views; 3D crop-off viewports
  align by GetModelToProjectionTransforms + GetProjectionToSheetTransform; family cleanups simulate deletes; kept-stem
  keys on both documents; pipe copies per level group; warnings are totals, not samples. Details and checklist
  23-30 in scripting-lessons "Parking move VPK + pipe copy VPP".
""")

# ============================================================ scripting-lessons.md
append("claude/skills/revit-conventions/references/scripting-lessons.md", """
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
""")

# ============================================================ MARKUP_SWARM_PROMPT.md item 25
insert("MARKUP_SWARM_PROMPT.md", "       resume, so change that step's prompt to force a re-run.\n", """\
25. 24-071 Parking move + parking pipe copy, runs 20261130-VPK / -VPP (2026-11-30 roll-in, LESSONS R144-R157, O61-O64):
    a. Gate (O61): ask once, before scripts: grid labels when the source prints another link's grids; routing
       preferences (default keep the target's, model-wide); copy groups by level (~250 elements); kept.txt final.
    b. Briefs carry run flags from the scout (R154: allowdev for level-hosted elements, allowgaps=<n>); give the
       snapshot-taker the scout's baseline counts (O62).
    c. Warnings you state are totals re-read after each sync (R145); a held dry-run task is not "success" (O63).
    d. Prechecks (O64): writer_guard only lets script-checker write <task>.precheck.json, so a v2 precheck overwrites
       the v1 FAIL record: copy the old file aside (<task>.precheck.v1.json) yourself before re-prechecking.
""")

# ============================================================ LESSONS.md
append("LESSONS.md", """
## 24-071 Parking move (run 20261130-VPK) and parking pipe copy (run 20261130-VPP) (2026-11-30, retro/20261130-VPK.md, retro/20261130-VPP.md)
- R144: Workset preflight fails only when another user owns the workset; an unowned workset is writable (borrowing), never require IsEditable. Extends R42. (VPK-LOAD-T1 A1)
- R145: Warnings = the total (get_warnings total / GetWarnings().Count) read after the commit in a separate call, reconciled with a commit failureTotal; never 0 over failures, never a sample length. Extends R52. (VPK-LOAD-T1 post 0 vs 15; VPP sample 15 vs 84)
- R146: Cross-document CreateSection from the source CropBox is mirrored: try the 180-deg-about-Y frame, keep the one whose ViewDirection and RightDirection match, move the viewer element to the source origin, then set CropBox; read back direction, origin, world box, far clip. (VPK-SHT-T1 P2 debug c1, VPK-FIX-T1 A)
- R147: Annotation type clashes copy with the destination type (Duplicate Types auto-OK), never skipped; detail group types 'X 2'/'X 3' go on a merge hand list. Extends R132. (VPK-SHT-T1.B P1, FIX-T1 B)
- R148: TextNotes in a 3D view cannot be copied view-to-view across documents ("view cannot be used"): recreate with TextNote.Create and compare with the source. (VPK-SHT-T1.B P2, FIX-T1 C)
- R149: LOAD copies every tag type the moved/copied views' tags use; tag scopes take the host level from LevelId, the reference level or the Schedule Level parameter. (VPK-FIX-T2 ROOF_AREA_TAG_R20; VPP-TAG 85 vs 87)
- R150: Post-rollback probes test existence (GetElement == null, counts) with the script's own collector; a missing id is rolled back; the probe has its own try/catch. Extends R77/R86. (VPK-VG-T1 A1 false ROLLBACK_FAILED; VPP LOAD fam 171 vs 176)
- R151: 3D viewports with crop off align by a model point through View.GetModelToProjectionTransforms() and Viewport.GetProjectionToSheetTransform(), never box centres. Extends R87, R82. (VPK-FIX-T3)
- R152: Family cleanups simulate each Delete in a rolled-back SubTransaction and refuse any cascade beyond the listed ids, their symbols and the pipe centerline categories (a family delete takes its placed instances). Extends R75, R101. (VPP-LOAD-T1 v1 precheck)
- R153: Kept families: template families differing only in IfcGUID/Workset/Company_ID are kept (kept.txt final before COPY); the pairing key uses the kept stem on BOTH documents; the renamed-duplicate guard covers nested families. (VPP-COPY-T1 A dry run 1, LOAD v1 precheck)
- R154: Run flags (allowdev, allowgaps=<n>) come from the scout into the task brief; a NO_GO names the flag that would allow the item. (VPP-COPY-T1 A dry run 1, 5 level-hosted fixtures)
- R155: Copy pipe networks per level group (~250 elements, bottom up) with per-group maps and cross-group join repair; one batch over ~500 needs a reason and FailuresProcessing captured through Commit. (VPP 757 in 3 groups, 0 joins lost; OSP NRRT 1487 rolled back)
- R156: View graphics include per-view workset visibility (by workset name); a model copy's verify compares visible counts per sheet view between source and target. Extends R33, R129. (VPP visual: R25 hid pipes VILLAGE showed)
- R157: Tag compares check LeaderEndCondition only when HasLeader is true. (VPP-TAG-T1 verify I5)
- O61: Gate questions for a move/copy: grid labels when the source prints other links' grids; routing preferences (default keep the target's); copy groups; kept list. Extends O58. (VPK-GRD-T1 dropped; VPP-ROUTE held)
- O62: snapshot-taker records baseline counts (levels, scope boxes, grids, worksets, families/symbols, pipe types, copied categories) given by the orchestrator from the scout; a count library script is still missing (open). (VPP snapshot)
- O63: A dry-run-only task held for Jeremy is written as status "skipped" with reason "dry run only", COUNTS done=0; write.schema has no "dry_run" status (open: add one). (VPP-ROUTE-T1)
- O64: writer_guard lets script-checker write only <task>.precheck.json, so a v2 precheck overwrote the v1 FAIL: the orchestrator copies the old file aside first; open: allow <task>.v<n>.precheck.json in writer_guard (Jeremy's call). (VPK, VPP prechecks)

## 2026-11-30 roll-in: VPK + VPP retros (24-071 parking sheets + parking pipes into PLMB-24220-VILLAGE)
- R144-R157, O61-O64 above rolled into: scripter (R144, R146-R153, R155), revit-writer (R145, R154, O63), verifier
  (R156, R157, O62), revision-planner (O61, R153-R156), snapshot-taker (O62), revit-conventions SKILL.md +
  scripting-lessons "Parking move VPK + pipe copy VPP" (checklist 23-30), MARKUP_SWARM_PROMPT 25.
- Open: library count script for baselines (O62); write.schema "dry_run" status (O63); writer_guard versioned
  precheck names (O64, Jeremy); OSP New Reef + Reef Tower copy still paused (try R153 + R155).
- Files: build/lessons_2026-11-30.py.
""")

print("changed:", sorted(set(changed)))
