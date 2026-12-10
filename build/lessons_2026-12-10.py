"""One-off: roll in the 24-071 VCL (Bahia/Seas cleanup) retro + O78 on 2026-12-10.

Sources: retro/20261209-VCL.md P1-P7; LESSONS O78 (bridge port 8080 outage, written 12-09).
- J10/R36 rescinded by Jeremy 12-09 ("do not make a new view, change the shared template"): rewritten everywhere.
- R158 corrected: Get/SetLinkOverrides loses the V/G Revit Links halftone + custom link annotation categories;
  copy link display with a temp template + ApplyViewTemplateParameters.
- New: R196 (scout template control), O79 (visual checks recorded by the visual-verifier), tools/bookmark_multi.py.
Idempotent: replacements skip when the old text is gone; insertions skip when their first line is present.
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


def replace(p, old, new):
    s = rd(p).replace("\r\n", "\n")
    if new in s and old not in s:
        print(f"skip {p}: already replaced {old[:50]!r}")
        return
    n = s.count(old)
    assert n == 1, f"{p}: old text found {n}x: {old[:70]!r}"
    wr(p, s.replace(old, new))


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
SK = "claude/skills/revit-conventions/SKILL.md"
SL = "claude/skills/revit-conventions/references/scripting-lessons.md"

# ============================================================ J10 / R36 rescinded: shared templates
replace(G, """\
     - Templates: never edit one shared with other buildings; copy with CreateViewTemplate() + the original's
       non-controlled list.""", """\
     - Templates (J10/R36 as changed by Jeremy 2026-12-09): edit the SHARED template (no new view, no per-building
       copy) with a preserve step: the dry run lists every view on the template and what it controls (worksets
       -1006968, VIS_GRAPHICS_RVT_LINKS, V/G categories); the write first copies the template's current values onto
       each other view (or releases the parameter with SetNonControlledTemplateParameterIds after that copy), reads
       back that no other view changed and reports how many it touched. Templates cannot be Duplicate'd: a new one is
       CreateViewTemplate() from a view using it.""")

replace(SK, """edit a view template shared with other
  buildings (make a copy); declare""", """edit a view template shared by other views
  WITHOUT a preserve step (copy its values onto the other views first, read back none changed; J10/R36 as changed
  2026-12-09: Jeremy edits the shared template, no per-building copies); declare""")

replace(SL, """  original, and re-point only the target views. Never edit a template shared with other buildings (R36).""",
        """  original, and re-point only the target views. Since 2026-12-09 (Jeremy, 24-071 VCL) a change for one building's
  views goes into the SHARED template with a preserve step (copy its values onto the other views first, read back),
  not into a per-building copy (R36/J10 as changed).""")

replace("LESSONS.md", """never edit a template shared with other buildings (Jeremy). | 24-071 DV-WS-T1; memory new-template-not-shared |""",
        """CHANGED 2026-12-09 (Jeremy, VCL): edit the SHARED template with a preserve step (copy its values onto the other views first, read back none changed), no per-building copy. | 24-071 DV-WS-T1; VCL-VG-T1 v4/v5; memory new-template-not-shared |""")
replace("LESSONS.md", """| J10 | One building's views need a template change: make a NEW template for them; never edit the shared one. | 24-071 11-05 |""",
        """| J10 | RESCINDED 2026-12-09 (Jeremy: "do not make a new view, change the shared template"): one building's views needing a template change -> change the shared template with a preserve step (R36). Was: make a NEW template. | 24-071 11-05; VCL 12-09 |""")

# revision-planner: same rule
insert("build/gen_agents_p67.py", "- Anything you classified with low confidence goes under Open questions; plan only the confident changes.\n", """\
- 2026-12-10 (24-071 VCL; LESSONS J10/R36 changed, R196): a view-graphics / link-display / workset change for some
  views of a template is planned on the SHARED template with a preserve task first (copy its values onto every
  other view on it, or release the parameter after that copy), never a per-building copy. Plan it from the scout's
  list of what each target view's template controls, before the view task (VCL found two in dry runs).
""", before=True)

# ============================================================ R158 corrected: link display copy
replace(G, """\
         rows; copy GetLinkOverrides/SetLinkOverrides and IsHidden/HideElements for every non-nested RevitLinkType AND
         every RevitLinkInstance; retarget LinkedViewId by view name in the link document. Hidden state is
         Element.IsHidden(view), not part of the overrides.""", """\
         rows. Get/SetLinkOverrides does NOT copy the V/G Revit Links halftone or the per-link annotation categories
         (corrected 12-09, VCL pilot plotted the arch black with its tags): copy link display from a reference view
         with a TEMP template (CreateViewTemplate from the reference, non-controlled = everything except
         VIS_GRAPHICS_RVT_LINKS), ApplyViewTemplateParameters on each target, THEN retarget LinkedViewId by name/level
         in the link document, delete the temp template, read back 0 left. Hidden state is Element.IsHidden(view).
         Pilot one view and compare its PLOT with the reference sheet before the batch.""")

replace(SL, """  under it. v3 copied instance rows only and the view stayed "By host view". Copy GetLinkOverrides/SetLinkOverrides
  and IsHidden/HideElements for every non-nested RevitLinkType AND RevitLinkInstance; retarget LinkedViewId by name in
  the link document; GetLinkOverrides does not carry the hidden state (R158; scripts/R25-LV-T1.v4.cs).""",
        """  under it. v3 copied instance rows only and the view stayed "By host view". CORRECTED 2026-12-09 (24-071 VCL):
  Get/SetLinkOverrides copies the rows (mode, linked view, phase) but not the V/G halftone or Jeremy's per-link
  annotation categories (pilot B-P1.03 plotted the arch black with WC-1/L-1/BT-1 tags). Copy with a temp template
  from the reference view controlling only VIS_GRAPHICS_RVT_LINKS, ApplyViewTemplateParameters on each target, then
  retarget LinkedViewId by name/level in the link document (last: the apply overwrites the whole row), delete the temp
  template; pilot one view and compare plots (VCL-VG-T2: 71 edits / 38 views). Hidden state = Element.IsHidden(view)
  (R158; scripts/R25-LV-T1.v4.cs is superseded for the halftone case).""")

replace(SK, "link display = TYPE row + instance rows; read", "link display = TYPE row + instance rows, copied via a temp\n  template + ApplyViewTemplateParameters (Get/SetLinkOverrides loses halftone, corrected 12-09); read")

replace("LESSONS.md", """  copying only instance ids misses them (v3 hid instances only, VS stayed By host view). Copy GetLinkOverrides /
  SetLinkOverrides / IsHidden / HideElements for every non-nested RevitLinkType AND every RevitLinkInstance, and retarget
  LinkedViewId by name in the link doc.""", """  copying only instance ids misses them (v3 hid instances only, VS stayed By host view). CORRECTED 2026-12-09 (VCL):
  Get/SetLinkOverrides loses the V/G halftone and per-link annotation categories; copy link display with a temp
  template (only VIS_GRAPHICS_RVT_LINKS controlled) + ApplyViewTemplateParameters, then retarget LinkedViewId by
  name/level in the link doc, delete the temp template; pilot one view and compare plots.""")

# ============================================================ R196: scout template control
insert(G, "  them (R133).\n\n{harden_scout(\"revit\")}\n", """\
- 2026-12-10 (24-071 VCL; LESSONS R196): for a view-graphics / link-display / workset task list, per target view,
  its template id and whether that template controls VIS_GRAPHICS_RVT_LINKS, the workset parameter (-1006968) and
  the V/G categories, plus every other view on each such template.
""", before=True)

# ============================================================ O78 + O79: writer, visual, MARKUP
insert(G, "  skip_drains); send exactly that vector (PSD T16 RUN-1 / T23 mode word).\n", """\
- 2026-12-10 (O78, 24-071 VCL bridge outage): Revit 2025 and 2026 add-ins both listen on port 8080. Before the first
  call after Jeremy opens/closes a Revit, check which Revit owns the port (`Get-NetTCPConnection -LocalPort 8080
  -State Listen` -> process -> window title) against the task's model. "busy" on every call = our server's own stuck
  request (Jeremy runs /mcp reconnect); a 5 s add-in timeout with Revit idle = Revit restart. Report, never loop.
  get_project_info health=true can fail "no matching request marker" on a working bridge: use the compact call.
""")

insert("build/gen_agents_upgrade.py", "   elements from those tasks are expected-new, not \"unidentified\" (T13c FAIL was another zone's pipe).\n", """\
   2026-12-10 (24-071 VCL; LESSONS O79/R158): a link-display copy is judged on the plot against the reference sheet
   (arch halftone, link annotation shown/hidden as on the reference); a combined multi-building set lists pages vs
   bookmarks (tools/bookmark_multi.py). Always write <task>.visual.json: a reading the orchestrator makes by hand does
   not close a VIS task.
""")

insert(SK, "  by spec with read-back; HAND-line follow-ups start with a find; recreated fittings verified by role.\n", """\
  2026-12-10 (VCL): shared templates are edited with a preserve step (J10/R36 changed by Jeremy); link display copies
  via temp template + ApplyViewTemplateParameters (R158 corrected); scout what each target template controls (R196);
  port 8080 is shared by Revit 2025 and 2026: check its owner after Jeremy opens a Revit (O78).
""")

insert("MARKUP_SWARM_PROMPT.md", "       reload is the writer's last RUN call (A69/A70); give acad-writer the snapshot path explicitly (O69).\n", """\
    i. Revit bridge port (O78): Revit 2025 and 2026 share port 8080; after Jeremy opens or closes a Revit, check the
       listener's window title before dispatching; all calls "busy" = ask Jeremy for /mcp reconnect; 5 s timeouts
       with Revit idle = Revit restart. (Open: 2026 add-in on 8081, Jeremy's call.)
    j. Shared templates (J10/R36 changed 12-09): edit the shared template with a preserve task first; scout what
       each target view's template controls before planning (R196). Link display copies via temp template (R158).
    k. Visual checks are the visual-verifier's <task>.visual.json, never only a STATUS line (O79); combined
       multi-building sets bookmark with tools/bookmark_multi.py <in> <out> <sheets.json> <prefix,prefix>.
""")

# ============================================================ LESSONS.md
append("LESSONS.md", """
## 24-071 Bahia/Seas view cleanup, run 20261209-VCL (retro/20261209-VCL.md)
- J10/R36 changed (Jeremy 12-09: "do not make a new view, change the shared template"): rows rewritten above.
  VCL-VG-T1 v4/v5 preserve step: 17 edits, 11 other views needed 0 changes, warnings 221 -> 221; VCL-TPL-T1 released
  Revit Links + Worksets from 'SHEET Plan Enlarged - VILLAGE' with 19 views preserved.
- R158 corrected in place (temp template + ApplyViewTemplateParameters; VCL-VG-T2 PASS, rollout 71 edits / 38 views).
- R196 A view-graphics / link-display / workset task's scout lists each target view's template and whether it
  controls VIS_GRAPHICS_RVT_LINKS, worksets (-1006968) and V/G categories, plus the other views on it; a controlled
  one is a release-with-preserve task BEFORE the view task. (T1 v2 and full dry run NO_GO on two templates)
- O79 A run with a VIS task writes <task>.visual.json from the visual-verifier (PDF page list, reference-sheet
  comparison); an orchestrator reading is logged as a hand check and does not close it. Extends O24/O27/O74. (VCL: 3
  deciding plot reviews only in STATUS)
- Tool: tools/bookmark_multi.py bookmarks a combined multi-prefix set (B-P + S-P) from title-block sheet numbers.

## 2026-12-10 roll-in: VCL retro + O78 (Jeremy: "are there more lessons learned to roll in?")
- Rolled into: scripter-revit (J10/R36 template rule, R158), revit-scout (R196), revit-writer (O78),
  revision-planner (J10/R36, R196), visual-verifier (O79, R158), revit-conventions SKILL.md Contract + summary and
  scripting-lessons (R36, R158), MARKUP_SWARM_PROMPT 26 i-k.
- Open: O78 2026 add-in on its own port 8081 (Jeremy's OK); O74/O76/O77/R194 from 12-09.
- Files: build/lessons_2026-12-10.py, tools/bookmark_multi.py.
""")

print("changed:", sorted(set(changed)))
