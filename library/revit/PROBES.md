# Revit read-only probes (library/revit/probe-*.cs), 2026-12-11

Pre-compiled read-only C# for revit-scout, verifier and snapshot-taker. Send a probe as a codeFile instead of writing
an inline script. In December 2026, scouts sent 547 hand-written inline scripts and verifiers sent 211. The probes
below cover the query shapes those scripts repeated most (counted from the December transcripts): sheets, viewports,
tags and text, revisions and clouds, title blocks, links and visibility, pipes and connectors, schedules, and
family or type existence.

    send_code_to_revit {codeFile: "C:/Users/Jeremy/swarm/library/revit/<probe>.cs", expectMarker: "// swarm-lib <probe> v1",
                        transactionMode: "none", parameters: ["tag=<task-id> <step>", "title=<doc substring>", "<key>=<value>", ...]}

Shared conventions (same as scout-*.cs):
- Parameters are `key=value` strings: any order, case-insensitive keys. Lists of ids are comma-separated. Lists of
  names are separated by `|`, except `views=`, which uses `;`.
- `tag=` is echoed first on line 1.
- `title=` selects the open, non-link document whose Title contains the value. If that is not the active document,
  the probe reads it through Application.Documents. If no open document matches, the probe fails.
- Line 1 is `<tag> <MARKER> done=<listed> skipped=<not listed> failed=<n>`, followed by ` truncated n=<total>` when the
  list was capped. Line 2 is one JSON object with `marker`, `tag`, `doc`, the list, `total`, `truncated` and `next`.
  When `truncated` is true, call again with `offset=<next>`. `max=` sets the return budget in characters (default
  2300). `cap=` sets the maximum number of rows (default 200). `strmax=` sets where strings are cut (default 80).
- A script error returns `failed=1` and `{"marker","tag","error":"<stage>: <Type>: <message>"}`.
- Every probe passes `tools/revit_cs_check.py` and `revit_readonly_code_guard.py` (no Transaction, Save, Close or
  file calls). After an edit, rebuild and re-check, then bump `v1` in line 1, because line 1 is the expectMarker.

| Probe | Parameters | Returns |
|---|---|---|
| `probe-elements.cs` | `view=<id\|name\|sheet no.>` `cat=OST_A\|OST_B` `cls=TextNote\|Pipe` `owned=1` `type=<substr>` `params=A\|B` `ids=` | elements visible in (or owned by) a view or sheet, filtered by category, class or type name: id, category, class, "Family: Type", level, owner view, location and the requested parameters, plus per-category counts over all matches |
| `probe-viewports.cs` | `sheets=<no.,no.\|*>` `view=<id\|name>` `sched=0\|1` | viewports and schedule instances on the sheets: view id, name, type and template, scale, detail number, viewport type, box centre and outline in sheet inches, rotation |
| `probe-annotations.cs` | `view=<id\|name\|sheet no.>` (required) `kinds=text\|tag\|generic` `contains=` `hosts=<ids>` `params=A\|B` | text notes (text, type, Coord, width, leader count and ends), tags (TagText, type, head position, HasLeader, tagged host ids) and generic annotations (type, point, chosen parameters such as Note Text) owned by the view |
| `probe-templates.cs` | `views=<ids\|names ;>` `controls=1` `list=1` | per view: assigned template, scale, detail level, discipline, phase; with `controls=1`, the names of the parameters the template controls and does not control; `list=1` lists every template with its user count |
| `probe-revisions.cs` | `sheets=<no.,no.\|*>` `rev=<revision id>` `clouds=0\|1` `table=1` | per sheet: all, additional and current revision ids, cloud count and cloud-tag count; per cloud: owner view, on-sheet flag, revision id and number, bbox centre, tag ids, Comments; optionally the project revision table |
| `probe-titleblocks.cs` | `sheets=<no.,no.\|*\|prefix*>` `params=A\|B` `tbparams=A\|B` | per sheet: number, name, placeholder flag, title block ids and types, sheet parameters, title block instance or type parameters |
| `probe-pipes.cs` | `ids=` or `view=` `system=<substr>` `size=<substr>` `cats=pipe\|fitting\|accessory` `conn=1` | pipes, fittings and accessories: type, RBS size, diameter, system type and abbreviation, level, end points, slope %, open end connectors; with `conn=1`, connector diameter and connected owner ids; counts and total open ends |
| `probe-params.cs` | `ids=` (required) `filter=<substr>` `type=0\|1` `empty=1` | every instance and type parameter of the elements (name, value, storage type, shared, read-only), for finding which parameter holds a value (use scout-elements.cs when you already know the names) |
| `probe-links.cs` | `views=<ids\|names ;>` `name=<substr>` | link instances (type id, loaded, linked document title, origin, rotation, workset); per view and link: IsHidden for instance and type, RVT Links category hidden, workset visibility, LinkVisibilityType and linked view id |
| `probe-names.cs` | `cls=<DB class\|Workset>` (required) `name=<exact>` `contains=` `family=<substr>` `cat=OST_X` | elements of a class by name, with their count: families and types (with instance counts), views (type, scale, template), schedules, sheet collections, revisions (matched on Description), sheets (matched on number), worksets |
| `probe-schedule.cs` | `id=` or `name=` `section=body\|header\|all` `rows=a-b` `find=<substr>` | one schedule: category, itemized, fields (with the hidden flag), filters, sort/group, the sheets it is placed on, and the cell text of each row (cells joined with ` \| `) |

Existing probes, unchanged: `scout-doc.cs` (first call of a run), `scout-sheets-revisions.cs` (sheet list and
revisions), `scout-warnings.cs` (warning groups) and `scout-elements.cs` (named parameters, location and connectors by
id).

## export-visual-sheets.cs (writer export stage, not read-only guarded: it writes PDFs)

This script exports several sheets in one call. It runs one `Document.Export` per sheet, one after another, never in
parallel. Every protection from `export-visual-sheet.cs` is kept:
- `Combine=true`, so FileName is honoured
- one PDF per sheet, named by sheet number
- `&`, spaces and invalid file-name characters are replaced by `_`
- an exact absent-path check for every target
- document title and stable ID guard
- the request id is echoed on every line

Before anything is exported, all sheet numbers must resolve uniquely, the targets must be distinct and none of them
may exist yet. If any check fails, the whole call refuses and writes nothing.

    parameters: ["dryrun"|"run", "<request id>", "<exact doc title>", "<stable doc id>", "<absolute existing folder>",
                 "P2.01,P2.02,P3.01", "<optional suffix, e.g. _B17-visual>"]

Return:
- Line 1 is `<request id> done=<n> skipped=0 failed=<n>`.
- Then one line per sheet: `<request id> sheet=<no> bytes=<n> path=<pdf>`, or `<request id> sheet=<no> error=<msg>
  path=<pdf>`.
- A dry run returns `DRYRUN sheets=<n>` and the planned paths.

Verify each PDF with `tools/visual_crop.py --verify-sheet` as before. Use transactionMode `"none"`.

## tools/verify_probe.py (verifier: generated per task, not hand-written)

    python tools/verify_probe.py <task>.expected.json --out <dir>/<task>.verify_probe.cs [--task-id <id>] [--title <doc substring>]

The tool writes a read-only probe that re-queries every expected item it can express. For each item the probe
returns one line, `<id> PASS|FAIL|ERROR <kind> obs=<observed> exp=<expected>`, and it ends with
`SUMMARY pass= fail= error= manual= items=`. On stdout the tool prints JSON with `out`, `sha256`, `marker` (the
expectMarker), `probed`, `manual` (id and reason) and `coverage`. The verifier runs the probe once and checks only
the `manual` items, and any FAIL or ERROR, by hand. The emitted .cs passes revit_cs_check and the read-only guard
(tests: `tools/tests/test_verify_probe.py`).

Supported kinds:
- `exists`: ids present or absent
- `prop`: a parameter or property of an element id, sheet, project info or revision, compared with eq, contains,
  not_contains, starts or ends (numbers with a tolerance)
- `text`: TextNote, tag text, every schedule cell, or Note Text; supports equals, contains, absent, starts and ends.
  For a schedule, contains and absent apply to the whole schedule, not to one cell.
- `count_named`: elements of a class with an exact name
- `count_owned`: view-owned elements by category or class, with optional text and schedule filters
- `tags`: tags per host
- `location`: point within a tolerance
- `cat_hidden`: View.GetCategoryHidden
- `multi`: several `prop` checks behind one item

Scripters can make any model-state item probe-able by adding an explicit `"probe": {...}` object to the item. The
fields of each kind are listed in the tool's docstring. Without that object, the kind is inferred from
`check` and `expected_value`, deliberately conservatively.

Measured on 309 distinct Revit expected.json files (2615 items):
- 962 items (37%) are writer-return, file or dry-run evidence, which the probe never covers.
- Of the 1653 model-state items, inference alone covers 60 (3.6%).
- The remaining items are free-form relational checks: positions against other elements, "unchanged vs before",
  overlaps. These need an explicit `probe` object to be generated.
