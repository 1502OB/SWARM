# Swarm lessons learned

The running log of lessons from swarm work. Sessions start in `~/swarm`, so this file is where they find them. (The
older memory file `~/.claude/projects/C--Users-Jeremy/memory/lessons-learned.md` is only loaded by sessions started
in the home folder; its entries are folded in below, with its old number shown as `(mem N)`.)

**How to use it**
- Orchestrator: read this before each project and before delivering anything.
- Add a lesson the day it happens: next free id in its section, date, project, one line on what to do differently,
  and the evidence file.
- `→ agent` means the lesson is built into that agent's definition. `→ prompt` means it is in a swarm prompt.
  `open` means it lives only here so far; `reference` means it is for the orchestrator's
  own scripts and is read here.
- **Agents are generated.** Change `swarm/build/gen_agents*.py` and run `python swarm/build/gen_all.py`. Never edit
  `~/.claude/agents/*.md` directly: the next regeneration silently overwrites it (this happened to the 10-21
  acad-writer save rule).
- Fold-in passes: 2026-10-20 (all agents regenerated), 2026-11-02 (this file; applied), 2026-11-03 (Bakersfield pad11); see the bottom of this file.

Sources cited below: Garden 25-088 = `garden/qaqc2/plan/NARRATIVE_LOG.md` (NL), `garden/qaqc3/`; Northgate 23-082 =
`northgate/STATUS.md`, `HANDOFF.md`, `manifests/`, `logs/`; Retreat (job 26016; "25058" in its files is the
architect's number) = `retreat/qaqc1/`; Bakersfield/Encino = `archive/bakersfield/REVISION_PLAN.md`, `REVISION_PLAN.md`, `REPORT.md`.
Since 2026-11-02 project folders use their Egnyte names (O21); the short names above still work as junctions.

---

## O. Orchestrator and session setup

| id | lesson | source | status |
|---|---|---|---|
| O1 | Set the model on every subagent (Haiku scouts, Sonnet mechanical, Opus judgment). Ask before a rule change that costs more. | mem 1 | → agents (frontmatter) |
| O2 | Give every parallel agent its own scratch folder and unique output names, and say "write only your own files". | mem 2; Garden ADDENDUM:10 | → QAQC prompt |
| O3 | Tokens go to the orchestrator and to general-purpose agents. Use defined agents with 1-2 sheets each, never screenshot yourself, and keep one project per session. | mem 5a | → prompts |
| O4 | Without per-server MCP timeouts a hung call waits 30 min. Timeouts are now set in `~/.claude.json`. | mem 5b | done |
| O5 | `swarm/manifests/project.json` is shared between sessions; another project overwrote it and project_app_guard blocked agents. Rewrite or check it at the start of every model-agent run, and write it from Python/Bash (a BOM blocks the guard). | Garden NL:166,178; mem 11a | → plan-check prompt (step 0 + before each launch) |
| O6 | The sheet-reviewer cap (2 sheets) overrides an orchestrator "3 each". Plan reviewer work in pairs. | Garden NL:180 | → QAQC prompt |
| O7 | 20 concurrent subagents max. Queue the overflow in a `QUEUE.md`. | Garden NL:179 | → QAQC prompt |
| O8 | Re-review rounds: PRIOR reviewer (Sonnet) only re-checks open items; NEW reviewer (Opus) only finds new ones and reads the prior list. Both give `revise_how`, `who`, `depends_on`. | Garden qaqc3/ROLES.md | → brief template + QAQC prompt step 2 |
| O9 | Briefs need: a "decided, don't flag" block; the issue purpose (internal / bid / plan check); exact hold/scope wording ("Level 3 on hold" made scouts skip in-scope items). | Garden ADDENDUM:7, NL:20; Retreat check P0.01-07 | → brief template |
| O10 | Before telling reviewers "text is not extractable", probe it. On Retreat it was extractable and reviewers hedged for nothing. | Retreat check P0.02-02 | → QAQC prompt step 1 + brief template |
| O11 | Checker corrections were applied by hand in `overrides.json`, and one correction was itself wrong. Review each correction before applying it, and keep the overrides file. | Retreat build/overrides.json P2.52-02 | → QAQC prompt step 5 + markup_build (overrides `_why` check) |
| O12 | The markup builder was rewritten per project (`retreat/qaqc1/build/markup.py`, `garden/qaqc3/markup3.py`). Make it a shared tool in `swarm/tools/`. | Retreat build/markup.py:1 | → `tools/markup_build.py` (matches Retreat output exactly) |
| O13 | Verify counts with a command before stating them. | mem 15 | → both prompts |
| O14 | Health-check a bridge before scheduling agents on it. The AutoCAD bridge has hung for 1800 s. | Bakersfield RP:59,161 | → prompt step 0 |
| O15 | Hold uncertain auto-classified changes for Jeremy (`HELD.md`) and apply only the confident ones. | Garden NL:92, BF/HELD.md | → revision-planner |
| O16 | Back up an existing deliverable before re-plotting or rebuilding it. Check-set plots reused the Transout file name. | Northgate STATUS:57 | → plan-check prompt + markup_build (moves old out/ aside) |
| O17 | A LISP paren check exists (`northgate/scripts/lspcheck.py`). The scripter can't run it, so the orchestrator runs it before the acad-writer. Move it to `swarm/tools/`. 22-022 (retro P19): lspcheck.py missed stray ')' that `tools/lsp_lint.py` caught - use lsp_lint (scripter, debugger, orchestrator); lspcheck is legacy. | Northgate STATUS:47; retro 20261106-1325 P19 | → `tools/lsp_lint.py` + plan-check prompt step 5 |
| O18 | After editing a guard or hook regex, retest every mode it gates. A dropped space blocked every Excel helper mode. | Northgate STATUS:51 | → plan-check prompt |
| O20 | Swarm agents read Outlook, Teams and Egnyte (2026-11-02): email-scout gets all three, doc-scout gets Egnyte, read tools only (the connector itself also holds Mail.Send and Files.ReadWrite, so only the tool lists keep agents read-only). Egnyte files are fetched into inputs/ by the orchestrator after Jeremy confirms the match. Teams search returns bot cards ("Nexus" task register): not a source. | Jeremy 2026-11-02 | → email-scout, doc-scout, plan-check prompt step 1b |
| O21 | Each project gets `swarm/<Egnyte project folder name>` (spaces removed). Find it by job number under `/Shared/Projects/<year>/`; the architect's number is not the job number (Retreat). Old short folders (garden, northgate, retreat, archive/bakersfield, archive/encino) were renamed 2026-11-02 and left as junctions so existing paths keep working. To remove a junction use `cmd /c rmdir <old name>` (no /s), never PowerShell 5.1 `Remove-Item -Recurse`, which can follow the link and delete the real files. | Jeremy 2026-11-02 | → both prompts, brief template, project.json `project_folder`/`egnyte_folder` |
| O22 | Set manifests/project.json at project start: acad-ops refused to save because it still described Northgate. Agents append to shared logs, never overwrite (a writer wiped writer_log.md). | 22-001 pc9-check | → COMMON, acad-ops, plan-check prompt |
| O19 | Subagents are blocked from live `L:` writes. The orchestrator does those itself, with Jeremy's OK. | Northgate STATUS:60 | → both prompts |
| O23 | Hung Revit/AutoCAD calls are usually a modal dialog the bridge can't see. `tools/dialog_check.ps1` (read-only: never clicks or focuses) lists each app's dialogs with title, text and buttons (WM_GETTEXT, then UI Automation for TaskDialogs/WPF), flags a disabled main window or a not-responding app, and with -CaptureDir saves a PNG of the dialog window only (never the desktop: a full screenshot showed Outlook/Teams). Exit 0 clear / 1 blocked / 2 not running. Tested on live Revit 2025 + AutoCAD 2027 (clear) and on self-test dialogs (message box, modal WinForms), in pwsh 7 and PS 5.1. Choosing a button stays Jeremy's. Revit's own 'Changes Not Synchronized with Central' reminder (a timed sync reminder) can open during a long run and block the bridge (VSV-ENL-T1 S write TIMEOUT): it is safe to Cancel (ask Jeremy), then reconcile read-only before re-running. From Bash run it as `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/dialog_check.ps1` (pwsh is blocked there). | Jeremy 2026-11-04; 24-071 VSV 2026-11-19 ENL-T1 S | → MARKUP_SWARM_PROMPT step 5 (DIALOG CHECK), run protocol 21 |
| O24 | Swarm upgrade (swarm-upgrade-handoff.md): run ids, snapshot-taker before any write (writers refuse without snapshots/<run-id>.snapshot.json), strict schemas (schemas/*.schema.json via validate.py; expected.json items are only {id, check, expected_value}; write.json is strict and details go to <task>.write.log.md), per-document index caches (current scoped workflow in MARKUP_SWARM_PROMPT.md), visual-verifier BEFORE verifier (else every task is PASS_API_ONLY), scope-guard + code-checker at the Step 4 gate and before the letter, script library (library/), retro proposals. Locks stay per app (locks/*.lock, 'released'), not ./swarm/LOCK: writers cannot delete files. New Bash profiles need HOOK_PATCH_2026-11-04.md. | Jeremy 2026-11-04 | → MARKUP_SWARM_PROMPT Run protocol, gen_agents*.py |
| O25 | Skills as contracts (AU CS2138 handout): every skill we own (revit-api, revit-conventions, acad-conventions, plumbing-code) has a Contract block (Never / Irreversible and how softened / Failure looks like / Done when), a third-person description under ~300 chars, name = folder. Scripts return done/skipped/failed counts (writers -> write.json COUNTS; verifier fails a mismatch). write.json status 'timeout' added. tools/check_task.py checks task ids against the index cache (ERROR with valid alternatives / WARN unverifiable). plumbing-code skill: 2025/2022/2019 CPC, 2019 LAPC (scanned PNG), LADBS bulletins, LA County indexed from L:\Shared\Documents\01_Codes & Standards\Codes and Standard (147 MB); rubric versioned separately; swarm/codes retired. Background jobs: worktree.bgIsolation none in swarm/.claude/settings.json (Jeremy). | Jeremy 2026-11-05 | → MARKUP Run protocol 10-12, code-checker, code-reviewer |
| O26 | Per-project manifests + ids (22-022 retro): task ids <task_prefix>-R<n>-T<m> (schema pattern; check_task.py errors on a foreign prefix; project.json task_prefix, e.g. C22); agents write to <project_folder>/manifests/ (<PROJECT> in COMMON); swarm/manifests keeps only project.json (hooks read it). In-flight runs copied on 11-06: 24-071 (123 files) and 22-022 (109), MIGRATED.md in each; originals left in swarm/manifests until Jeremy deletes them. Note: C22 is 22-022 Carmel PCH (not 24-049). The schema pattern also admits <prefix>-<WORD>-T<n> (VSV-ENL-T1, VSV-PLOT-T1): name the group, keep the prefix. The orchestrator writes task.json for EVERY task, export-only and read-only ones included (writers refuse without it; scripters cannot write task.json, writer_guard), and briefs the scripter with the final id (retro 20261119-VSV P5). | 22-022 retro; 24-071 VSV 2026-11-19 | → all agents (COMMON), planner, MARKUP 13 |
| O27 | Checks scaled to the change: light operations (text, sheet/title-block parameters) get verifier per task + ONE batch visual pass on the final plot set (<run-id>.batch.visual.json); geometry tasks keep per-task visual checks. | 22-022 retro | → verifier, visual-verifier, MARKUP 15 |
| O28 | Hooks are Claude's to edit (Jeremy 2026-11-06), tested by ~/.claude/hooks/tests/test_guards.py (49 cases) and committed via build/sync_claude.py pull. 11-06 pass: guardlib.py strips C# literals/comments and LISP comments before deny patterns (fixed false blocks: text 'CLOSE TO WALL', comments 'Audit'/'Delete', label "EXIT", vl-file-size); closed gaps: read-only acad guard now denies vla-SendCommand/PostCommand and modifying vla methods (Move/Copy/Explode/...), writer may queue only allow-listed commands, reflection (GetMethod/InvokeMember) blocked in Revit guards. | Jeremy 2026-11-06 | → hooks |
| O29 | Web intake (ACC, Procore, download links): no agent has a browser. The main session fetches with Claude in Chrome (starts Chrome if needed, new tab, only sites/links Jeremy names, Jeremy signs in, a yes per download), then tools/intake_downloads.py moves the files from Downloads into inputs/ (top level; never overwrites) and logs source/version/sha256 in inputs/SOURCES.json. Revit models on ACC are opened by Revit, never downloaded. | Jeremy 2026-11-09 | → MARKUP Step 0b, QAQC step 0 |
| O30 | One run id and one fresh snapshot per session (and after any crash/reopen); pass the run id to EVERY agent incl. script-debugger and visual-verifier. 24-071 SAN ran on 11-10 under 20261104-1905 and its 11-05 snapshot (384 warnings vs 498 live); two debug.json said run 'unknown'. | retro/20261110-p71.md | → prompt 19a, snapshot-taker, revit-writer, script-debugger |
| O31 | After a Revit crash or reopen: run a read-only reconcile scout, treat earlier digests (ownership, counts) as stale, and close any count drop before the next write (700 vs 701 fixtures was never closed). | 24-071 P71-SAN-T1.reconcile.scout.json | → prompt 19b, revit-scout |
| O32 | Project folder names with '&' (Egnyte "Blocks_6&7") break bash_allowlist_guard for every agent (validate.py refused). Run folder renamed 6and7. FIXED 2026-11-17: '&' is allowed inside a double-quoted argument (unquoted '&' stays blocked). | 23-073 run 20261109-1412 | → hooks |
| O33 | Bash/crop guards resolve HOME as C:/Users/Jeremy: give every agent C:/Users/Jeremy/... paths (junction to C:/Users/j). With C:/Users/j paths validate.py and visual_crop.py are refused (T3 verify ran twice). FIXED 2026-11-17: hooks/paths.py accepts both the home folder and its junction aliases (path_re, norm). | 23-073 run 20261109-1412 | → orchestrator prompts, hooks |
| O34 | check_task.py on a partial Revit index WARNs on nearly every MEP/annotation id (UNVERIFIABLE); the per-task scout baseline is what confirms them. Have the scout baseline every target id, or index MEP categories. WF ran against 25-076's index. Use scoped entries from the exact document and run. An invalidated or missing target requires a fresh targeted scout. | 23-073 run 20261109-1412 | → revit-scout, check_task (done 2026-11-20: per-document/run index; unconfirmed targets = NEEDS_SCOUT until confirmed_target_ids) |
| O35 | Sync after every verified batch, not at milestones: 8 verified tasks sat unsynced for ~14 h overnight (Jeremy asked twice). Orchestrator: SYNC B right after each verifier PASS batch. | 23-073 run 20261109-1412 | → orchestrator prompt |
| O36 | Orchestrator: never chain a state-changing step after a command that can fail with ';' (a failed folder rename still ran the project.json rewrite). Use && or separate calls. | 23-073 run 20261109-1412 | → orchestrator |
| O37 | Before the first Revit call, confirm the bridge is on the intended document: the first scout call returns Document.Title + Application.VersionNumber and the orchestrator compares them with project.json. Mismatch or hang: check every %APPDATA%/Autodesk/Revit/Addins/<year>/revit_mcp_plugin/mcp-port.txt against the running Revit's port and rename stale ones (readPortFromFile takes the highest year first; a stale 2026 file beat the live 2024). | 25-061 WF retro/20261116-1839.md P1 | → orchestrator, revit-scout, revit-conventions; tooling done 2026-11-25 (patched server skips a port file whose port does not answer) |
| O38 | When the permission mode changes (auto mode on/off), never resume (SendMessage) a writer launched under the old mode: spawn a fresh writer with the same task, script and run id (a resumed writer kept the old classifier behaviour). Extends A19. | 25-061 WF retro/20261116-1839.md P6 | → orchestrator |
| O39 | ONE Revit job at a time, exports included. Two visual-verifiers exporting with batch_export at once clashed (stale replies, no PDFs); batch_export then kept returning one stale reply, and while a verifier queried in parallel Revit hit a serious error and closed without saving (the 14 enlarged sheets were lost). Rules: never run an export alongside any other Revit call; visual PDFs come from a read-only Document.Export script (scripts/VSV-ENL-PDF.cs: one PDF per sheet, named by sheet number, no '&') run by a revit-writer; visual-verifiers then work from the PDFs on disk only (several in parallel is fine); the verifier runs after the export, alone. 2026-11-17 (26021 ECM): batch_export returned the PREVIOUS export path three times even with an idle bridge, and an export run while a writer was active returned a stale path. Never use the batch_export MCP for checks or sets: a Document.Export + PDFExportOptions script (scripts/ECM-D2-T1.cs), one sheet per call, Combine=true so FileName is honoured. Document.Export never overwrites. Use a fresh attempt folder and check the request marker, exact name, file size and sheet. One bridge client at a time: writer OR export OR scout; offline agents in parallel. | 24-071 VSV 2026-11-19 ENL-T1 visual/verify, STATUS 11-19; 26021 ECM 2026-11-17 visual exports (3 stale) | → orchestrator (run protocol 22), visual-verifier, verifier, revit-writer, scripter |
| O40 | Hand edits Jeremy makes in Revit after the last sync are lost if Revit later closes without saving (orchestrator's account, not in STATUS.md: he ticked 4 hand fixes 7:47-7:54 pm and a later close without saving lost them). After Jeremy reports or ticks hand fixes, remind him to Synchronize (or run a revit-ops sync with his OK) before more bridge work. | 24-071 VSV 2026-11-19 | → orchestrator (run protocol 21), run-tracker |
| O41 | Orchestrator tooling on this machine: from Bash pwsh is blocked: run tools/dialog_check.ps1 with `powershell.exe -NoProfile -ExecutionPolicy Bypass -File`; the WindowsApps `python` alias is blocked: use the full interpreter path (~/AppData/Local/Python/pythoncore-3.14-64/python.exe); run ids may be YYYYMMDD-HHMM or YYYYMMDD-<WORD> (snapshot_backup.py refused '20261119-VSV' for the backup copy; FIXED 2026-11-19, it accepts both); publish artifacts from the real swarm-data path (project folders in swarm/ are junctions; publishing through the junction fires an approval). | 24-071 VSV 2026-11-19 retro P9 | → MARKUP_SWARM_PROMPT run protocol 21, snapshot-taker, tools/snapshot_backup.py |
| O42 | The live agents/hooks/skills can lag the repo: VSV ran on ~/.claude/agents generated 11-12 (no R77 read-only dry-run rule, no script-checker), and an 11-19 `sync_claude.py pull` copied the stale 11-09 ~/.claude hooks and revit-conventions skill over the repo's 11-17 versions (backup_claude_20261119-115751). After every roll-in commit run `gen_all.py` AND `sync_claude.py install`; before any `pull` run `status` and pull only when the ~/.claude file is the one you edited. | 24-071 VSV 2026-11-19, build/backup_claude_20261119-115751 | → README, orchestrator |
| O43 | Re-scout before scripting after any pause in which Jeremy may have edited the model (overnight, a question round, his hand fixes): 26021 GCO-T1 was scripted from an earlier scout while Jeremy had already placed the GCO himself. A scout older than the last pause is stale for every element the task touches. | 26021 ECM 2026-11-17 GCO-T1 | → orchestrator (run protocol 22), scripter |
| O44 | List the target folder before creating one (a second submittal folder was created beside the existing one on Egnyte), and name files the way the City's checklist / correction list asks, over the neighbouring files' pattern. | 26021 ECM 2026-11-17 submittal folder | → orchestrator, filer |
| O45 | Calcs read pipe sizes and inputs from the LIVE model (a scout or schedule export), never from a marked-up older set: the older set no longer matched the model. | 26021 ECM 2026-11-17 gas/roof/water calcs | → orchestrator, calc-auditor, revision-planner |
| O46 | Jeremy's tracker answers sat unread until he asked. Refresh `answers` and `fixes` at decision points, on a reported change, and before final sync. Coalesce routine progress per the tracker skill. | 26021 ECM 2026-11-17 run tracker | → run-tracker skill, orchestrator |
| O47 | An instruction Jeremy gives for one project stays project-scoped: record it in that project's STATUS.md / memory note, never as a cross-project memory or LESSONS rule (26021: Jeremy hides background/TI himself). | 26021 ECM 2026-11-17 A2 | → orchestrator |
| O48 | Outlook drafts with a signature or images: never replace the body through the Graph/M365 connector (it drops the images). Edit in Outlook web through Chrome in place, then verify the saved server copy: OWA saves when you leave the compose view (Ctrl+S did not save); programmatic JS selection + typing did not register, use real double/triple-click selection. | 26021 ECM 2026-11-17 transmittal draft | → orchestrator, response-writer (drafts only) |
| O49 | Letter builder (plan-check-response-letter) on Windows: run with PYTHONUTF8=1 (else an en dash becomes mojibake); no LibreOffice here, so tune --filler by exporting through Word COM and reading the signature y. Extends W3. | 26021 ECM 2026-11-17 PC response letter | → orchestrator, response-writer |

## R. Revit bridge and API

| id | lesson | source | status |
|---|---|---|---|
| R1 | Run only ONE Revit agent at a time. Parallel scouts got crossed responses and wrong element ids. Label each check's return text. | mem 16a; Garden NL:19 | → all Revit agents (REVIT_SERIAL) |
| R2 | The generic read tools come back blank or wrong for sheet numbers, text note text, match lines and templates. Use one read-only C# dump through `send_code_to_revit` instead (1.7 s, complete). | mem 16a; Garden NL:24-26; Bakersfield RP:32 | → revit-scout, revision-planner (send_code + guard) |
| R3 | Never loop over every parameter of every element. A ~100k scan crashed Revit and lost unsynced work. | mem 16 | → REVIT_SERIAL |
| R4 | Sheet Number can read blank on the sheet while the title block instance has it. Match by the title block number, else by name. | Bakersfield RP:36 | → revit-scout |
| R5 | A long sync or write holds the bridge for about 10 min, and a Revit dialog blocks it. Replies can cross onto the next call. Don't stack calls; check state read-only. | mem 16c; Garden NL:99-100,145 | → REVIT_SERIAL, writers |
| R6 | "Code execution timed out" often still committed. Treat it as a timeout and verify before anything else. | Garden NL:153 | → writers |
| R7 | Tags with leaders take about 1 tag/s, so more than ~100 per call passes the 300 s timeout. Batch 2-3 views per call. | mem 16c; Garden NL:161 | → scripter, revision-planner |
| R8 | Dependent views keep their tags on the parent. Dedupe by distance (≤2 ft), not by rounded coordinates (that made 131 duplicates). | mem 16c; Garden NL:146-153 | → scripter, revit-scout |
| R9 | Take expected.json counts after commit, in a separate read-only call. System calcs settle after commit (3050 vs 3005). | mem 16c; Garden NL:120 | → scripter |
| R10 | A DFU/FU of 0 everywhere usually means the system type's Calculations = Performance. Test the change in a rolled-back transaction. | mem 16c; Garden NL:115 | → revision-planner |
| R11 | Stacked or odd tag labels come from the tag type's Yes/No label switches. Don't change Project Units to clean up decimals: fractional WSFU would misreport in 185 schedules. | mem; Garden NL:191,198 | → scripter |
| R12 | The API can't retarget view references or match lines, edit label formats, or set general unit accuracy other than 1E-06. These go on the manual worklist. | Garden NL:71,198 | → scripter, revision-planner |
| R13 | A user sync mid-batch can make a committed write vanish. Do a read-only CHECK after every write and before the verifier. | mem; Garden NL:203-205 | → writers (post_check) |
| R14 | Before applying a QAQC list, confirm the sheet set still matches the reviewed PDF, and mark stale items `superseded`. | mem 16b; Garden NL:34 | → revision-planner |
| R15 | Export by sheet number, not sheet name: duplicate names overwrote PDFs. | Garden NL:181 | → scripter |
| R16 | Locate edits by exact old text (rows shift), check the old value, and roll back the batch on any mismatch. | Garden NL:87,102 | → scripter |
| R17 | Batch cycle: SYNC A → one-transaction write → verifier → SYNC B → log. Jeremy authorized Claude to sync (2026-10-20). The permission classifier still blocks model-wide or shared-type writes until he OKs that batch. | Garden NL:46,63,116 | → plan-check prompt + orchestrator_guard sync template (2026-11-02) |
| R18 | Revit role split (Jeremy 2026-11-02): revit-writer = transactions + switching to an already-open model only. New revit-ops agent (sonnet) = sync, save, save-as, relinquish, close, detach, audit, open files listed in locks/revit_open_approved.txt (Jeremy approves each); no model edits. Orchestrator keeps the sync-only template for routine SYNC A/B. Sync only after verifier PASS. Read-only work on another open model needs no switch: use document.Application.Documents. | Bakersfield pad11-1102 | -> writer_guard.py (revit / revit-ops), gen_agents.py |
| R19 | Failed runs are the costliest step: every Revit script supports ["dryrun"] (read-only preflight, names resolved in THIS model, planned changes); one writer runs dryrun, checks GO conditions, then runs for real. Scripter lists "new_api" members not in a known-good script. | Bakersfield pad11-1102 T1/T8a (3 wasted round trips) | -> scripter, revit-writer |
| R20 | Revit 2024 API facts: TransformWithBoundary.GetModelToProjectionTransform() (no GetTransform); NewTransitionFitting(pipeConnector first, familyConnector); plumb branch off a sloped pipe fails NewTee/NewTakeoff angle checks, so place the tee family, BreakCurve, ConnectTo; level/type names differ between pads (resolve by elevation/name in the model); storm system types may be classed SupplyHydronic. FormattedText has no Replace(): use SetPlainText(new TextRange(start,len), text). Bridge truncates returns over ~3 KB. | Bakersfield pad11-1102 T1, T8a, T8a2 | -> scripter |
| R21 | Token use: scouts write <task>.digest.md (2 KB) beside big manifests; downstream agents read digests first. Scripter defaults to sonnet; orchestrator passes opus only for geometry-heavy scripts. A task prompt that names the expected document overrides project.json (agents kept flagging the Garden project.json). | Jeremy 2026-11-02 | -> gen_agents.py COMMON, SCOUT_RULES |
| R22 | New elements land on the ACTIVE workset: set ELEM_PARTITION_PARAM to the reference model's workset (storm = STORM) in the creating script, and have the verifier check visibility per target view (FilteredElementCollector(doc, viewId)), not just existence. Check target view ranges against new element elevations before building. | Bakersfield pad11-1102 T8a -> T9 | -> scripter, verifier (applied 2026-11-03; R20's FormattedText line too. Both were marked but missing from the generator) |
| R23 | Rotating a plan view: View.CropBox with a rotated transform does NOT rotate it (RightDirection stays +X, clouds got recreated anyway). Rotate the crop region element with RotateElement about a vertical axis through the crop centre; keep viewport centres; record cloud corners in model coords and recreate them after. Verify by RightDirection. | Bakersfield pad11 HANDOFF, T1.cs | → scripter, verifier, revit-conventions |
| R24 | In a 180-rotated view, keynote diamonds need HandOrientation -X or a "6" reads "9". Check every diamond and tag after a rotation. | pad11 HANDOFF, T9 C | → scripter, sheet-reviewer |
| R25 | Revit cloud standard: one "Revision Tag" per cloud at (right - 0.17", top + 0.08") paper, outside the cloud. Clouds and tags must not touch other clouds or cut text; merge touching clouds into one rectilinear outline cloud with one delta. Took 3 check-plot rounds (T9, T10, T10b). | pad11 HANDOFF, plots/inspect2-3 RECHECK*.md, T10.cs | → scripter, verifier, sheet-reviewer, revit-conventions |
| R26 | Connector.Owner elements go invalid after deletes (re-fetch by id). No spot-slope API; spot elevation = NewSpotElevation with ParseFromStableRepresentation(pipe.UniqueId + ":9:LINEAR"), Display Elevations = Bottom. Hide heads of sections that are on no sheet. | pad11 HANDOFF | → scripter |
| R27 | Annotation clash moves: try both axes, take the smallest clear move, cap it (6 ft) and abort the item over the cap. T10b proposed 13 ft sideways when 1.6 ft up was clear; the cap caught it. | pad11 logs/T10b.txt | → scripter |
| R28 | Failed scripts (revised 2026-11-04 by swarm-upgrade-handoff, Jeremy chose 'handoff as written'): script-debugger (sonnet, no MCP) gets at most 2 debug cycles per task (scripts/<task>.v<n>.*, <task>.debug.json); if both fail, scripter re-runs once with model override opus (fix mode), then the task is marked FAIL and the run moves on. Anything that may have landed waits for Jeremy's go. Superseded the same-day 'one opus fix then Jeremy' rule. An opus review of every script stays rejected (failures were API/bridge facts that dry run + lspcheck catch cheaply). | Jeremy 2026-11-04 | → script-debugger, scripter fix mode, MARKUP_SWARM_PROMPT step 5 + Run protocol |
| R29 | Revit API grounding (AU 2026 CS2138 'Skills That Pay the Bills', DLL2LLM): skill ~/.claude/skills/revit-api generated with Autodesk's dll2llm (C:/Users/Jeremy/tools/dll2llm, commit 099c2de) from Revit 2025 RevitAPI.dll + RevitAPIUI.dll: 2306 types, references/core.md = the ~80 types our scripts use with firm notes, scripts/revit_api_check.py (inheritance, same-name types, static [ABSTRACT CLASS] utils, typo suggestions). Scripter loads it and lists 'members:'; orchestrator runs the checker before any writer. It caught GetTransform (R20) as NOT FOUND. Regenerate after a Revit upgrade. Scripter lesson blocks moved to revit-conventions/acad-conventions references/scripting-lessons.md (single source; scripter prompt -7.9 KB). | Jeremy 2026-11-05 | → scripter, script-debugger, MARKUP Run protocol 10 |
| R30 | TextNote.Text holds \r line breaks: normalise with Regex \s+ -> ' ' before matching (R9-T1 failed on a double space). | 24-071 R9-T1.write.log.md | → scripter, revit-conventions |
| R31 | The bridge hides thrown messages ('target of an invocation'). Pre-change failures RETURN 'FAILED <task>: ...'; wrap risky calls and return ex.Message. | 24-071 R6-T1 attempt 1 | → scripter, revit-conventions |
| R32 | Pinned elements throw on Delete: unpin in the same transaction first (the F-P2.04 roof PDF raster). | 24-071 R6-own.scout.json | → scripter, revit-conventions |
| R33 | 'Not visible' = check worksets first: hidden-by-default worksets (A-OCEAN NORTH arch link, A-STORM new pipes) with views on UseGlobalSetting. SetWorksetVisibility per view or on our template. | 24-071 R29-link / R29-basis | → scripter, revit-scout, revit-conventions |
| R34 | Level.Elevation can be survey-based (Elevation Base = Survey Point): internal Z = ProjectElevation (57.66 vs 169.84). Never type elevations; check against an existing element. A scout reported risers '112 ft too high' from the wrong basis. | 24-071 R29-basis.digest.md | → scripter, revit-scout, revit-conventions |
| R35 | Work-plane-based families: NewFamilyInstance with a SketchPlane reference fails 'on face'; level.GetPlaneReference() works. | 24-071 R29-T2b | → scripter, revit-conventions |
| R36 | View templates cannot be Duplicate'd: CreateViewTemplate() from a view using it + copy the non-controlled list; CHANGED 2026-12-09 (Jeremy, VCL): edit the SHARED template with a preserve step (copy its values onto the other views first, read back none changed), no per-building copy. | 24-071 DV-WS-T1; VCL-VG-T1 v4/v5; memory new-template-not-shared | → scripter, revision-planner, revit-conventions |
| R37 | RevitLinkGraphicsSettings has no per-category control: By Linked View shows the linked view's grids. Hide linked grids with Custom + same LinkedViewId + host OST_Grids hidden. Match background views by level ProjectElevation + building prefix, not name. Resolve RevitLinkGraphicsSettings.LinkedViewId in link.GetLinkDocument(), never the host document (26021 ECM-A2-T1 v1: host document.GetElement returned null and .Name threw a bare 'target of an invocation'). | 24-071 BG-T1, GRD-T1/T2; 26021 ECM 2026-11-17 A2-T1 v1 | → scripter, revit-scout, revision-planner, revit-conventions |
| R38 | ScheduleFilter Contains only on string fields (Level = ElementId rejects it), AND only: tag Comments or filter Equal on the id. | 24-071 P009-T1 attempt 2 | → scripter, revit-conventions |
| R39 | Schedule titles with dark fill + white text print black-on-dark in grayscale: white cell, black bold text; override flags before SetCellStyle; headings = Body row 0; group header/footer off for count schedules. | 24-071 FMT-T1/T2 | → scripter, revit-conventions |
| R40 | No class declarations in send_code_to_revit (method body). IFamilyLoadOptions via a Reflection.Emit helper (scripts/TB-T1.cs pattern); writer_guard allows only typeof(IFamilyLoadOptions).GetMethod("OnFamilyFound"/"OnSharedFamilyFound") and blocks all other reflection (2026-11-10 exception). | 24-071 TB-T1, P71-TB-T2 | → scripter, revision-planner, revit-conventions |
| R41 | EditFamily / LoadFamily / Document.Export need transactionMode none; open your own Transaction in the family doc. | 24-071 TB-T1 | → scripter, revit-conventions |
| R42 | Editing an element another user has borrowed (Project Information) raises an editing-request dialog that blocks the bridge. Dryrun checks GetCheckoutStatus and returns FAILED with the owner. | 24-071 P71-PI-T1 | → scripter, revit-writer, revit-scout, prompt 18d |
| R43 | BIMxP consultant shared params: ParameterUtils.DownloadParameter threw; recreate by the arch GUID via a temp shared parameter file (restore SharedParametersFilename); delete the same-name non-shared param first. | 24-071 P71-SP-T1 | → revit-conventions, revision-planner |
| R44 | batch_export replies lag one call and have no colour/sheet-size option: verify each PDF on disk by sheet number; deliverable sets via Document.Export PDFExportOptions (GrayScale, sheet size, Combine) + tools/bookmark_set.py. | 24-071 FINAL*, GRAY | → visual-verifier, prompt 18b/18c, revit-conventions |
| R45 | Sync comment: no % (orchestrator_guard COMMENT_CHARS). | 24-071 SYNC 11-05 | → prompt 18a |
| R46 | Check a placed family's connector classification in the dryrun: the 120D combo roof drain connector is SupplyHydronic, so SD leaders could not connect (library family needs fixing). | 24-071 R29-T2b.connectors.txt | → scripter, revit-conventions; family fix open (Jeremy) |
| R47 | A Revit dry run must reach Commit: TransactionGroup { Transaction.Commit(); group.RollBack() } with an Application.FailuresProcessing lambda recording severity/text/ids (ProceedWithRollBack on errors). Write only after a dry run with commit=Committed failureTotal=0. Stage irreversible deletes (A) apart from new geometry (B), each idempotent and dry-run. | 24-071 P71-SAN-T1 v2: Commit Pending, Revit crashed | → scripter, script-debugger, revit-writer, prompt 19c, revit-conventions |
| R48 | Pipe branch recipe (extends R20, broken twice): branch to a sloped main = level stub, perpendicular tee, or tee family + BreakCurve + ConnectTo; never NewTee/NewTakeoffFitting off a sloped/vertical pipe; >= 2 ft between tees, >= 1.5 ft horizontal, >= 0.5 ft drops, no jog < 2x take-off; budget the fall first, report a leg with no fall. Proven helpers: library/revit/pipe-branch-to-main.cs. | 24-071 P71-SAN-T1 v1-v6 | → scripter, script-debugger, revit-conventions, library |
| R49 | Pre-commit self-checks roll back only on hard faults (length < 0.1 ft, flipped direction, no fall); 'preferred' lengths are info. The commit FailuresProcessing is the validator. | 24-071 P71-SAN-T1 v5 (15 soft violators, v6 committed clean) | → scripter, script-debugger |
| R50 | The dry run reports every property expected.json checks (level, workset, symbol, host, Z) and resolves every cascade-deleted id to category + type before rollback. CopyElement keeps the SOURCE level: set FAMILY_LEVEL_PARAM then restore Z. | 24-071 P71-SAN-T1 I5 FAIL (WC on PARKING B2), fixed by P71-SAN-T2 | → scripter, revit-writer, revit-conventions |
| R51 | Report created ids from the transaction (GetAddedElementIds / before-after set diff), incl. Revit-spawned elements; never identify a run's elements by 'id > N' (Jeremy edits the model concurrently). | 24-071 P71-SAN-T1.A.warnings.scout, SAN-T2 dryrun | → scripter, verifier, revit-scout |
| R52 | Warnings: never counted in-script (taken before regeneration). Writer calls get_warnings before and after in separate calls (log pre_warnings in write.log.md, post_warnings real); verifier compares with that pre-run count, not the run snapshot; expected.json names the expected new-warning families (re-route: open connectors, flow direction). Extends R9. get_warnings caps at 500 (24-071 VSV snapshot: 'first 200 of 500'): at the cap an equal before/after count proves nothing; compare warning ids/descriptions (or an uncapped count from a read-only Document.GetWarnings() script). A get_warnings result of exactly 500 is the tool's cap: count with a read-only document.GetWarnings().Count script. | 24-071 stage A in-script 476->476, real 476->505; verify I20 vs 384; 24-071 VSV 2026-11-19 snapshot, retro P7; 26021 ECM 2026-11-17 | → scripter, revit-writer, verifier, revision-planner |
| R53 | write.json is the CURRENT cumulative record: rewrite it after each stage/retry (never leave a superseded 'timeout'); per-stage detail goes in write.log.md, no <task>.A.write.json side files; result_source is required on every write.json. | 24-071 P71-SAN-T1.write.json stale 'timeout' | → revit-writer, acad-writer, verifier, schema |
| R54 | Cosmetic settings (number format, widths, styles) are non-fatal: check IsValidAccuracy / IsValidForSpec, UnitTypeId.Fixed for counts, note failures and continue. The writer never skips the dry run for schedule/view tasks, even on instruction (R19 was broken); amended by J25: renames, parameter values and grouping may skip when Jeremy says so. | 24-071 P71-SIDX-T1 run 1 rolled back on accuracy 1.0 | → scripter, revit-writer, prompt 19c, revit-conventions |
| R55 | Schedule cell text / row counts of a schedule created in the same session read blank from GetCellText: put them on the visual-verifier (sheet PDF); the verifier marks them null, not FAIL. Body rows = data + header + title as configured. | 24-071 P71-SIDX-T1 verify I6/I7 | → verifier, visual-verifier, revision-planner, revit-conventions |
| R56 | Fully qualify EVERY Autodesk.Revit.DB.Plumbing / .Mechanical / .Electrical type, incl. enums such as PipeSystemType ('inaccessible due to its protection level'); revit_api_check does not test this. | 24-071 P71-SAN-T3 v1 compile error | → scripter, script-debugger, revit-conventions |
| R57 | R28 cap (2 debug cycles) was exceeded 2.5x: a dry-run-driven design iteration counts as a cycle; at cycle 2 the orchestrator asks Jeremy or changes the approach (simpler legs, manual list). Every cycle, even a one-line compile fix, writes a debug.json with the real run id. | 24-071 P71-SAN-T1 5 cycles | → script-debugger, prompt 19d |
| R58 | script-debugger should run revit_api_check.py itself and report api_checked from its output only; a manual grep is 'not checked'. Until the Bash profile allows it, debug.json lists members_to_check and the orchestrator runs the checker before the next writer call. revit_api_check.py does not index enum members (BuiltInParameter.ELEM_PARTITION_PARAM, BuiltInCategory.OST_PipeCurves report NOT FOUND): grep the revit-api skill's references/db-b-c.md for ' NAME = ' instead; a compile PASS (revit_cs_check.py) settles it. | 24-071 5 of 6 debug cycles unchecked; 26021 ECM 2026-11-17 | → script-debugger, prompt 19d; bash_allowlist_guard allows revit_api_check.py for scripter + script-debugger (installed 2026-11-20) |
| R63 | Revit Parameter.Set(string) on a generic-annotation 'Note Text' reads back the OLD value until document.Regenerate(); compare after Regenerate, and report Set()==false separately from a read-back mismatch (CB6-R1-T3 v3 rolled back a good edit). | 23-073 CB6-R1-T3 | → scripter, revit-conventions |
| R64 | Revision tag lookup: in IMEG-based models the family is 'MEP_Tag_Revision' and 'Revision Tag' is the TYPE name; match either. Wrap long notes (TextNote width) before placement search; check the visual for pipes through text. | 23-073 CB6-R1-T3/T4 | → scripter |
| R65 | revit-mcp batch_export REPLY lags one call (returns the previous export's description) though the PDF lands on disk. Require an exact attempt-specific PDF path and match its request marker to the export. 2026-11-19: two exports at once clashed and batch_export then stuck on one stale reply before Revit crashed (O39): for visual PDFs use a read-only Document.Export script (scripts/VSV-ENL-PDF.cs pattern: PDFExportOptions per sheet, file named by sheet number) run alone. 2026-11-17: stale even on an idle bridge (O39); never use it for checks or sets. | 23-073 run 20261109-1412; 24-071 VSV 2026-11-19 ENL-T1; 26021 ECM 2026-11-17 | → visual-verifier |
| R66 | Revision.RevisionNumberingSequenceId cannot be set to InvalidElementId ('none') via the API (throws, unlabelled invocation error). Skip it; the revision keeps the default sequence (Jeremy accepted). 2026-11-17 (26021 ECM-D1-T2): a new revision on a no-delta issue showed '1' in the delta column; COPYING RevisionNumberingSequenceId from an existing row (its value was InvalidElementId) worked and blanked the number. Copy from an existing row; never construct the id. | 23-073 run 20261109-1412; 26021 ECM 2026-11-17 D1-T1/T2 | → scripter, revit-conventions |
| R67 | Annotation placement: clash-check against MEP element boxes (pipes by centre line + radius, fittings, accessories, equipment), not only text/tags; size clouds from bounding boxes measured after Regenerate; cloud the text only, never across the equipment it points to; keep the delta clear of the arcs. (T4 v3 note on a pipe stub; T3 labels 0.63 ft from the cloud.) Obstacle set (26021 ECM-KN-T1): pipe centrelines buffered by OD/2 + 1/16 in paper, fixtures and accessories (cleanouts), and ALL view annotations; the first placement overlapped pipes and cleanouts. | 23-073 run 20261109-1412; 26021 ECM 2026-11-17 KN-T1 | → scripter, visual-verifier, revit-conventions |
| R68 | Formula-driven family values (e.g. GI 'Holding Capacity') are read-only: change the driving dimension (length) instead, with Jeremy's OK. | 23-073 run 20261109-1412 | → revision-planner, scripter |
| R69 | TextNote.get_BoundingBox(view) spans its leader: for leadered notes box the text from Coord/Width/Height/alignment and test the leader as segments (T16 falsely blocked by the GI note's leader box, twice — the merge-with-bbox line undid the first fix). | 23-073 run 20261109-1412 | → scripter |
| R70 | Writers paste the whole .cs into send_code_to_revit; scripts of 800-1100 lines get refused as transcription risk (T10 NOT_RUN) and a 'v2' can be sent from memory. One long script per writer agent; the writer must re-read the file and check a version marker line. Bridge-side load-by-path would remove this. | 23-073 run 20261109-1412 | → revit-writer, tooling: done 2026-11-25 (send_code_to_revit codeFile + expectSha256/expectMarker; revit_cs_check --emit-file; guards read the file) |
| R71 | Built-in line styles are named with angle brackets ('<Thin Lines>'); LookupParameter names are case-sensitive (GI family uses LENGTH/WIDTH/HEIGHT). Take names from the scout, not assumed spelling. | 23-073 run 20261109-1412 | → scripter |
| R72 | Script size budget: writers retype the whole .cs into send_code_to_revit; ~12k tokens (~450 lines) is the practical max (T9 46k, T15 30k refused outright). Scripters must state a token estimate (chars/4) and split into staged tasks above it. Long-term fix: bridge-side load-by-path. | 23-073 run 20261109-1412 | → scripter, script-checker, tooling: done 2026-11-25 (codeFile; ~450-line cap replaced by staging + ~1500-line reason) |
| R73 | A pipe's System Type follows its PipingSystem: per-pipe Set of RBS_PIPING_SYSTEM_TYPE_PARAM returns true but reverts after Regenerate. Divide the system, check the new system holds only the intended elements, then retype the system element (ChangeTypeId). Dryruns must simulate the risky step inside a rolled-back SubTransaction (T9a v3/v4 dryruns GO, real runs failed). | 23-073 CB6-R1-T9a | → scripter, revit-conventions |
| R74 | Hosted families ignore ElementTransformUtils.MoveElement in Z: lower/raise them via the writable offset parameter (INSTANCE_FREE_HOST_OFFSET_PARAM / Elevation from Level), find the sign live, check connector z after Regenerate (T15 v5 rolled back). | 23-073 CB6-R1-T15 | → scripter |
| R59 | send_code returns are truncated by the bridge at ~3 KB (4 of 7 CFA batch-2 scripts failed precheck on it). Print `done=/skipped=/failed=` and `cleanup_params` FIRST, then a capped detail body; the whole return <= 2.3 KB on every path (GO, NO_GO, ROLLED_BACK). | 26036 CFA 2026-11-13 T6/T7a/T10b/T12 | → scripter, script-checker, revit-conventions |
| R60 | Never SetSystemType on a pipe that is connected to another system's network: it retypes the WHOLE connected network (25-076: setting the HD-1 vent stub to VENT turned the 3" main and 4" building drain into VENT, tags printed '4" V (0 FU)', fixture units 0). Disconnect first, retype only the isolated pipes, then reconnect and verify both systems' types; a verifier item must check the system type of neighbouring pipes, not only the retyped ones. | 25-076 run 20261111-0900 (T2f v5 / QAQC #2 P2.1) | → scripter, verifier, revit-conventions |
| R61 | FilledRegion.Create (masking or filled) is not allowed on a ViewSheet. Mask raster text on a sheet with an opaque-background TextNoteType or a scale-1 drafting view in a no-title viewport; first check whether the 'raster' text is live (TextNote, schedule, drafting view) and edit it in place. | 25-076 2026-11-11 sheet-text batch | → scripter, revision-planner |
| R62 | Give each long send_code script (> ~300 lines) its own revit-writer: a batched writer runs out of context sending dry run + real run and leaves the queued tasks unrun (see R70/R72). | 25-076 2026-11-11 | → orchestrator, revit-writer |
| R75 | Deleting a pipe/pipe fitting also deletes its centerline sub-element (class Element, OST_PipeCurvesCenterLine -2008045 / OST_PipeFittingCenterLine -2008072, a GetDependentElements member of the host; NOT OST_CenterLines). Cascade guards allow exactly these when they depend on a target. Deleting a FITTING cascades to its own centerline sub-element too (OST_PipeFittingCenterLine): benign (26021 ECM-GAS-T1 v5 gate rejected it). | 26036 CFA 2026-11-13 T7a (3 NO_GOs; was CFA 'R60'); 26021 ECM 2026-11-17 GAS-T1 v5 | → scripter, revit-writer |
| R76 | Viewport.GetLabelOutline can return a far-off outline (off-sheet Y) right after a view scale/crop change, even after Regenerate: sanity-check it against the viewport box, fall back to an estimate, confirm on the plotted sheet. View titles copied across documents (VSV-P1-T2, ENL-T1): after the viewport is aligned (R87), set LabelLineLength = source, copy LabelOffset, then correct it by the sheet-XY difference of the GetLabelOutline() lower-left corners (up to 3 passes; fatal > 0.05 in): a plain LabelOffset copy is wrong because it is relative to the box, whose size differs between documents. | 26036 CFA 2026-11-13 (was CFA 'R61'); 24-071 VSV 2026-11-19 P1-T2 (verify PASS) | → scripter, visual-verifier, revit-conventions |
| R77 | SAFETY: an R47 dry run (Commit inside a TransactionGroup, then RollBack) PERSISTED its changes for a script editing VIEW state (rename, crop, HideElements, viewport SetBoxCenter, detail curves; T16a v3); pipes rolled back fine. Every R47 dry run checks grp.Start()/grp.RollBack() statuses AND re-reads the model after RollBack (created ids gone, changed values back) and returns ROLLBACK_FAILED otherwise. View/sheet/annotation edits use a read-only dry run (no setters). Viewport crop/scale/SetBoxCenter can move LabelOffset: restore it. RECURRED 2026-11-19: VSV-P1-T1 attempt 3 (a view/sheet script with a commit-then-rollback dry run) left TB types, sheet names, key plans, a deleted TB and viewport centres live, though it returned 'group rolled back'; the live agents predated this rule (O42). Later ENL dry runs rolled back. Writers: right after EVERY dry run, one read-only probe of the things the task creates/changes (counts of new sheets/views/ids, one changed name/type/centre per kind) and stop with ROLLBACK_FAILED if anything stayed (R86). | 26036 CFA 2026-11-13 T16a (was CFA 'R62'); 24-071 VSV 2026-11-19 P1-T1 dryrun log | → scripter, script-checker, revit-writer, script-debugger, revit-conventions |
| R78 | Work-plane-based floor drains (FD-1) place on a ReferencePlane (doc.Create.NewReferencePlane + GetReference), not a SketchPlane reference ('Failed to create family instance on face'); level-plane placement can't be moved off the level. P-trap families placed by point lie flat: model FDs without trap families (trap by note). | 26036 CFA 2026-11-13 (was CFA 'R63') | → scripter, revit-conventions |
| R79 | Wye-only pipe type: a vertical vent off a horizontal drain needs a 45deg wye rolled up + 1/8 bend; never fall back to geometry that moves the main. | 26036 CFA 2026-11-13 (was CFA 'R64') | → scripter |
| R80 | Wye-only pipe type: no NewTeeFitting variant (vertical, 45deg rolled, reducer, tee on back) makes a vent branch off a sloped 3 in main; script the riser unconnected and leave the tie manual (a revision-planner 'manual' step). | 26036 CFA 2026-11-13 (was CFA 'R65') | → scripter, revision-planner |
| R81 | Size every leg between fittings as the routing-preference family take-offs + 0.5 ft (measure with a rolled-back probe), never a planned centre-to-centre distance. | 26036 CFA 2026-11-13 (was CFA 'R66') | → scripter, revit-conventions |
| R82 | Model/view point -> sheet: vp.GetBoxCenter() + ((pt - cropCentre) projected on view Right/Up) / view.Scale. Never Viewport.GetProjectionToSheetTransform on model coordinates (gave ~147,209 ft, twice). Assert the result is inside vp.GetBoxOutline() and the title block before creating anything; report the mapping in the dry run. Helper: library/revit/model-to-sheet.cs. This is for ABSOLUTE sheet positions (R82 holds). GetProjectionToSheetTransform expects projection-space points; on raw model points its absolute result was nonsense on WF. The DIFFERENCE of one model point mapped through two viewports whose views share the model frame (plan views, unrotated, same scale, link at identity) is valid and is the cross-document alignment method (R87). | 25-061 WF retro/20261116-1839.md P4 (WF-R1-T1 v1/v2 NO_GO, T2 draft); 24-071 VSV 2026-11-19 P1-T1/ENL-T1 | → scripter, script-checker, revit-conventions, library |
| R83 | A scout 'not found' counts only with the exact search listed (keywords, element classes, schedule sections) and whitespace/case-normalised matching per keyword; schedules: Header, Body and Footer; text: every TextNote on every sheet plus every view on the named sheets, before saying text 'lives in the DWG/PDF'. | 25-061 WF retro/20261116-1839.md P2 (WF-GEN said 0 of 4) | → revit-scout, revit-conventions |
| R84 | A cloud on a schedule row is inset by the arc sagitta so its arcs stay inside the row band (neighbouring rows' text untouched); a delta tag is tested against in-viewport text, existing tags AND the sheet/title-block border lines, not only sheet-level elements. Check the plotted crop before the first write. | 25-061 WF retro/20261116-1839.md P5 (WF-R1-T1 visual FAIL) | → scripter, visual-verifier, revit-conventions |
| R85 | expected.json counts of pre-existing elements come from the scout baseline (clouds per sheet from the sheet's own list, all revisions), and every script fallback position/value is inside the matching expected item. | 25-061 WF retro/20261116-1839.md P7 (T1 I11, T2 I3) | → scripter, revision-planner, script-checker |
| R86 | A "dryrun" that commits an inner Transaction and then calls TransactionGroup.RollBack() did NOT revert (PAD doc edited via Application.Documents while another doc was active; transactionMode none): the dry run applied ProjectInfo edits + 2 schedule deletes. Never trust a group rollback blind: check the TransactionStatus RollBack() returns and re-read the changed values after it; better, make dry runs read-only (compute the plan, no Start) or roll back the inner Transaction itself. Treat a "dry run" of an irreversible delete as the real run. Rolled in 2026-11-19 with R77 (writer post-dry-run probe). 2026-11-17 (26021): the own-Transaction pattern (transactionMode none; dry run does everything, measures, then Transaction.RollBack() with its status checked) rolled back cleanly every time and is the only real test for layout/sheet changes (R99). | 23-082 PAD PAD-R1-T2, 2026-11-16; 26021 ECM 2026-11-17 | → scripter, revit-writer, script-checker, revit-conventions |
| R87 | Placing a viewport like one in another document: the box centre is not a match (box size includes annotation crop and annotations outside the crop; S-P1.01 was 43 in off with annotation crop off). Align by a model point: P = source (arch) view crop centre (world XY); delta = srcVp.GetProjectionToSheetTransform().OfPoint(P) - tgtVp.GetProjectionToSheetTransform().OfPoint(P) in sheet XY; tgtVp.SetBoxCenter(current + delta, keep Z); read back <= 0.01 in (fatal > 0.05). Condition: both views plan views, unrotated, same scale, link transform identity (check it); see R82 for absolute positions. All cross-document point comparisons are XY only: GetBoxCenter Z differs between documents (P1-T1 attempts 1-2 rolled back on a 3D DistanceTo). Verified: 0.0005 in on 15 P1 + 14 enlarged sheets; plots matched the arch. | 24-071 VSV 2026-11-19 P1-T1, ENL-T1 verify I8; retro P2/P4 | → scripter, script-checker, verifier, revit-conventions |
| R88 | After a send_code timeout, bridge replies can lag one call: the orchestrator's sync returned the verifier's earlier callout-parent scan output. Every call carries a marker (task id + step) in its first return token; check each reply answers THAT call, and confirm state with a cheap read (Document.IsModified, an id count) rather than trusting the reply. | 24-071 VSV 2026-11-19 SYNC C | → revit-writer, verifier, revit-scout, revit-ops, orchestrator |
| R89 | Heavy model-wide scans (collect all views to find callout parents) time out and jam the send_code queue for every later call (ENL-T2 dry run and SYNC C timed out while get_project_info still answered). Verifier and scout queries are scoped to the task's element/sheet ids; a check with no cheap path is null 'not checked: heavy scan', never a model-wide collector. | 24-071 VSV 2026-11-19 ENL-T1 verify #2 | → verifier, revit-scout, scripter (expected.json) |
| R90 | When enlarged views vary scale, a copied view template must list VIEW_SCALE, VIEW_SCALE_PULLDOWN_IMPERIAL and VIEW_SCALE_PULLDOWN_METRIC as non-controlled (SetNonControlledTemplateParameterIds), and the script re-sets View.Scale AFTER assigning the template and reads it back (B-P6.21 restroom came out 1:48 instead of 1:24; dry-run readback caught it). | 24-071 VSV 2026-11-19 ENL-T1 dryrun B | → scripter, revit-writer (readback), revit-conventions |
| R91 | Viewport types (and their title family) missing in the target model: copy them from the source document with ElementTransformUtils.CopyElements in preflight, after a name pre-check (an existing name raises a duplicate-types dialog that blocks the bridge), before creating viewports; never keep a different type silently ('kept' in P1-T1). | 24-071 VSV 2026-11-19 P1-T1, ENL-T1 ('2 Module' + 'RDC View Title'); retro P8 | → scripter, revit-conventions |
| R92 | Scripts that read a source architectural model fall back to the loaded link document (RevitLinkInstance.GetLinkDocument, after checking the link transform is identity) when the detached arch document is not open. Added to VSV-ENL-T1.cs (attempt 6 ran from the link after Revit reopened without VS_detached). | 24-071 VSV 2026-11-19 ENL-T1 attempt 6 | → scripter, revit-conventions |
| R93 | Sheet text placement: anchor to a NAMED ScheduleSheetInstance / element read from a scout, never a guessed table title (26021 'FIXTURE UNIT REFERENCE' lived inside one 'Sticky-P0.5 Design Criteria' schedule). Drawing-area edges come from the exported PDF's border line (measure it), not the title-block bbox plus a guess (the B01 note crossed the thick left border). Layout checks keep >= 0.02 ft margin to every limit. A heading needs a bold 1/8 in text type: create it if absent. | 26021 ECM 2026-11-17 B01-T1/T2 | → scripter, script-checker, visual-verifier, revit-conventions |
| R94 | Element matching: cleanouts = family/type name contains 'CO' or 'CLEANOUT', case-insensitive (storm COs are 'FloorCleanout_Round1 \| TWO-WAY'). 'West/east stub' and similar positional words map by scout XY, never by network numbering (both note-12s landed east: the west stubs were nets 1/4, not 2/3). | 26021 ECM 2026-11-17 KN-T1 | → scripter, revit-scout |
| R95 | Pipe resize: an explicit element list from the scout (no connector walk through FamilyInstances: v1 escaped through gas meters/tenant boxes into other networks); read Connector.Radius only when Shape==Round && Domain==Piping; generic fittings do not follow the pipe: set their writable 'Nominal Radius' (Double, any spec); transitions are recreated; compare connector snapshots as unordered sets. 6 attempts; library candidate scripts/ECM-GAS-T1.v6.cs. | 26021 ECM 2026-11-17 GAS-T1 v1-v6 | → scripter, script-debugger, script-checker, revit-conventions |
| R96 | Sticky (text) schedules: the text lives in HEADER section cells (get_schedule_data reads the body: blank); edit with TableSectionData on SectionType.Header (SetCellText). Before splitting text across cells check which cells actually print (P000 r5c1 printed, a twin schedule's r4c1 did not). A range delete removes the whole table body (titles AND their rows); verify on the export. | 26021 ECM 2026-11-17 SCH-T0, NOTES-T2 v3, RB1-T1 | → scripter, revit-scout, verifier, revit-conventions |
| R97 | Schedule width is driven by the BODY columns: when trimming header columns, scale the body column widths to the kept header width. Revit does NOT auto-fit header row heights (a small SetRowHeight stays small and clips): compute heights from text length / column width (~10 chars/in at 3/32 in text, 0.17 in per line + 0.08 in) and only ever shrink. | 26021 ECM 2026-11-17 RB1/RB2, LAY-T1 | → scripter, visual-verifier, revit-conventions |
| R98 | Moving sheet content: a schedule goes to another sheet with ScheduleSheetInstance.Create then deleting the old instance; text notes move one at a time with ElementTransformUtils.CopyElements(view, ids, view, Transform.Identity, opts) + delete the original. Combine/renumber sheets in ONE own-Transaction script (R99) with a full dry run that rolls back. | 26021 ECM 2026-11-17 CMB-T1 (P001+P002) | → scripter, revit-conventions |
| R99 | Own-Transaction pattern (transactionMode none): the dry run performs everything, measures (positions, extents, overlaps), then Transaction.RollBack() and checks its status; the writer still probes after it (R77). It is the only real test for layout/sheet changes. script-checker / revit_cs_check L5 'dryrun-order' fires on it as a known false positive: accept it when the script owns its Transaction and rolls it back on dryrun (a commit inside a group then group.RollBack stays a blocker, R86). | 26021 ECM 2026-11-17 CMB-T1, RB1/RB2, LAY-T1 | → scripter, script-checker, revit-writer, script-debugger, tools/revit_cs_check.py |
| R100 | Failed-script order revised (Jeremy 2026-11-20, supersedes R28's order): failure 1 -> script-debugger cycle 1 (sonnet); failure 2 -> scripter opus fix mode (one attempt, no ChatGPT); failure 3 -> script-debugger cycle 2, which first asks ChatGPT once (mcp__chatgpt__chatgpt: Codex CLI on Jeremy's ChatGPT plan, read-only empty sandbox, no file access) with the pasted script, exact error, failed expected items and the cycle-1 + opus causes/fixes; failure 4 -> FAIL. ChatGPT answers are suggestions: every member it names goes through revit_cs_check / revit_api_check / acad_api_check, it may not loosen expected.json, and it never replaces precheck, dry run, verify or Jeremy's go. No names/emails/correspondence in the prompt. Unavailable (plan limit, sign-in) = log and continue. Each consult is logged in manifests/<task>.chatgpt.json; retro counts consults and adopted fixes that passed. | Jeremy 2026-11-20 | → script-debugger, scripter fix mode, retro, MARKUP_SWARM_PROMPT FAILED SCRIPT, writer_guard (chatgpt manifest kind, debugger only) |

## A. AutoCAD bridge and LISP

| id | lesson | source | status |
|---|---|---|---|
| A1 | Keep execute_lisp payloads under ~600 chars (otherwise "malformed list on input"). Put logic in the .lsp. | Northgate HANDOFF:18 | → scripter, acad-scout |
| A2 | A timeout on a trivial call means AutoCAD is blocked: stop and report, never loop. Don't loop over all open documents in one call; save one document per call. | Northgate HANDOFF:19, logs/SAVEALL-1021f | → writers |
| A3 | Never open AutoCAD through computer-use (it starts a second empty instance). The bridge's `drawing open` reports "ok: opened" but does NOT open files in AutoCAD LT or full AutoCAD 2027 (22-022, 11-06 and 11-07; 2018 Mansfield 11-09: returned "opened", doc never appeared; Invoke-Item opened it in the running instance): open each DWG with Windows `Invoke-Item` (memory acad-start-open-first-dwg), then load mcp_dispatch.lsp and run `system init` if the bridge is on ezdxf. After a crash, run `system init`. | Northgate HANDOFF:17; mem 23 | → acad-writer |
| A4 | Don't trust the active document: target the DWG by name and make it active before ActiveX work. A plot-device change on an inactive document hangs AutoCAD. | Northgate STATUS:28,58 | → scripter |
| A5 | Jeremy runs OSMODE 16383. Use entmake/ActiveX, or `_non` / OSMODE 0. Wipeouts go to the top of the draw order. | mem 22; Northgate STATUS:31,39 | → scripter |
| A6 | Plotting from LISP via -PLOT / PlotToFile / the bridge's plot_pdf fails (Northgate). UPDATE 2026-11-03 (22-001): -PUBLISH of a DSD WORKS from acad-writer: (command "_.-PUBLISH" dsd) with BACKGROUNDPLOT 0, FILEDIA 0, CMDDIA 0 (restore after), DSD PromptForDwfName=FALSE, Setup= (layout page setup), output path in [Target] DWF=. Template: 22-001 pc9-check/cad/pc9publish.lsp + PC9_replot.dsd. Refuse to overwrite an existing output. | mem 18; Northgate STATUS:59; 22-001 pc9-check | → scripter (update) |
| A7 | Annotative MLEADERs keep a position per scale. Moves and undos must fix every scale context (BATCH-2 drifted 0.35"-1.6" on the 1/4" views). | Northgate QA_1527_plans:51, STATUS:56 | → scripter, verifier |
| A8 | `VPLAYER _All` means every viewport in the DWG. Use `_Select`. Frozen lists are in viewport xdata 1003. | mem 19; Northgate STATUS:33 | → scripter |
| A9 | Title blocks aren't always at 0,0. Place relative to each layout's title block insertion point. | mem 17; Northgate STATUS:29 | → scripter |
| A10 | Revision clouds: copy an existing one, go clockwise, size from measured geometry. | Northgate HANDOFF:20, STATUS:29 | → scripter |
| A11 | Placement scripts search candidate spots and abort per item on a clash, rather than forcing an overlap. | Northgate logs/GI144 | → scripter |
| A12 | Labels with iso copies change in both places. Plan text in a 45° iso viewport plots ~30% small, so use enlarged copies on an iso-only layer. | mem 21; Northgate STATUS:38 | → scripter |
| A13 | Rerouting a branch: delete the old wye/stub at the old main. | mem 20 | → scripter |
| A14 | Long TextString replies time out; return lengths or chunks. Screenshots cost ~25k tokens, so check the plotted PDF instead. | Northgate STATUS:60; Encino RP:38 | → acad-scout |
| A15 | Read-only LISP can still raise DBMOD. Record it at the first and last call. | Encino RP:38 | → acad-scout |
| A16 | Never call the bridge while a background agent is using it. Stop the agent before reopening or activating documents. | mem 24 | → prompt (one AutoCAD agent at a time) |
| A17 | The permission classifier can deny an in-place save. Report the drawing as unsaved and hand it to Jeremy. SaveAs, close, quit, purge and QSAVE stay blocked. | Northgate STATUS:53, logs/FD3-LEG2 | → acad-writer |
| A18 | AutoCAD file-ops split (Jeremy 2026-11-03): scouts/writers/verifier can't open DWGs, so P007 stalled. New acad-ops agent (sonnet) = open DWGs listed in locks/acad_open_approved.txt (file or folder/; in LT the orchestrator opens them with Invoke-Item, see A3), switch active drawing (one vla-activate), in-place save; no edits, save-as, close, quit, purge. acad-writer reports "needs acad-ops open". Also: MTEXT has no ActiveX Explode (vla-explode fails silently) - use (command "_.EXPLODE" e) on a temp copy and entdel only live enames. | 22-001 pc9-check | -> writer_guard.py (acad-ops), gen_agents.py |
| A19 | Permissions (Jeremy 2026-11-03): in auto mode the classifier denies subagent LISP that edits a DWG on L: or publishes there ("Modify Shared Resources"), even with an auto-mode soft-allow rule; one-time approvals of an exact call don't carry over to a subagent. drawing save works with a plain allow rule for mcp__autocad-mcp__drawing. Out of auto mode, subagent calls prompt Jeremy and run when approved. If a writer is denied: report, don't retry, ask Jeremy (approve prompt, or run the loaded c:COMMAND himself). | 22-001 pc9-check writer_log | → prompt, acad-writer |
| A20 | Clouds: locate, check and size by VERTEX bbox (group 10 min/max). vla-GetBoundingBox adds ~0.03-0.04 in of arc bulge (chord 0.14, bulge 0.52) and made the P3FIX position check abort. Keep arcs clear of text: sagitta = bulge x chord / 2. | 22-001 pc9-check (P3FIX) | → scripter, verifier |
| A21 | AutoLISP is not Common Lisp: no fboundp, no identity (cost two failed runs). Use (type sym) and (lambda (x) x). | 22-001 pc9fix/p001idxcloud | → scripter |
| A22 | Drawings can carry text that does not visibly plot: P0.01 had a stale model-space sheet index printing at ~0.05 pt next to the real one (an embedded Excel table with no text layer). A text-layer comparison produced a false "index wrong" finding. Check the rendered page before reporting. | 22-001 qaqc_final | → sheet-reviewer, prompt |
| A23 | Publish to a local test folder under the run first (no shared-drive permission block, QA before L:). An open drawing with unsaved edits publishes in its in-memory state with no save prompt. Splice into a new dated set; a PDF open in Revu blocks overwriting it. | 22-001 testplot | → scripter, plan-check prompt |
| A24 | Bridge fixes (22-022 retro, 2026-11-06; autocad-mcp branch swarm-fixes): mcp_dispatch.lsp mcp-escape-string escapes newline/CR/tab (a raw newline in a result broke the JSON and looked like a timeout: two debug cycles); AUTOCAD_MCP_IPC_TIMEOUT = 120 s in ~/.claude.json (was the 10 s default: most writer calls timed out); `system status`/`health` ping the LISP side (lisp_alive, busy, ping_ms) instead of reporting file_ipc ok while the dispatcher was dead. Timeout + status take effect on the next Claude Code session; the escape after mcp_dispatch.lsp reloads. | 22-022 retro | → bridge, MARKUP Run protocol 16 |
| A25 | AutoLISP checks before load: tools/lsp_lint.py (per-form balance naming the defun, non-AutoLISP functions like fboundp, duplicate/library-clashing defuns, attach via (command), undeclared setq, 
 in results); PostToolUse hook lints every .lsp written under swarm/scripts or library and bounces errors; writer_guard refuses to load a failing script. It caught the 11-06 C22-R8-T1 extra paren (line 405) and 8 newline results. tools/lsp_dryrun.py runs the script headless in AutoCAD Core Console on a COPY of the drawing: load + -PLAN (+ -RUN) in ~3 s; no ActiveX there (vlax-get-acad-object nil, layoutlist undefined) -> 'needs_full_autocad'. Run accoreconsole from Python/PowerShell (from Git Bash it hangs); it uses the profile's SECURELOAD (Claude may not change SECURELOAD). | 22-022 retro | → scripter (Bash profile scripter), script-debugger, writer_guard |
| A26 | Shared AutoLISP library swarm/library/acad/swarm_lib.lsp (swl:, harvested from the run-proven r8: helpers, parameters instead of globals): swl:result/san (one-line results), boxes, crossing-aware swl:clash, swl:vp + ms<->ps, clockwise swl:cloudpts/entmake-cloud/cloud-check, swl:preflight (live values), swl:best-spot, swl:queue-command (XREF/PDFATTACH/IMAGE/PUBLISH/REGENALL only; writer_guard enforces the same list). test_swarm_lib.lsp: 37/37 pass headless. Writers load it before the script; scripters never redefine swl: and prefix their own helpers with the task id. | 22-022 retro | → scripter, acad-writer, acad-conventions |
| A27 | Never attach an xref through the command line (`-XREF A <path>` via swl:queue-command) when the path has spaces: every L: project path does ("2018- 930 Mansfield", "F05 - MEP"). The space ended the path, AutoCAD opened a dialog, the bridge dispatcher hung (every call timed out) until Jeremy closed it, and nothing attached. Use ActiveX: `(vla-AttachExternalReference <layout block> "<full path>" "<name>" (vlax-3d-point 0 0 0) 1. 1. 1. 0. :vlax-false)` and `(vla-Detach (vla-Item (vla-get-Blocks doc) "<xref>"))`: synchronous, no dialog, no wait for CMDACTIVE. | Mansfield M18-R3-T1, 2026-11-09 | → scripter, acad-conventions (rolled in 2026-11-20) |
| A28 | AutoLISP symbols are case-insensitive: a function `m4:vpinfo` and a global `M4:VPINFO` are ONE symbol, so `(setq M4:VPINFO ...)` deletes the function and the next call fails ("no function definition" or "syntax error"), usually only on the 2nd call (the headless dry run calls PLAN once and misses it). Hit 3 times in one run (M18-R3-T1 m18r3:mv, M18-R1-T1 c18r1:feas, M18-R4-T1 m4:vpinfo). Check: `python tools/lsp_collide.py <script> library/acad/swarm_lib.lsp` (multi-pair setq aware). Name functions with verbs, globals with nouns. | Mansfield 2026-11-09 | → lsp_lint.py (add check), scripter (rolled in 2026-11-09 Mansfield) |
| A29 | `ssget` window/crossing modes (_W/_C/_F) select only in the CURRENT space: with a layout tab active (TILEMODE 0, CVPORT 1) a model-space window returns nothing (Mansfield M18-R2-T1 "verticals=0"; M18-R5-T3 found it too). For model-space reads use `(ssget "_X" (list ... (cons 410 "Model")))` and filter coordinates in LISP. Also: MTEXT vla bounding boxes are inflated; measure notes from DXF 10/71/43 or per-line temp copies. | Mansfield 2026-11-09 | → scripter, acad-conventions (rolled in 2026-11-20) |
| A30 | Never open a DWG (Invoke-Item) while any agent is using the AutoCAD bridge: the open steals focus and the agent's next call times out (Mansfield 11-09 save of XPL_RISERS). Open files only between agent runs. AutoCAD also crashed once (APPCRASH 0xc0000374 heap) during a long read-only scan of 6 open xrefs: keep scans to one DWG per call batch, <=40 entities per execute_lisp, save each DWG as soon as its tasks pass. | Mansfield 2026-11-09 | → orchestrator, acad-scout (rolled in 2026-11-09 Mansfield) |
| A31 | AutoLISP `(or a b)` returns T, not the first non-nil value: `(setq bt (or (tblobjname ...) (tblobjname ...)))` then `(entnext bt)` fails "bad argument type: lentityp T" (Mansfield M18-R3-T9). Use `(cond (x) (y))` to pick the first non-nil. Also: Windows file-open (Invoke-Item) can spawn a NEW AutoCAD instance stuck at a "Profile MFE" dialog; check `Get-Process acad` count after each open and stop the extra instance if it holds no drawing. | Mansfield 2026-11-09 | → scripter, orchestrator (rolled in 2026-11-09 Mansfield) |
| A32 | A script's PLAN must test the same geometry as its CHECK. M18-COS-T2 PLAN tested only the cloud (+arc pad) for clashes, CHECK tested the whole note group (note + tag), so P6.08 "needed no move" in PLAN and FAILED CHECK (group box vs "SCALE: NTS"). Build one `box-of-group` function and call it from both. | Mansfield 2026-11-09 | → scripter (rolled in 2026-11-09 Mansfield) |
| A33 | Viewport containment tests need a tolerance for geometry that is not being moved: P1.01's existing table cloud sat 0.04 in outside the model viewport, so "no viewport holds both cloud boxes" aborted M18-COS-T1a. Shrink the tested box by ~0.10 in, or test only the edges being moved. | Mansfield 2026-11-09 | → scripter (rolled in 2026-11-09 Mansfield) |
| A34 | MText bottom: `insertion y - DXF 43` can be nonsense (P2.01 MText 1011 gave y 5008.9 vs real 2232.9; DXF 43 stale/negative after an earlier string edit). Use the M18-R4-T1 rule: bbox top - max(bbox height, DXF 43) (swl:vbox). Refines A29. Every measure of the same entity across tasks must use one shared helper. | Mansfield 2026-11-09 | → swarm_lib (add swl:mtext-bottom), scripter (rolled in 2026-11-09 Mansfield) |
| A35 | Sheet/table border polylines (layer FRAME, e.g. P1.03 637E5) must not count as cloud hits when a cloud edge sits on a table border (M18-R3-T11 aborted at every chord). BUT once excluded, placement of NEW text must still treat FRAME as an obstacle: the T11 added note landed straddling the table's right frame line (fixed by T11b move). Exclude FRAME only for edges placed ON a border line. | Mansfield 2026-11-09 | → scripter (rolled in 2026-11-09 Mansfield) |
| A36 | `c:` commands that only `princ` give an EMPTY execute_lisp payload; writers then infer results by re-querying (T10d, T11b, T12b). Every c:<task>-RUN/-CHECK must also return its result string as the last form (or write <task>.result.txt) so the writer can read the RUN line. | Mansfield 2026-11-09 | → scripter, acad-writer (rolled in 2026-11-09 Mansfield) |
| A37 | After a writer's publish (swarm:publish run directly) the bridge dispatcher dropped: AutoCAD up, no dialog, `system health` lisp_alive=false, `init` hung >120 s ("mcp_dispatch.lsp not loaded"). Only fix: Jeremy types `(load "C:/Users/Jeremy/autocad-mcp/lisp-code/mcp_dispatch.lsp")`. Run `system health` after every publish step; if dead, stop and ask. Also: swarm:publish refuses to overwrite an existing PDF; writers ran -PUBLISH inline (restore BACKGROUNDPLOT/FILEDIA/CMDDIA) - give each republish a new file name instead. | Mansfield 2026-11-09 | → acad-writer, orchestrator (rolled in 2026-11-09 Mansfield) |
| A38 | Title-block swaps expose hidden text problems: P3.04 title MText read "...GAS PIPING PLAN PLAN" (doubled word, invisible under TBMP's layout). A swap task's CHECK must compare the plotted title against the P1.01 sheet index wording, not just "words kept". | Mansfield M18-R3-T12, 2026-11-09 | → scripter (swap-title-block-xref library entry) (rolled in 2026-11-09 Mansfield) |
| A39 | Before changing a model-space table/note, check it is inside a layout viewport: P1.03 had two older gas tables at model x 13768 and 18800, outside viewport 61784 (x 14707-17691), so they never plot (clouds there would be pointless). Scripters should report "off-sheet" for any target outside every viewport. | Mansfield 2026-11-09 | → scripter, revision-planner (rolled in 2026-11-09 Mansfield) |
| A40 | Process gaps seen this run: (1) scripters invented task ids that fail the pattern (M18-COS1-P101) - validate task_id against `^[A-Z][A-Z0-9]{1,5}-[A-Z0-9]+-T[0-9]+[a-z0-9]*$` in validate.py, not by eye; (2) scripters/writers cannot run acad_api_check.py, lsp_collide.py or acad_dsd.py (bash guard) and have no Edit tool (one missing paren = whole-file rewrite; writers could not append to M18-SAVE.ops.json) - allow these three tools in the guard for scripter/acad-writer and give scripters Edit; (3) the writer would not run a quick fix without task.json even when told - correct, always write task.json + expected.json for every fix; (4) handle labels in write.json can be wrong (M18-R2-T1 cloud was 64C43, not 64C40): read created.txt record kinds (C copy, L cloud, T tag). | Mansfield 2026-11-09 | → validate.py, writer_guard, gen_agents (scripter tools) (rolled in 2026-11-09 Mansfield) |
| A41 | Issue sets: open sheets keep the OLD title-block xref in memory after the xref file is saved. Before publishing a set, reload the TB xref in every sheet (Block.Reload), then publish; read each page's SHEET NO. and revision row from the PDF. Convention (Delta 3 #18): issue the revised sheets only, one multi-sheet PDF + narrative PDF in F20 - Transout\External\#nn_<desc>_<MM-DD-YYYY>. | Mansfield M18-ISS-T1, 2026-11-09 | → orchestrator, acad-writer (publish-set task) (rolled in 2026-11-09 Mansfield) |
| A42 | Case collisions also happen between LOCALS in one defun: CHECK of M18-R3-T15 declared both `ne` and `nE` (one symbol), so the note-height check compared the note with itself. lsp_collide.py only checks defun-vs-setq; extend it (or lsp_lint) to flag case-duplicate names in a parameter/local list and setq targets inside one defun. | Mansfield 2026-11-09 | → lsp_collide.py / lsp_lint.py, scripter (rolled in 2026-11-09 Mansfield) |
| A43 | entget list passed where an ename is expected: M18-R3-T15 called (m15:noteh nE ...) with nE = (swl:ent h) data; vlax-ename->vla-object failed "lentityp ((-1 . <Entity...". swl:ent returns entget DATA. Naming rule: ed*/data for entget lists, e*/en* for enames; pass (cdr (assoc -1 ed)) explicitly. | Mansfield 2026-11-09 | → scripter, swarm_lib doc (rolled in 2026-11-09 Mansfield) |
| A44 | State-dependent preflights: M18-COS-T4 checked TEXT 2512 against 1673 - OFF where OFF was the PLANNED move (d in the edit state), so a fresh PLAN always aborted. Scripts with edit/done states name values by meaning (planned-move vs current-offset) and the dry run must exercise the edit state on a post-prior-task copy (a pre-task backup only reaches the first abort). | Mansfield 2026-11-09 | → scripter, lsp_dryrun (copy of live DWG) (rolled in 2026-11-09 Mansfield) |
| A45 | AutoCAD-published PDFs can carry /Rotate 270: pymupdf get_text word boxes are in UNROTATED coordinates while get_pixmap(clip=...) uses page.rect (rotated). Multiply text boxes by page.rotation_matrix before cropping (a blank crop is the symptom). | Mansfield P3.04 meters, 2026-11-09 | → tools/visual_crop.py, orchestrator (rolled in 2026-11-09 Mansfield) |
| A46 | visual-verifier cannot produce AutoCAD PDFs (bridge plot_pdf fails; its guard is read-only), so it returned "unavailable" for P6.11. AutoCAD exports go through an acad-writer publish-only task (task.json + expected.json required), then visual-verifier crops the PDF. | Mansfield M18-M2-T1, 2026-11-09 | → visual-verifier brief, orchestrator (rolled in 2026-11-09 Mansfield) |
| A47 | File renames on L: (M2): acad-ops cannot close documents; check first whether the DWG is open at all (the storm file was not; its .dwl/.dwl2 were stale from the 13:36 crash) and which folder it is in (PL - Plumbing, not W - Sanitary); Rename-Item -LiteralPath worked (Egnyte move rights OK); then open + publish to confirm the sheet number field. | Mansfield 2026-11-09 | → orchestrator, acad-ops brief (rolled in 2026-11-09 Mansfield) |
| A48 | Shared JSON logs: agents have Write but not Edit, so they cannot append to manifests/M18-SAVE.ops.json (one agent rewrote it whole). Standard: every agent writes its own <log>.attemptN.json (one-element list) and the orchestrator merges (tools/merge_ops.py). | Mansfield 2026-11-09 | → tools, acad-ops/acad-writer briefs (rolled in 2026-11-09 Mansfield) |
| A49 | When drawing geometry contradicts a note (XGAS_GF: 10 meter symbols in ONE row vs "20 GAS METERS IN 2 ROWS"), the scripter correctly stopped and reported options instead of inventing 10 more. Codify: geometry/note mismatch -> report counts + options, no script. | Mansfield M18-R3-T16, 2026-11-09 | → scripter (good behaviour) (rolled in 2026-11-09 Mansfield) |
| A50 | A layout with no floating viewport (only the paper-space pseudo viewport, DXF 69 = 1) never shows model space: P8.01's model-space duty point was a stale, unplotted duplicate. Scouts report "floating_viewports=0" and treat model-space text there as off-sheet (A39). | Mansfield M18-R6-T2, 2026-11-09 | → acad-scout, scripter (rolled in 2026-11-09 Mansfield) |
| A51 | AutoLISP symbols are case-insensitive: a local named `mAx` IS the SUBR `MAX`, and its value shadows MAX for every callee ("bad function: 1014.72"). Never name locals after SUBRs in any case (max, min, abs, list, length, last, angle, distance...), and declare every foreach variable local. lsp_collide misses case clashes with SUBRs -> add a check. | 23-082 PAD PAD-R1-T1, 2026-11-16 | → scripter, tools/lsp_collide.py (rolled in 2026-11-20) |
| A52 | Revision cloud arcs must bulge OUTWARD. With CLOCKWISE vertices (A10, swl:cloudpts) the bulge must be NEGATIVE (e.g. -0.52): a positive bulge puts each arc on the right of travel = inside, and Jeremy flagged the whole PAD set "your clouds are inverted". Scripts copied +0.52 from the first entmade cloud and every verifier passed it (they checked "bulge == 0.52", not direction). Pass -bulge to swl:entmake-cloud / swl:cloud-check for CW clouds; verifiers and visual checks must test arc direction (sagitta outside the vertex box). Fix for existing clouds: negate group 42 (scripts/PAD-R1-T1e.lsp). | 23-082 PAD, 2026-11-16 | → scripter, verifier, visual-verifier, swarm_lib (default sign) (rolled in 2026-11-20) |
| A53 | 22-022 helpers in swarm_lib (retro P11/P12/P16): swl:delete-verified (vla-Delete, count only vlax-erased-p), swl:copy-text (vla-Copy of a plotting TEXT/MTEXT, set string, move to point), swl:plot-prep / swl:plot-restore (CTAB, MSpace off + CVPORT 1, regen, output folder; restore CTAB + BACKGROUNDPLOT) around the firm plot call. All [AX]: not covered by the headless test; first live use is their test. plotfns.lsp / _plot1 is not in this checkout, so no wrapper for the call itself. | 22-022 retro 20261106-1325 | → swarm_lib, scripter (scripting-lessons 22-022) |
| A54 | PlotConfiguration.GetPaperSize returns the RAW media size and ignores PlotRotation. Never pick a rotation by looping values until w>h (v2 left rotation 0 and rolled back). Decide once: landscape title block on portrait media (DWG To PDF ARCH E1 = 30 x 42) -> PlotRotation 1; check the EFFECTIVE size (swap sides for 1/3). Keep page setup in its own -PAGE/-PAGECHECK/-PAGECLEAN commands so a plot-setting failure never rolls back sheet content. | 2026-0022 EBR EBR-SHT-T1 v2/v3, 2026-11-24 | -> scripter (rolled in 2026-11-25) |
| A55 | AO E1 title block on DWG To PDF: the standard ARCH_E1_(30.00_x_42.00_Inches) media has printable margins (plot shifted ~2 in, title-block column clipped). Use ARCH_full_bleed_E1_(30.00_x_42.00_Inches), origin 0,0, rotation 1, grayscale.ctb (memory plot-sets-grayscale). | 2026-0022 EBR test plot 1, 2026-11-24 | -> scripter, acad-writer (rolled in 2026-11-25) |
| A56 | New text made by vla-Copy of a 'plotting source' inherits the source ROTATION: EBR-TAG-T1 copied 1F1A, a vertical margin note on the AO title block, and all tags printed rotated 90 deg (API CHECK passed). Always set Rotation 0 (and direction) on the copy, prefer a horizontal source, and CHECK rotation. Also: a cond clause whose test is (and ...) with no body returns T into strcat (stringp T) - setq the value inside the test and return it (P6 again, EBR-SHT-T1 v4). | 2026-0022 EBR EBR-TAG-T1, v4 PAGEPLAN, 2026-11-24 | -> scripter, verifier (rolled in 2026-11-25) |
| A57 | 'Zone must be empty' checks must treat long axis-aligned LINEs that run past the zone (sheet division lines, e.g. AO E1 lines on '104 MED 2' at y 21.28/21.75 in the right strip, x 16.974 full height) as BOUNDARIES (clash for placement, not content). Scouts must report such division lines as zone splits; the orchestrator must read them before writing zone bounds (EBR lower band was split at x 16.974). | 2026-0022 EBR EBR-NOTE-T1, EBR-SCH-T1, 2026-11-24 | -> scripter, acad-scout, orchestrator (rolled in 2026-11-25) |
| A58 | Bridge `drawing open` still returns 'opened' without opening (A3 confirmed again in AutoCAD 2027, 11-24): orchestrator opens with Invoke-Item between agent runs, then checks one acad process. | 2026-0022 EBR, 2026-11-24 | -> acad-ops (already A3), orchestrator (MARKUP 23g, rolled in 2026-11-25) |

## X. Excel OLE calcs

| id | lesson | source | status |
|---|---|---|---|
| X1 | A new row in an embedded table takes Excel's default format. Run `xl_ole.ps1 copyfmt` from the row above. | Northgate QA_1527_schedules:18, STATUS:52 | → excel-writer |
| X2 | Workbooks can hold stale, unplotted tabs and duplicate embeds, and calc cells can be typed values. Confirm what plots before reporting a mismatch. | Northgate STATUS:32-33, LETTER_CHECK:24 | → excel-writer, response-writer |
| X3 | `close discard` does not undo embedded edits. Close Excel when done. | memory close-excel-when-done; Encino | → excel-writer (already) |
| X4 | An OLE2FRAME shows a FIXED window of the workbook: rows written past it are clipped and the frame does not grow (22-001 sheet index, +22 rows). Shrink row height/font (new `xl_ole.ps1 rowfmt`; excel_bash_guard.py must allow it - Jeremy's call, the classifier blocked Claude editing the hook) or resize, then test-plot. Jeremy re-pasted the table by hand this time. | 22-001 testplot test1/test2 | → excel-writer, scripter; excel_bash_guard allows rowfmt (installed 2026-11-20) |
| X5 | Formula edits in an embedded workbook only through `xl_ole.ps1 set` with `formula_approval.by` (Jeremy's approval for that batch) and `from_formula` matching the live formula (commit a3203ca). Pick the OLE frame whose PLOTTED content shows the target: an OLE frame shows one sheet of a multi-sheet workbook (22-022 P001: DDCE0 showed the FU calc, hidden pressure sheet took the edits; D7966 printed). Typed values in calc cells are reported, not edited. | 22-022 C22-R1-T1, retro P10/P18 | → excel-writer, revision-planner |
| X6 | xl_ole.ps1 gained `deleterow` (deletes ONE worksheet row, cells shift up, only after every `expect` cell on that row contains its text; reports deleted cells and used range) and `rowfmt` "valign" (top/center/bottom, restored on failure); excel_bash_guard allows deleterow. Use deleterow only when the manifest names the row and quotes Jeremy's request. | 25-045 S45-R1-T1 (duplicate LAV-2 row), 2026-11-24 | → excel-writer, hooks (rolled in 2026-11-25) |

## Q. QAQC review and markups

| id | lesson | source | status |
|---|---|---|---|
| Q1 | Report set-wide issues once, not per sheet. | mem 4; Garden ADDENDUM:8 | → sheet-reviewer (already) |
| Q2 | Pattern that works: one shared brief, per-agent sheet assignments, per-sheet JSON, a separate consolidate script. | mem 3 | → QAQC prompt |
| Q3 | Fixes written without opening the model are labelled "unverified against the model". | mem 5 | → QAQC prompt step 5 |
| Q4 | Revit PDFs can have a non-zero MediaBox origin, and PyMuPDF `callout=` then puts leaders off-page. Draw leaders as Line annotations. | mem 6 | → markup_build |
| Q5 | Check every annotation's /Rect, /L, /CL against the MediaBox (`chk_geom.py`), clip clouds, and render a preview with leaders. | mem 7 | → QAQC prompt step 7 |
| Q6 | Text-search anchoring placed only 70%. Locate the rest with the grid tool (markup-locator). | mem 8 | → markup-locator |
| Q7 | Bluebeam MCP needs Revu running before the session starts. | mem 9 | → plan-check prompt step 0 |
| Q8 | Project folders on L: are read-only; work on copies. | mem 10 | → agents (sheet tool) |
| Q9 | Reviewers' root causes were wrong several times ("view filter" was Detail Level Coarse, 0 DFU was a system-type setting). Reviewers give causes only as hypotheses; the planner finds the real one. | Garden NL:51-62,115,191 | → sheet-reviewer, revision-planner |
| Q10 | Fixture tags and DFU come only from enlarged sheets. Overall-plan tag overlaps don't matter. | Jeremy 2026-10-21 (memory tags-from-enlarged-sheets) | → sheet-reviewer, qaqc-checker, revision-planner |
| Q11 | Missing sheet numbers in a partial set are not errors; only dangling references are. | Retreat REVIEW_BRIEF:15 | → sheet-reviewer, qaqc-checker |
| Q12 | Standing drafting checks: overlaps, clipped text, placeholders, template leftovers (another project's logos), and title-block consistency. | Retreat P0.01-04; Bakersfield RP:19,54 | → sheet-reviewer |
| Q13 | Code tables were mis-cited by the reviewer, the checker and the brief alike. Every sizing number names its table and basis. | Retreat P2.72-02, P2.52-02 | → sheet-reviewer, qaqc-checker |
| Q14 | "Opposite convention" claims were based only on where leaderless tags sat. Don't make that claim from tag position alone. | Retreat P2.42-01 | → sheet-reviewer |
| Q15 | `rect_quality: exact` only after `check`. On Retreat 0 of 82 rects were exact, so all went to the locator. | Retreat change_list.json | → sheet-reviewer |
| Q16 | The locator gave different items identical rects, so clouds stacked. Rects must be distinct, or marked `same_as`. | Retreat locate/*.loc.json | → markup-locator |
| Q17 | Newly script-placed tags produced top QAQC findings (3 stacked labels). Reviewers check new annotation for overlap and readability. | Garden NL:182 | → sheet-reviewer |
| Q18 | qaqc-checker output folder: the agent says `reviews/`, Retreat used `checks/`. Pick one in the prompt. | Retreat | fixed: `checks/` everywhere (agent, prompt, markup_build reads both) |
| Q19 | Check plots: review clouds and deltas (touching, cutting text, delta on another cloud), blank section heads, and upside-down keynotes on every sheet. | pad11 plots/inspect2-3 | → sheet-reviewer |
| Q21 | After a hand edit, delta clouds can sit off the changed values (22-001 P0.03: clouds one row up; -13.9/79.9/36.6 unclouded). Re-check clouds against the values that actually changed (PC8 vs current). | 22-001 P0.03 r3 | → sheet-reviewer, plan-check prompt |
| Q22 | A verifier/script clash check on TEXT bboxes passed clouds whose ARCS cut the lines above and below (22-001 P0.01 notes 25/28, row pitch ~0.15 in; padding 0.03 + sagitta 0.036). set-assembler caught it on the render. Single-line clouds in dense notes need small arcs (chord ~0.07) and a render check. | 22-001 smoke set-assembler | → scripter, verifier (rolled in 2026-11-20) |
| Q23 | Render-only text blocks (image-type notes/tables) can hold wrong code editions: P0.07 TMV note 1 cited the 2025 CPC; text-layer QAQC missed it, letter-auditor and xsheet-checker found it on the render. Code-basis sweeps must include rendered review of note blocks. | 22-001 smoke letter-auditor | → sheet-reviewer, code-reviewer (rolled in 2026-11-20) |
| Q24 | Agents' one-line summaries can miscount (presubmittal said 5 pass, JSON had 6): report counts from the JSON. File names given to agents must be the true sheet id (a P0.01 page saved as P2.01-S.pdf triggered a false 'wrong page' alarm). | 22-001 smoke | → prompts |
| Q20 | The PDF text layer can miss some fonts (Pad 10 GI values printed but did not extract). Confirm "missing text" on the rendered tile. | pad11 STATUS row 20 | → sheet-reviewer |
| Q25 | Spot checks are not a set check: plot and review EVERY sheet of the issue (contact sheets) before saying done. 24-071: three Surf W/V sheets and all D-P sheets had no background, found only when Jeremy asked 'have you plotted'. | 24-071 FINAL, crops/final | → prompt 18b, visual-verifier |
| Q26 | Look at a doubtful visual finding yourself before acting: 'circles may be sprinkler heads' were floor drains. | 24-071 R7-T1.visual.json | → prompt 18f |
| Q27 | task.json names the sheet number(s) to plot (change text 'sheets: ...'); the writer exports by sheet number, and the offline visual-verifier applies Q10: tag/DFU overlaps on an overall plan are a note, not a FAIL. Give the visual-verifier exact PDF paths, page numbers and sheet numbers (O39). The Bash guard blocks '&' in unquoted file names: export folders and files are named by sheet number only. | 24-071 P71-SAN-T3.visual.json; 24-071 VSV 2026-11-19 P1-T2/P2-T1/P2-T2 visual; retro P6 | → visual-verifier, revision-planner |
| Q28 | Before filing a plot, check every plan sheet carries its system's piping (pipe-size tags / line counts per sheet vs the sheet title). 26001 r1 went to L: with the P3 water views hiding Plumbing Water; caught only by QAQC reviewers after filing. Upper W&V plans with only stack circles can be correct (vertical stacks): ask before calling them empty. | 26001 Amara 2026-11-13 | → plot step, prompt 18b |

## P. Plan check, DFU cascade, letters

| id | lesson | source | status |
|---|---|---|---|
| P1 | Trace a DFU cascade from a fresh dump taken after the edits, never an earlier cascade JSON. | Northgate STATUS:58, cascade_v2/head.md:7 | → revision-planner |
| P2 | Cascade method: OCG pipe tree, fixtures as sources, label value read at the leader tip, labels matched by location, fixture-sum vs label cross-check. One mis-summed label carries its error downstream. | Northgate cascade_v2/head.md, GW_AUDIT:55 | → revision-planner |
| P3 | Re-run the cascade on the planned post-state. It caught two errors that cancelled out in the totals. | Northgate BATCH2_PLAN:17 | → revision-planner |
| P4 | Check that every main has a total label. The GI inlet value appeared nowhere. | Northgate QA_1527_plans:21 | → revision-planner |
| P5 | Letter check: compare every cited sheet range with the sheets that exist. Back up a letter before editing it, and edit only with authorization. | Northgate LETTER_CHECK:34, STATUS:36 | → response-writer |
| P6 | Fold edits to the same note into one task so it isn't clouded twice. | Bakersfield RP:103 | → revision-planner |
| P7 | Re-check every value the letter quotes after any drawing change: Jeremy changed the RFBP loss after the letter was written and five quoted values went stale. | 22-001 letter | → response-writer, plan-check prompt |
| P8 | Sheet index check: compare the visible index row by row with the set's PDF bookmarks/layout names, with counts, using the title-block numbering format. | 22-001 qaqc_final | → sheet-reviewer |

## W. Windows environment (orchestrator's own scripts)

| id | lesson | source | status |
|---|---|---|---|
| W1 | `python -I` hides user site-packages (PyMuPDF, openpyxl). Run your own scripts without `-I`. | mem 11 | reference |
| W2 | PowerShell 5.1 `Set-Content -Encoding utf8` writes a BOM. Write JSON from Python or Bash, then `json.load` it to check. | mem 11a | reference (+ plan-check prompt for project.json) |
| W7 | PowerShell `Copy-Item "<src>" -LiteralPath <dst>` binds -LiteralPath as the SOURCE and the positional arg as -Destination: it copied the original OVER the edited copy, then the hash check (live==copy) passed. Always write `Copy-Item -LiteralPath <src> -Destination <dst>`, and verify the destination CONTENT changed (not just hashes equal). Also `Split-Path -LiteralPath` cannot be combined with -Leaf/-Parent: build lock-file paths with [IO.Path]. | 23-082 PAD P-LOSS, 2026-11-16 | reference |
| W3 | cp1252 console: set `PYTHONIOENCODING=utf-8`, or write output to a file. | mem 12 | reference |
| W4 | Don't patch code with sed regexes containing backrefs or quotes. Use Edit or a Python rewrite, and match on content, not line numbers. | mem 13 | reference |
| W5 | Run long renders and markup jobs in the background. | mem 14 | reference |
| W6 | Windows paths with backslashes break in bash heredocs and in Python re.sub replacement strings (\U, \P). Write Python to a file with the Write tool and pass replacements as a lambda. | 22-001 pc9-check | reference |

## J. Jeremy's standing preferences

| id | preference | source | status |
|---|---|---|---|
| J1 | All title block, seal and stamp work is Jeremy's. | Garden NL:59 | → revision-planner |
| J2 | Other disciplines' CAD and xrefs are reference only; plumbing is adjusted to match them. Title-block notes go in paper-space MTEXT on each layout, never in the architect's xref. | Garden NL:167; Northgate STATUS:19 | → revision-planner |
| J3 | Arch link annotations stay off on plumbing views. | Garden NL:75 | → brief template |
| J4 | Stack numbering: unique stacks get unique numbers; duplicated stacks share a number. | Garden NL:138 | → brief template |
| J5 | Items marked NEEDS JEREMY: do the prep, report, don't guess. He reverted counts that were applied pending his OK. | Northgate HANDOFF:24, STATUS:34 | → planner (open questions) |
| J6 | Reroutes and design changes: proposal, then one pilot, then his look, then batch. He may waive the proposal step for small items. | Northgate STATUS:37, CASCADE_DECISIONS:15 | → revision-planner |
| J7 | Delete a duplicate label rather than retexting it. Re-read areas he hand-edited before any batch. | Northgate CASCADE_DECISIONS:5,16 | → revision-planner |
| J8 | Close Excel windows that automation opened. | memory close-excel-when-done | → excel-writer |
| J9 | Claude syncs Revit itself around write batches (SYNC A / SYNC B), never after a FAIL. | memory revit-sync-authorized | → see R17 |
| J10 | RESCINDED 2026-12-09 (Jeremy: "do not make a new view, change the shared template"): one building's views needing a template change -> change the shared template with a preserve step (R36). Was: make a NEW template. | 24-071 11-05; VCL 12-09 | → scripter, revision-planner (R36) |
| J11 | Team/transmittal sets are grayscale, true sheet size, combined per building, bookmarked, next to the other disciplines in the Transout folder. | 24-071 11-10 | → prompt 18c |
| J12 | Civil invert lists: inverts from each building's LOWEST level, gravity line, not the pumped line; estimates are fine when not modeled; cover the whole site. | 24-071 11-10 | reference (tools/c3_poc_list_24071.py) |
| J13 | Always run independent work at the same time instead of waiting. Only the Revit bridge (one writer or read at a time) and AutoCAD IPC are serial. Everything else runs in parallel with whatever holds the bridge: scripting the downstream tasks of a chain, planning, letter drafting/auditing, code checks, email/Egnyte scouts, visual crops of finished exports. Script ahead: write every task of a dependency chain in parallel (they look things up by query), then dry-run/write them back to back. Never leave the bridge idle while an agent that doesn't need it could run. Writers can't sleep-wait on a lock (their Bash is restricted), so the orchestrator dispatches the next bridge agent when the previous one reports. | Jeremy 2026-11-11, 25-076 run 20261111-0900 ("you should always do simultaneous activities if possible instead of waiting") | → orchestrator prompt, MARKUP_SWARM_PROMPT |
| J14 | Never offer a condensate pump as an option; condensate disposal is solved by gravity (raise the receptor, lower/reroute the drain, another receptor/tie-in). | Jeremy 2026-11-11, 25-076 ("do not offer me a condensate pump again") | → orchestrator, revision-planner |
| J15 | The FINAL plan check response letter answers only the plan check comments and never says 'pending' (no PENDING markers or internal QA notes). Open and unverified items go in a separate internal claims checklist next to the letter. | Jeremy 2026-11-11, 25-076 | → response-writer (final mode), orchestrator |
| J16 | Open decisions go on the tracker as questions, even overnight; unfixable items in its manual list. After "stop asking": decide from his past answers and log every assumption with its undo. | Jeremy 2026-12-16, 24-071 PKP | → orchestrator prompt |
| J17 | Place, then adjust: placement scripts write first and report fit/overlap; fix it in small follow-up edits. Never a NO_GO for fit. Replaces R191. | Jeremy 2026-12-16, PKP-EJ-T1 | → scripter-revit, script-checker, revision-planner, revit-conventions |
| J18 | No empty syncs: sync only when a write of ours is unsynced; never right after a reopen; a sync asked for before a restart is void. | Jeremy 2026-12-16, PKP | → orchestrator prompt |
| J19 | Visual checks use screenshots of the changed views/sheets, not PDF plots; no check-plot sets. | Jeremy 2026-12-16, PKP | → orchestrator prompt, visual-verifier, revit-writer (library/revit/export-view-images.cs) |
| J20 | Response text in shared documents is clean: no PENDING/ASSUMED tags or highlights; open statements go in a separate review list. | Jeremy 2026-12-16, PKP | → response-writer |
| J21 | No plotting or re-filing until Jeremy says so, and not while hand items are open. | Jeremy 2026-12-12, WA17 | → orchestrator prompt |
| J22 | Plumbing response letters ("the narrative") skip mechanical energy / energy report comments and keep responses short. | Jeremy 2026-12-21, 24-071 OSB | → response-writer, letter-auditor |
| J23 | Excel general sheets feed Revit through Syncora, not Ideate Sticky. Approved for the Pacific Edge Reef workbooks; ask for other jobs. | Jeremy 2026-12-21, 24-071 OSB | → orchestrator prompt |
| J24 | Models: sonnet agents run Sonnet 5.6 at extra high effort, opus agents Opus 5.6 at medium, the orchestrator Opus 5.6 at extra high. Replaces the low/medium efforts of the 12-11 speed pass (O90) for those agents. | Jeremy 2026-12-22 | → build/gen_agents.py, .claude/settings.json, run_queue ladder, orchestrator prompt |
| J25 | "Skip dry runs" covers only renames, parameter changes and grouping. Deletes, new elements and geometry always get a dry run. Amends R54. | Jeremy 2026-12-22 | → revit-writer, orchestrator prompt, revit-conventions |


## 2026-11-02 fold-in pass

- Staged generator edits: `build/staged/gen_agents*.py`. Full diff of the generated agents:
  `build/staged/AGENTS_DIFF_2026-11-02.diff` (15 agents, +155 lines).
- It also restores the 10-21 acad-writer in-place-save rule in the generator (it was only in the `.md`).
- Tool changes: revit-scout and revision-planner gain `send_code_to_revit`, gated by the same
  `revit_readonly_code_guard.py` the verifier uses (transactionMode "none", no transactions/saves/file access).
- APPLIED 2026-11-02 with Jeremy's OK: staged generators copied into `build/`, `gen_all.py` run, all 15 agents match the
  tested output. Pre-change generators and agent files are backed up in `build/backup_2026-11-02/`.
- Second pass, same day: orchestrator items. New `tools/markup_build.py` (shared markup + change list builder),
  `tools/lspcheck.py`, `templates/REVIEW_BRIEF_TEMPLATE.md`; `QAQC_SWARM_PROMPT.md` rewritten,
  `MARKUP_SWARM_PROMPT.md` extended; qaqc-checker writes to `checks/`.
- R17/J9 sync path (Jeremy chose it 2026-11-02): orchestrator_guard.py now lets the main session run ONE exact
  sync template (relinquish all, comment only varies). Tested: 16 guard cases pass; subagents still cannot sync.
  Backup of the old guard: `~/.claude/hooks/orchestrator_guard.py.bak-2026-11-02`.

## 2026-11-03 fold-in pass

- Source: Bakersfield 26032 pad11-1102 (HANDOFF, STATUS, logs T8b-T21, plots/inspect*). Added R23-R27, Q19-Q20;
  applied R20 (FormattedText) and R22 (workset/visibility), which were marked "-> agent" but were missing from the generator.
- Edited `build/gen_agents.py` (scripter, verifier), `build/gen_agents_qaqc.py` (sheet-reviewer) and
  `~/.claude/skills/revit-conventions/SKILL.md` (not generated); ran `gen_all.py`. Changed agents: scripter (+30 lines),
  verifier (+6), sheet-reviewer (+6), revision-planner (+5/-2: R21 COMMON text, which the 11-02 17:21 run had not regenerated).
- Backup of generators, agents, skill and this file: `build/backup_2026-11-03/`.

## 2026-11-03 fold-in pass (b) — 22-001 Olympic PC9

- Source: 22-001 pc9-check (writer_log, P3FIX/P1IDXCLOUD runs, testplots, qaqc_final). Added A20-A23, X4, Q21, P7, P8,
  O22, W6; updated A6 (-PUBLISH works). Earlier the same day: A18 (acad-ops), A19 (permissions).
- Generators: `build/gen_agents.py` (COMMON append-only logs; scripter publish/AutoLISP/vertex-bbox/OLE window;
  acad-writer permission refusals; acad-ops project.json + Revu locks; verifier vertex bbox), `gen_agents_p67.py`
  (response-writer re-check values; excel-writer OLE fixed window + rowfmt), `gen_agents_qaqc.py` (sheet-reviewer
  invisible text, sheet index check, clouds after hand edits). `MARKUP_SWARM_PROMPT.md`: acad-ops in the agent list,
  replot/splice procedure, permissions, re-check after any drawing change. Ran `gen_all.py`: 12 agents changed.
- OPEN (Jeremy): add `rowfmt` to the mode list in ~/.claude/hooks/excel_bash_guard.py (line 12) so excel-writer can
  use the new xl_ole.ps1 mode; the classifier blocks Claude from editing hooks.
- Backup of generators, prompts, this file and all agents before the pass: `build/backup_2026-11-03c/`.
- New agent (Jeremy 2026-11-03): code-reviewer (opus) in `build/gen_agents_qaqc.py` - plumbing code compliance per
  the brief's code basis; writes code_reviews/<SHEET>.json (ids <SHEET>-C01..) with section, requirement, observed
  arithmetic and citation_basis reference|brief|recalled (recalled never "high"). Reuses the sheet-reviewer bash
  profile (no hook edit). qaqc-checker reads code_reviews/; `tools/markup_build.py` merges code_reviews into each
  sheet's items (tested). QAQC_SWARM_PROMPT steps 3/5 and REVIEW_BRIEF_TEMPLATE "Code basis" updated; verified
  excerpts go in `swarm/codes/<edition>/` (README there).
- New agents (Jeremy 2026-11-03, "build 1, 3 and then all"): `build/gen_agents_review.py` (imported by gen_all.py):
  calc-auditor (opus), set-assembler (sonnet), xsheet-checker (opus), letter-auditor (opus), comment-tracker
  (sonnet, no Bash), spec-checker (sonnet), presubmittal-checker (sonnet, doc-scout profile = ls). All reuse existing
  bash_allowlist_guard profiles (no hook edits). New orchestrator tools (tested on 22-001 files): `tools/calc_check.py`
  (safe-eval arithmetic; caught a planted error, passed the real P0.03 chain), `tools/set_assemble.py`
  map|diff|index|splice (diff found exactly the 2 cloud changes P0.03 r3->r4; splice refuses overwrite),
  `tools/docx_text.py`. markup_build merges code_/calc_/xsheet_/spec_reviews (tested, 5 items/2 sheets).
  `swarm/checklists/LADBS.md` (18 items from the 22-001 PC9 run). Both prompts updated. Smoke test of the agents
  themselves still to do (they load on the next turn).
- Smoke test 2026-11-03 (22-001 P0.03, calc-auditor + calc_check.py): agent transcribed 69 checks from the rendered
  embedded calc (FU table + pressure chains); calc_check 69/69 match; every letter/schedule/riser value traced and
  matched (BP-1 400 gpm/69.3 ft, 79.9/45.1/4.7, 36.6/3.9, 2,648.5 WSFU, P-5.00 6" CW). 5 findings (1 should-fix:
  HW chain 75 ft loss + 15 ft gain - correct only if 75 ft is the heater elevation; open question for Jeremy). Took
  ~3.4 min, ~65k tokens. Gap: it was not given the P0.10 cut sheet PDF, so meter/backflow losses were not checked -
  give calc-auditor the cut-sheet sheets (or pair it with spec-checker).
- Smoke tests 2026-11-03 (22-001): all 8 new agents ran on the real PC9 set and produced valid, useful output (summary: 22-001.../pc9-check/smoke/SMOKE_RESULTS.md). ~0.7M tokens total. Found 2 real must-fixes the earlier manual QAQC missed (P0.07 2025 CPC render-only note; P0.01 clouds cutting text). Lessons Q22-Q24 added (generator updates for Q22/Q23 still open).
- 2026-11-03 (22-001, after smoke tests): fixed P0.07 TMV note 1 (2025 CPC -> 2019 CALIFORNIA PLUMBING CODE (2020
  LAPC); cell A8 of OLE 1026936 via xl_ole set) + delta-9 cloud/tag; redrew P0.01 note 25/28 clouds with small arcs
  (chord 0.07, |bulge| 0.40) and moved their tags into the gutter (Jeremy's choice) - render-checked before verify.
  Q22 confirmed in practice: always test-plot and look before verifying clouds. A Bluebeam re-save of the set broke a
  bookmark (P4.11-S -> page 1); set_assemble.py now maps first-bookmark-wins and `splice --repair-toc` fixes a single
  duplicate/missing pair. manifests/project.json was shared with a concurrent 24-024 Revit session: added "autocad"
  additively instead of overwriting (O22 follow-up: per-session project files would avoid this).


## 2026-11-04 scripter escalation (Jeremy)
- Added R28. `build/gen_agents.py` scripter: new "Fixing a failed script" section. `MARKUP_SWARM_PROMPT.md`: step 6 model
  corrected to sonnet (was stale "opus"; R21), step 5 escalation rule. Backup before the edit: `build/backup_2026-11-04/`.
- Added O23 + `tools/dialog_check.ps1`; MARKUP_SWARM_PROMPT step 5 DIALOG CHECK (hang, sync over 2 min, TIMEOUT).
- Swarm upgrade (swarm-upgrade-handoff.md): O24, R28 revised; schemas/, validate.py, tools.json, tools/snapshot_backup.py, visual_crop.py, file_deliverable.py; build/gen_agents_upgrade.py (7 new agents); hardening in gen_agents.py, gen_agents_p67.py (planner task schema, response-writer), gen_agents_review.py (comment-tracker ledger); skills revit-conventions (+3 rules) and acad-conventions (new). Hook profiles staged: HOOK_PATCH_2026-11-04.md. Backup: build/backup_2026-11-04b/.
- Phase 6 live test (run 20261104-1837, PLMB-24220-R25 + P003): hook patch applied by Jeremy (old hook: ~/.claude/hooks/bash_allowlist_guard.py.bak-2026-11-04); snapshot OK (Revit model is on Autodesk Docs = backup "cloud", needs manual save-as; P003 copied); acad index complete (10 KB); revit index partial (24 KB: 220/102 KB dumps exceeded the bridge's ~3 KB return limit) -> scouts now slice dumps and index big MEP categories as counts only. snapshot-taker put sheets at top level -> prompt now pins the shape.
- Sheet export for visual check (2026-11-04): Revit batch_export PDF works (A0 page; the sheet is CENTRED AT 1:1, not scaled); exported file is named after the sheet title, and "&" cannot pass the Bash guard -> export per task folder, visual_crop.py takes the folder (+ --sheet W,H / --units frac). AutoCAD: orchestrator cannot call app tools (orchestrator_guard) and the read-only guard has no plot -> acad-writer publish-sheet task with tools/acad_dsd.py + tools/swarm_publish.lsp (library/). DSD paths must keep L:\ (Path.resolve() gave \EgnyteDrive\..., use abspath). Test on P003 P0.03 failed: PlotandPublishLog job 10 'Error(s) Did Not Plot' and the bridge timed out ~15 s; the same layout plotted twice on 11-03 before ~6 h of unsaved edits (DBMOD 29). Cause not found; no re-publish without Jeremy.
- Publish retry (Jeremy watching, 2026-11-04 19:02): job 11 Plotted in 13 s, PDF 42x30 at 1:1, crop legible; the bridge still timed out (publish outlasts one call). Job 10's failure was not reproduced. Rule: publish-sheet TIMEOUT is normal; confirm via PlotandPublishLog.CSV + PDF (MARKUP_SWARM_PROMPT Run protocol 5).

## 2026-11-05 AU CS2138 skills pass (Jeremy)
- Reviewed AU 2026 CS2138 (slides + 8-page handout) and a deep-research report (25/25 claims verified). Plan: ~/.claude/plans/imperative-bubbling-jellyfish.md.
- Added R29, O25. New skills revit-api, plumbing-code; contracts in revit-conventions/acad-conventions; lessons moved into skill references. Tools: tools/check_task.py; schema write.status timeout. Generators: gen_agents.py, gen_agents_upgrade.py, gen_agents_qaqc.py (7 agents changed). Backup: build/backup_2026-11-05/.

## 2026-11-06 22-022 retro pass (Jeremy)
- Retro items 1, 2, 4-8, 10-13 applied (3 already done, 9 = memory). Added A24-A26, O26-O28. Bridge: autocad-mcp branch swarm-fixes. Hooks: guardlib.py, lsp_lint_hook.py, tests/test_guards.py, scripter profile. Tools: lsp_lint.py, lsp_dryrun.py, library/acad/swarm_lib.lsp + test. Backup: build/backup_2026-11-06/.

## 2026-11-06 autocad-api skill (Jeremy asked: "an AutoCAD API skill similar" to revit-api)
- New skill ~/.claude/skills/autocad-api (mirrored to claude/skills/ by build/sync_claude.py): ActiveX from the AutoCAD 2027 type libraries (acax26enu.tlb + axdb26enu.tlb: 157 interfaces, 146 enums, vla- call forms, READ-ONLY flags), 491 AutoLISP/vl/vlax functions (Autodesk AutoLispExt help data, 2021), DXF group codes (2027 DXF Reference), .NET via dll2llm (1963 types), core.md (110 names our .lsp files call, with notes), checker scripts/acad_api_check.py (--lsp scans a whole script). Plan: ~/.claude/plans/go-partitioned-eich.md.
- Checker over all 137 swarm .lsp files (northgate junction excluded; helper libs via --with: swarm_lib, C22-R7-T1, Northgate ng-/b2- libs, 22-001 pc9fix): 7310 found, 1 real miss: `stringp` (no such AutoLISP function) in scripts/C22-TB-T1.v1.lsp:361 (superseded; current C22-TB-T1.lsp is clean). 2021 help names absent from the 2027 type library (62, e.g. *32 members, FileDependency) are reported DOC-ONLY.
- Generators: gen_agents.py (scripter loads autocad-api, reports api_checked + acad_members), gen_agents_upgrade.py (script-debugger .lsp branch); MARKUP_SWARM_PROMPT step 10 runs the checker before any AutoCAD writer. Hook allowlist change is pending Jeremy: HOOK_PATCH_2026-11-06_autocad-api.md. Backup: build/backup_2026-11-06b/.

## 2026-11-09 22-022 retro roll-in (Jeremy: "roll in the changes to agents")
- Retro 20261106-1325 P1-P19 plus the 11-07 Febco/P012 follow-up rolled in: acad-conventions references/scripting-lessons.md
  "22-022 Carmel lessons" section (live values, name/built-in clashes incl. the `abs` clobber, stage tags, search caps,
  literal swl:queue-command attaches, vla-Delete, text/markup that does not plot, delta layer, MTEXT size, Defpoints in clash
  scans, check plots in paper space, OLE frame choice, PDF row measuring, A&O-border PDF crops). Agent briefs: scripter,
  acad-writer, acad-scout, verifier (gen_agents.py); script-debugger (lsp_lint, live values, stage tags), visual-verifier
  (text must be visible, paper-space check) (gen_agents_upgrade.py); revision-planner (delta layers, OLE frame, other-discipline
  make/model + USC orientation), excel-writer (frame check, approved formula edits) (gen_agents_p67.py). LESSONS A3/A18 (bridge
  cannot open DWGs in LT), O17 (lsp_lint), X5 (formula approval / OLE frame). Not done (tooling, Jeremy's call): lsp_lint checks
  for setq/defun and built-in clashes and `(or (cdr ...` values, swl: helpers (delete-verified, copy-text, mtext-box, plot1),
  test_guards cases for swl:queue-command, the open root cause of entities that do not plot.

## 2026-11-09 Mansfield retro roll-in (Jeremy: D1-D4 yes, same branch -> main, make paths portable)
- Plan: retro/20261109-1100-agent-plan.md (A32-A50). Schemas: task_id pattern on expected files, sibling task check, write
  result_source. Tools: lsp_lint W5-W7, lsp_collide local collisions, lsp_dryrun --from-live + fail= detection, merge_ops.py,
  visual_crop --find (rotation-safe), acad_dsd --sheets/--sheets-file; tools/tests (27 pass). swarm_lib: swl:result-out,
  swl:mtext-bottom/-box, swl:ebox, swl:group-box, swl:clash-ex, swl:inside-vp-tol, swl:floating-vps, swl:vp-msbox,
  swl:on-sheet-p, swl:swarm-dir; swl:clash line filter fixed (missed lines crossing a box with no endpoint inside);
  library test 71 checks pass on 3 DWG copies. Hooks: paths.py (runtime paths), scripter/script-debugger Edit limited to
  scripts/*.lsp + own manifests (D1), acad-ops guarded close form (D2), acad-writer/acad-ops Bash profiles; 92/92 guard
  tests. Agents: scripter, script-debugger, acad-writer, acad-ops, acad-scout, verifier, visual-verifier (D4), retro.
  MARKUP_SWARM_PROMPT run protocol 17 (merge_ops, health after publish, issue protocol, open/close/rename, crops,
  --from-live). acad-conventions scripting-lessons "Mansfield 2026-11-09".
- Portability: swarm_paths.py (SWARM_HOME / CLAUDE_CONFIG_DIR / AUTOCAD_MCP_HOME, defaults from repo location + user
  home); hooks compute paths at runtime; .claude/settings.json uses $HOME; agent briefs rendered by gen_all.py; markdown
  uses ~/swarm, ~/.claude, ~/autocad-mcp. L:/Shared stays absolute. Run records (project folders, scripts/*.lsp, *.cs,
  HOOK_PATCH_*, LESSONS history) keep their original paths. Not portable: the claude.ai-synced plan-check-response-letter
  skill folder id (account-specific). Not done: live AutoCAD smoke test of the new briefs (next run is the test).

## 2026-11-10 Pacific Edge 24-071 roll-in (Jeremy: "review the lessons learned to implement into the agents")
- Lessons R30-R46, Q25-Q26, J10-J12 from the 24-071 Ocean North 100% DD run (11-04..11-10). Backup: build/backup_2026-11-10/.
- revit-conventions: Contract (borrowed elements, shared templates, no class declarations, hidden exception text) and
  references/scripting-lessons.md "Pacific Edge 24-071 lessons" (bridge shape, matching, ownership dialogs, elevation
  basis, work-plane families, worksets, templates, link display, schedule filters/styles, consultant shared params,
  grayscale export).
- Agents: scripter (Revit rules block), revit-writer (dialog on first write), revit-scout (elevation bases, not-visible
  triage, checkout status, background matching) in gen_agents.py; revision-planner (manual items, BEP compliance table)
  in gen_agents_p67.py; visual-verifier (export lag, sheet-number check, full-set mode) in gen_agents_upgrade.py.
- MARKUP_SWARM_PROMPT run protocol 18 (sync comment chars, plot before done, grayscale team sets, borrowed-element
  dialogs, BEP intake, doubtful visual findings, reflection guard, shared project.json).
- Tools added this run: tools/contact_sheets.py, tools/assemble_sheet_set.py, tools/bookmark_set.py,
  tools/c3_poc_list_24071.py.
- writer_guard exception added (Jeremy 11-10): typeof(IFamilyLoadOptions).GetMethod("OnFamilyFound"|"OnSharedFamilyFound")
  is allowed for the Emit family-load helper; every other reflection form and emitted call opcodes stay blocked
  (7 new test_guards cases, 99/99).
- Not done (Jeremy's call): the 120D combo roof drain family connector fix (SupplyHydronic -> storm); library copies
  of the P71 scripts.

## 2026-11-12 Pacific Edge 24-071 P71 retro roll-in (Jeremy: "revise the agents with lessons learned and push to git")
- Lessons O30-O31, R47-R58, Q27 from retro/20261110-p71.md (P71-SIDX-T1, P71-SAN-T1..T3, 11-10 afternoon, after the
  11-10 roll-in). Backup: build/backup_2026-11-12/.
- Agents: scripter (P71 rules block), revit-writer (dry run reaches Commit, no skipped dry run, pre/post warnings,
  cumulative write.json), revit-scout (reconcile after crash, ids from lists), verifier (warnings baseline, created-id
  lists, schedule cells null) in gen_agents.py; revision-planner (sheets in task.json, warning families, schedule
  checks on PDF) in gen_agents_p67.py; visual-verifier (sheet export, Q10), script-debugger (cycle cap, run id,
  revit_api_check, P71 causes), snapshot-taker (fresh per session) in gen_agents_upgrade.py.
- Not done: bash_allowlist_guard script-debugger/scripter + revit_api_check.py (R58): the auto-mode classifier blocked the
  hook edit as self-modification; needs Jeremy's OK or a permission rule.
- Schema: write.schema.json requires result_source (R53).
- revit-conventions scripting-lessons "Pacific Edge P71 lessons"; library/revit/pipe-branch-to-main.cs (from P71-SAN-T1.v6).
- MARKUP_SWARM_PROMPT run protocol 19.

## 2026-11-17 roll-in: 23-073 Blocks 6&7, 25-076, 26036 CFA, 25-061 WF (Jeremy: "implement the latest lessons learned and push")
- Tables repaired: R60 rejoined the R table; the J table had been split by '---' (J10-J12 twice): 25-076 rows are now
  J13 (parallel work), J14 (no condensate pump), J15 (final letter, no 'pending').
- Free-form notes moved into the R table: 25-076 R61/R62 kept; 26036 CFA R59 kept, CFA R60-R66 -> R75-R81.
- New from retro/20261116-1839.md (WF-R1-T1/T2): O37 (bridge on the right document / stale mcp-port.txt), O38 (fresh
  writer after a permission-mode change), O34 extended (index from another document), R82 (model -> sheet mapping,
  library/revit/model-to-sheet.cs), R83 (scout 'not found'), R84 (cloud on schedule rows, tags vs borders), R85
  (expected.json from the scout baseline, fallbacks covered).
- Hooks: O32 ('&' in quoted args) and O33 (home junction alias) fixed in bash_allowlist_guard.py / paths.py.
- Agents: scripter, revit-writer, revit-scout, verifier (gen_agents.py); revision-planner, response-writer final mode
  (gen_agents_p67.py); visual-verifier, script-debugger (gen_agents_upgrade.py); script-checker (gen_agents_cscheck.py).
  revit-conventions SKILL.md + scripting-lessons; MARKUP_SWARM_PROMPT run protocol 20.
- Open tooling: revit-mcp readPortFromFile should prefer the live Revit's port file and expose revit_instance to
  scouts (O37); bridge-side load-by-path for long scripts (R70/R72); check_task.py document check (O34).

## 2026-11-19 roll-in: 24-071 Village sheet setup, run 20261119-VSV
- Evidence: 24-071 STATUS.md 'Run 20261119-VSV' + 11-19 lines, manifests/VSV-*, scripts/VSV-*.cs, retro/20261119-VSV.md.
- New: O39 (one Revit job at a time incl. exports), O40 (sync after hand fixes), O41 (tooling: dialog_check via
  powershell.exe, full python path, run-id grammar, publish from swarm-data), O42 (live agents/hooks lag the repo),
  R87 (cross-document viewport alignment by a model point, XY only), R88 (reply lag after a timeout), R89 (no heavy
  scans), R90 (template scale non-controlled + re-set), R91 (copy viewport types), R92 (link-document fallback).
- Extended: O23, O26, R52, R65, R76, R77 (recurred), R82 (absolute vs difference), R86 (rolled in), Q27.
- tools/snapshot_backup.py accepts YYYYMMDD-<WORD> run ids. Agents: scripter, revit-writer, revit-scout, verifier
  (gen_agents.py); visual-verifier, snapshot-taker, script-debugger (gen_agents_upgrade.py); script-checker
  (gen_agents_cscheck.py). revit-conventions SKILL.md + scripting-lessons; MARKUP_SWARM_PROMPT run protocol 21.

## 2026-11-20 roll-in: 26021 Erewhon Costa Mesa Site & Shell PC1, run 20261117-ECM
- Evidence: 26021 STATUS.md (run 20261117-ECM), manifests/ECM-*, scripts/ECM-*.cs, retro/20261117-ECM.md.
- New: O43 (re-scout after a pause), O44 (list before creating a folder; City naming), O45 (calcs from the live
  model), O46 (tracker answers/fixes at every update), O47 (project-scoped instructions), O48 (Outlook drafts via OWA),
  O49 (letter builder PYTHONUTF8 / --filler), R93 (sheet text anchored to named elements, PDF border), R94 (cleanout
  match, west/east by XY), R95 (pipe resize recipe), R96 (sticky schedule header cells), R97 (schedule widths, row
  heights), R98 (moving schedules/text between sheets), R99 (own-Transaction dry run; L5 false positive).
- Extended: O39 + R65 (batch_export never; Document.Export appends -1), R37 (linked view in the link document), R52,
  R58, R66 (copy an existing sequence id), R67 (obstacles), R75 (fitting centerline), R86.
- Not rolled in (project-specific): TI hiding in the 26021 arch link, the 26044 project number, stamp files.
- Agents: scripter, revit-writer, revit-scout, verifier (gen_agents.py); visual-verifier, script-debugger
  (gen_agents_upgrade.py); script-checker (gen_agents_cscheck.py). revit-conventions SKILL.md + scripting-lessons;
  run-tracker SKILL.md (O46); tools/revit_cs_check.py L5 note; MARKUP_SWARM_PROMPT run protocol 22.

## 2026-11-20 roll-in (b): open-items sweep (Jeremy: "is there anything from the lessons learned we need to implement still")
- Status column: A28, A30-A50 were already built in by the 2026-11-09 Mansfield roll-in but still read "open"; marked.
- A51: tools/lsp_collide.py third output line "subr-shadows" (parameter/local/setq/foreach names that are AutoLISP
  built-ins in any case; names from the autocad-api skill's autolisp.json, fallback list); 2 tests in
  tools/tests/test_tools_misc.py (45/45 pass); no hits on the 70 existing .lsp files. scripter + script-debugger
  briefs, acad-conventions scripting-lessons "23-082 PAD".
- A52: swarm_lib swl:entmake-cloud always writes a NEGATIVE bulge (outward on clockwise vertices); swl:cloud-check
  rejects any positive bulge; 2 library tests added. scripter + verifier briefs (check arc direction, not value).
  lsp_dryrun had been failing "File load canceled" for every .lsp: AutoCAD 2027 TRUSTEDPATHS was empty (SECURELOAD
  default 1). Set 2026-11-20 at Jeremy's request (HKCU AutoCAD R26.0 ACAD-A101:409, <<Unnamed Profile>>, Variables):
  C:\Users\j\swarm\...;C:\Users\Jeremy\swarm\...;C:\Users\j\autocad-mcp\lisp-code. Edit only with AutoCAD closed.
  Library test after: PLAN 37/37, RUN 34/35 incl. both A52 tests (the 1 fail = test drawing had no floating viewport).
- A27 (xref via ActiveX), A29 (ssget _X + 410 for model space): scripter brief.
- Q22 (cloud clash on the arc envelope, small arcs in dense notes, render before PASS): scripter + verifier.
  Q23 (code editions in image-only note blocks): sheet-reviewer, code-reviewer, xsheet-checker.
- build/writer_guard.patched.py is an untracked pre-11-02 copy of the guard, not a pending patch: delete it.
- R58 + X4 hook patch (build/hook_patch_2026-11-20/) installed by Jeremy 2026-11-20, test_guards 118/118.
- Still open (Jeremy): R46 roof drain family connector; tooling O37,
  R70/R72, O34, and the 22-022 swl: helpers / test_guards for swl:queue-command. (All but R46 closed 2026-11-25.)

## 2026-11-20 ChatGPT fallback (Jeremy: "when a script fails multiple times, fallback to requesting assistance from chatgpt")
- Added R100 (same day, Jeremy: "so opus is first, chatgpt next": debugger c1 -> opus fix mode -> debugger c2 + ChatGPT -> FAIL). build/gen_agents.py: CHATGPT_CONSULT section, fix-mode text; build/gen_agents_upgrade.py: script-debugger cycle 2 consult + ChatGPT tool, debug.json "chatgpt", retro metrics; claude/hooks/writer_guard.py: <task>.chatgpt.json allowed for script-debugger; MARKUP_SWARM_PROMPT FAILED SCRIPT.

## 2026-11-25 roll-in: remaining tooling items (Jeremy: "roll them in")
- R70/R72 (load by path): tools/patch_revit_mcp.py --codefile-only (installed on this machine; backup
  index.js.pre-swarm-codefile) adds send_code_to_revit codeFile (absolute .cs), expectSha256 (gate's sha256 of the
  bytes) and expectMarker (line-1 "// <task-id> v<n>"); CRLF normalised like the gate. Tested on a scratch copy over
  MCP stdio (schema, both-fields / missing / relative / marker / sha refusals; a valid call reached "connect to Revit",
  no Revit was open). tools/revit_cs_check.py --emit-file prints those arguments instead of the code (test added,
  tools/tests 52/52). guardlib.revit_code: writer_guard (revit, revit-ops), revit_readonly_code_guard judge the FILE
  text; codeFile must be absolute, *.cs, under swarm, <= 1 MB; orchestrator sync template never takes codeFile
  (test_guards 133/133, 12 new cases). Briefs: revit-writer (--emit-file -> codeFile, fallback --emit-code on an
  unpatched server), scripter + script-checker + revision-planner + script-debugger (stage by concern, no ~450 cap;
  >~1500 lines needs a reason; marker mandatory), revit-conventions SKILL + scripting-lessons, MARKUP run protocol d.
- O37: the same patch makes the unpinned fallback take the first mcp-port.txt (2027 -> 2023) whose port answers;
  revit_instance status shows portFiles + liveFallbackPort. Briefs: MARKUP 21a, revit-conventions.
- O34: already closed by the 2026-11-20 run-speed commit (check_task NEEDS_SCOUT / confirmed_target_ids); status fixed.
- 22-022: lsp_lint W6 (or-values) and lsp_collide subr-shadows (A51) already covered the lint items, and test_guards
  already had the swl:queue-command cases; added A53 helpers. swarm_lib headless tests PLAN 37/37, RUN 34/35 (the
  known no-floating-viewport drawing), lsp_lint/lsp_collide clean.
- Still open: R46 (roof drain family connector, Jeremy); P12 root cause of text that does not plot (needs a live
  test plot); first live Revit run with codeFile (new MCP session needed: running sessions keep the old server).
- Not installed: the --health-only patch named in README (never applied on this machine).

## 2026-11-20 26030 Aritzia QAQC1 (run 20261120-ATZ)
- O50 (fixed 2026-11-25: sheet_tool accepts swarm-data junction targets): sheet_tool.py resolves outputs and refuses anything outside swarm/, so a QAQC project folder that is a swarm-data junction fails prep. Made 26030 a real folder under swarm/. Either let sheet_tool accept swarm-data or create QAQC project folders as real folders.
- Q29 (fixed 2026-11-25: reviewers give "approximate", locators own `check`): REVIEW_BRIEF_TEMPLATE asks reviewers for rect_quality "exact" via `sheet_tool check`, but the guard allows sheet-reviewer only render|zoom|text (and code-reviewer none). Every reviewer reported "check blocked". Drop that line from the template (locators own `check`) or allow `check` for reviewers.

## 2026-11-20 run 20261120-ATZ (Aritzia 26030)
- R101: Never commit a DELETE stage before its REBUILD stage has a dry-run GO. Pair delete+rebuild in one TransactionGroup, or dry-run the rebuild against the deleted state inside a rolled-back group first. (ATZ-R20: T1 committed, T2 NO_GO on 2in vent connector, cleanup could not recreate the 2x1-1/2 reducer; recovered only by discard-and-reopen to last sync.)
- R102: Before setting a title-block date, scout which parameter the TB label reads. Here Date = sheet shared param "Project Start Date" (GUID 3d21cc7a-...), not SHEET_ISSUE_DATE.
- R103: Rerouting a vent: read the fixture vent connector size first; a smaller route needs the reducer kept/recreated (CPC 703.2 no-shrink guard caught it).
- O51: Discarding unsynced bad work: user closes without saving, reopens from ACC, then a read-only reconcile against the last-sync checklist before any write.
- V12: visual-verifier crops land in swarm/crops (visual_crop.py), not the run folder; don't ask for another path.
- R104: A text-edit task's OLD fragment can be changed by an earlier task in the same run (R5 -> R26 SK1); name the schedule holding each cell and re-derive OLD from earlier tasks' scripts. Give text scripts a read-only "find" mode.
- R105: Before a schedule-row script, scout which schedule actually prints the strings (R27 v2 searched the symbol legend; abbreviations were in 'P5.00 ABBREVIATIONS').
- R106: NewTeeFitting for a wye on a sloped main can refuse ("angle too small or too large"); pit-drain ties go to the hand-fix list after one NO_GO.
- O52: Read tracker answers at EVERY bridge-idle point, not only at planned decision points (missed R26/R27 answers for ~40 min tonight; 3rd miss this run).
- R107: 45-deg wye on a sloped horizontal main: NewTeeFitting (BreakCurve + 3 connectors) is refused ("angle too small or too large"). Working method (R13-T2 A.v4, from ChatGPT 2nd opinion manifests/ATZ-WYE.chatgpt.md): place the wye FamilyInstance, set 'Nominal Radius n' instance params via an explicit sizeMap param ("1,2|3" = run|branch for 120D_Wye 45 Deg Tee Reducing), 3D-align run to the main's flow vector + roll about it for arm grade, BreakCurve after placement, trim to port origins, ConnectTo, check |Nport+Nend|.
- R108: Scripted Document.LoadFamily(path) returned false (no exception) for 3 library .rfa files on L: tonight (filter, dual check, floor sink) though the files are complete OLE files; families were not already loaded. Unresolved: plan for a hand load, don't burn script cycles.
- R109: Resizing a connected wye branch via its 'Nominal Radius 2' instance parameter inside a delete+rebuild group worked with a DialogBoxShowing auto-cancel in place (R17-T2 v4); no modal appeared.
- O53: A tag/size stage should skip (report) views with crop off or unlocked 3D instead of failing the whole task.
- O54: After editing expected.json, re-run script-checker before the writer: the gate refuses a stale precheck (R20-T3).
- R110: R108 resolved: copy the library .rfa to a local temp folder and call document.LoadFamily(localPath, out Family) in the script's own Transaction (mode none) with a logging dialog handler; 3 Revit 2021 families loaded first try.
- R111: Switching a Revit link to ByHostView makes it follow the host phase filter; plumbing plans on 'Show All' then show the arch demolition. Use Custom + SetPhase/SetPhaseFilter (link ids, e.g. 'Show Previous + New') with no LinkedViewId to hide demo and keep linked annotations off.
- R112: Library accessories may size by TYPE params (filter: 'Connection RADIUS' drives the connector) and some only regenerate in their rated range (dual check 1/4-3/8 fails at 1/2); probe with a +0.01 driver search before placing.
- O55: Deleting a pipe piece cascades to its size tags; scripts that split pipes must record and re-create dependent tags (ACC-T2 v5/v6).
- R113: Auto-layout of pipe tags in isometric risers did not converge in 5 versions: a tag's measured text box shifts 0.5-1.8 in and changes width with leader side/geometry, so predicted boxes are wrong, and measure-after-place loops reject or cross. Don't script riser tag cleanup; hand it to the drafter (or only offer duplicate-tag deletion).
- R114: View3D.Duplicate(WithDetailing) then shrinking the section box leaves the copied tags/notes of hosts outside the box floating in the view; delete orphan annotation in the same task (or duplicate without detailing and re-tag).
- R115: Sheet 'Drawn By' can live in 3 params (SHEET_DRAWN_BY, shared 'MEP_Drawn By', a second 'Drawn By'); set all by Definition.Name and check the printed sheet.
- O56: Packing viewports: measure GetBoxOutline+label first and try all orders; the title-strip edge fell back to tbMinX+3.6 ft (geometry not found).

## 2026-11-25 roll-in: ATZ + VSM retros, EBR (A54-A58), 25-045 Excel
- From retro/20261120-ATZ.md: R116 one top-level try/catch-return around everything (P3; revit_cs_check L16, error on
  writing scripts), R117 debug cycle files <task>.debug.c<n>.json + per-task failure counter (P8; writer_guard, MARKUP
  23b), R118 no size change on a connected fitting without a DialogBoxShowing Cancel handler (P1), R119 no wrapper reads
  after Delete/RollBack (P2), R120 label column per row (P4), R121 tag match by regex / text box / apply the resolved
  subset (P5), R122 NO_OP = failed (P6), R123 connector topology baseline (P7), R124 fitting feasibility by a rolled-back
  SubTransaction (P9). P10 (line budget, precheck hash of expected.json) already covered: codeFile roll-in + O54 gate.
- From retro/20261123-VSM.md: R125 keynote settings / Duplicate Types dialog (P1), R126 result file for modal-prone
  scripts (P2), R127 live counts, scouts quote the query (P3), R128 exact-case parameter match (P4), R129 view-graphics
  task before sheets (P5), R130 line weights hand step first (P6), R131 SetLinePatternId (P7), R132 annotation types in
  LOAD (P8), R133 view-range levels (P9), R134 warnings count in the dry run (P10), O57 tracker before the first scout
  (P13), O54 extended (writer never re-checks, P14). P11 = R116; P12 superseded by codeFile. The cross-document checklist
  is in revit-conventions scripting-lessons "Village move VSM".
- ATZ run notes R101-R115, O51-O56, V12 rolled into scripter / revit-scout / revit-writer / verifier / script-checker /
  script-debugger briefs and scripting-lessons "Aritzia 26030 ATZ"; O50 and Q29 fixed in tools; EBR A54-A58 rolled into
  scripter, acad-scout, verifier, visual-verifier and acad-conventions scripting-lessons; X6 into excel-writer.
- Files: build/lessons_2026-11-25.py (briefs, skills, MARKUP 23), tools/revit_cs_check.py (L16 + test),
  claude/hooks/writer_guard.py (+3 tests), tools/sheet_tool.py, templates/REVIEW_BRIEF_TEMPLATE.md,
  build/gen_agents_qaqc.py, tools/xl_ole.ps1 + claude/hooks/excel_bash_guard.py (X6).
- Still open: R46 (roof drain family connector, Jeremy); P12 (22-022) text that does not plot; first live run with
  codeFile and with L16 in force (older scripts in scripts/ fail L16; only new versions must pass).

## 2026-11-25 run 20261125-OVV78 (24-054 Oak Valley Village, RFI 78, AutoCAD P130)
- A65: Scout/plan from a plot of the CURRENT DWG (publish a before-plot first), not the last issued PDF. The 11-24 DWG already had the grid-2 main and a sub-meter removed by hand; calibrating from the July Bulletin 1 PDF sent 3 scouts hunting for entities that no longer existed.
- A66: Whole-model searches: iterate vlax-for ModelSpace + GetBoundingBox; ssget fence/crossing only sees on-screen objects (CTAB was a paper layout) and group-10 filters miss OCS objects.
- A67: Saved originals for CHECK must keep full precision (rtos/vl-princ with 8 decimals, not vl-prin1-to-string 6 sig. digits) or CHECK false-fails on edited labels (T3).
- A68: Label clouds wrap the whole label (size + WSFU lines); cloud copied leaders by their text box; cap symbols >= 1/4in on paper (24in model at 1:96).
- O69: acad-writer needs the snapshot path given explicitly when it lives in the project folder (it looked in swarm/snapshots/).
- O70: Task ids must match <prefix>-R<n>-T<m> (OVV-R78-T0); 'PUB0' style ids are rejected by the writer.

## 24-071 Ocean South move, run 20261125-OSM (2026-11-26, retro/20261125-OSM.md)
- R135: Cross-document CopyElements scripts answer the Duplicate Types dialog (Dialog_Revit_PasteSimilarSymbolsPaste) with DialogBoxShowing OverrideResult(1), count auto_ok, unsubscribe in finally; Jeremy never clicks. Supersedes the R125 'Jeremy clicks OK' wording. (OSM LOAD A3 auto_ok=6, 0 timeouts)
- R136: CopyElements of Levels/Groups drags in referenced scope boxes as new elements: copy per kind, scope boxes first, diff new volume elements, re-point/clear the level Scope Box parameter, delete strays; log the copy-all exception message. (OSM-LOAD-T1 debug c1)
- R137: Viewport.Create can return null (no throw) for a view just copied across documents: Regenerate first, null-check with a retry, one SubTransaction per non-plan viewport, failure = HAND line. (OSM-SHT-T1 debug c2)
- R138: Find a plan view's crop region element by a view-scoped collector (OST_CropBoundary) or the CropBoxVisible off/on id-set difference, not GetDependentElements; report each strategy's count. Amends R23. (OSM-SHT-T1 debug c3 + ChatGPT)
- R139: Text/sticky schedules move by CopyElements of the ViewSchedule (rebuilt ones lose header text); count placements via ScheduleSheetInstance. Amends R96. (OSM-FIX-T1 A, FIX-S1)
- R140: A sheet-move verify compares content per viewport (schedule cell text, owned element counts, grid names, link settings) and the first PDF compare happens right after the sheet stage, before VG/cleanup/syncs; counts-only is PASS_COUNTS_ONLY. Recurs from VSM. (OSM visual a1)
- R141: Scout root causes are hypotheses: measure source vs target on the exact views with a read-only script before a fix is scripted; the measurement beats a conflicting digest. Extends Q9, R83. (OSM-FIX-S1/S2, FIX-T2)
- R142: LOAD copies host grids with the levels; grid 'slightly off axis' warnings show only after commit, compare to the source count. Extends R134. (OSM-FIX-T1 B (15 warnings, 16/18 grids))
- O58: At the gate list per sheet group the links and model geometry the views need; groups needing links the target lacks or geometry not being copied are excluded or 'cannot match' before scripting. (OSM site sheets (10 built, then deleted), C-P4.00)
- O59: Run start: codeFile probe + reconnect; precheck records script and cleanup; no tools/ edits mid-run; after one, re-precheck all queued scripts in one batch. Extends O54. (OSM LOAD, SHT B NOT_RUN x3)
- O60: Run start: list the tools the run needs (ArtifactData, Agent, Write, ChatGPT) and ask Jeremy to add allow rules via /permissions; never edit settings.local.json. (OSM tracker error 7)

## 2026-11-26 roll-in: OSM retro (24-071 Ocean South move 20261125-OSM)
- R135-R142, O58-O60 above plus R143 (view range on a level that exists with another elevation: check absolute
  elevations, per-view SubTransaction, HAND with both elevations; OSM-VG-T1 A2) rolled into: scripter (R135-R139,
  R142-R143, R128 resolver, restore.json), revit-writer (R135/R142/O59), verifier (R140), visual-verifier (R140),
  revision-planner (O58/R140/R141), revit-conventions SKILL.md + scripting-lessons "Ocean South move OSM" (checklist
  17-22), MARKUP_SWARM_PROMPT 24 (O59/O60/O58/R140/R141, workflows).
- Open: real cause of the 9 Reef Tower plan differences (arch link version?) and the ~100 missing section/callout
  markers; R125 'Jeremy clicks' wording is superseded by R135.
- Files: build/lessons_2026-11-26.py.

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

## 2026-11-30 run 20261130-RLV (24-071 R25, P-P1.02 link display)
- R158 Revit link display in V/G has two rows per link: the main row is the RevitLinkType, the rows under it are the
  RevitLinkInstances. Jeremy's "linked views" (Custom + linked view) and link on/off are set on the TYPE row; reading or
  copying only instance ids misses them (v3 hid instances only, VS stayed By host view). CORRECTED 2026-12-09 (VCL):
  Get/SetLinkOverrides loses the V/G halftone and per-link annotation categories; copy link display with a temp
  template (only VIS_GRAPHICS_RVT_LINKS controlled) + ApplyViewTemplateParameters, then retarget LinkedViewId by
  name/level in the link doc, delete the temp template; pilot one view and compare plots. GetLinkOverrides does not show a row's hidden state; read Element.IsHidden(view).
  Script: scripts/R25-LV-T1.v4.cs.
- R159 Before annotating a view, the scout reads View.AreAnnotationCategoriesHidden (V/G "Show annotation categories in
  this view"), not only per-category hidden flags: with it off, every TextNote/annotation is created but invisible, the
  baseline plot is blank and a view collector counts 0 (24-071 POC, cost 2 debug cycles + an ask). Count view-owned
  annotations with ElementOwnerViewFilter, never FilteredElementCollector(doc, viewId) (visibility, not ownership).
  Annotation symbols: rotation from GetTransform().BasisX (LocationPoint.Rotation throws). Script:
  library/annotate-poc-exhibit-POC-ANN-T1.cs.
- O65 tools/dialog_check.ps1 reports CLEAR while a popup/context menu (window class #32768) is open in Revit; the
  bridge then stalls (writer TIMEOUT 300 s) and later replies lag one call. On a writer TIMEOUT with dialog_check CLEAR
  and ~0 Revit CPU, list the process's visible windows; a #32768 window = ask Jeremy to press Esc, then reconcile
  read-only (24-071 POC 12-03: nothing had landed). TODO: teach dialog_check.ps1 the #32768 class.
- R160 Label layout on a crowded exhibit: never let the script search for label spots (24-071 POC re-layout v2-v5: four
  NO_GO dry runs, ladder exhausted twice; the search put labels across the lane on the wrong building and its 3-ray
  leader approximation missed a real leader crossing). Pin every label centre in the spec, check the pinned set offline
  (python: box overlap/gap, leader-box, leader-leader with top/mid/bottom attach and +/-8% width), render a mock-up over
  the last plot, and let the script place exactly and only gate with live geometry (TextNote Width, leader End). v6 went
  GO first try. Live 1/8" DINBek at 1:192 = 1.31-1.58 ft per character, 3.2 ft per line. Script:
  scripts/POC-REL-T1.v6.cs; checker: the offline check in the run's tmp (port to tools/ when reused).
- R161 Placing a different view on a new sheet "like" an existing one: gate on model-point alignment (R87 residual) and
  the drawing area, not on equality with the other viewport's box (24-071 P0.53 v1 NO_GO: the POC view had annotation
  above its crop). Title block border lines are not readable from GetInstanceGeometry on the RDC E1 block (0 long lines
  found); when the box equals an issued sheet's viewport box, that issued sheet is the proof, and the sheet PDF gets a
  visual check.
- O66 task.json follows schemas/task.schema.json exactly (no extra keys like cleanup/depends_on: put them in 'change');
  any task.json edit makes its precheck stale (bound to the task bytes), so re-run the precheck before re-sending the
  writer (24-071 POC 12-07: 2 wasted writer round trips).
- R162 Deleting a whole line of a TextNote through GetFormattedText/TextRange can corrupt the neighbouring line (24-071
  POC-CLN v4: removing E1's last line changed line 3; caught by the per-line read-back gate). Read the per-line B/U/I
  codes first: if every line is plain, rewrite TextNote.Text from the kept original lines and gate each line; use the
  formatted-text route only for in-line replacements on formatted notes. Moving notes: gate live centres against the
  LIVE positions (a verifier/scout readout), never against approximate boxes from a layout file (v2 NO_GO on M5 0.5 ft).
- O67 A writer never saves the bridge reply to a path the script itself writes (24-071 POC-CLN R5: the writer's Write of
  the reply replaced the script's result.txt, losing the full-precision record of the deleted notes). Writers save the
  reply as <task>.<req>.reply.txt; scripts own <task>.<mode>.<req>.result.txt.
- R163 Offline label layouts must use the LIVE notes-block extent (line count x 3.2 ft from its top), not a box copied
  from an earlier layout (24-071 POC-ADJ D1 NO_GO: G went 10 -> 9 lines, my checker's bottom edge was 0.8 ft off).
  Add a "leader stays 2.5 ft clear of other symbols" rule to the optimiser: two POC arrows 5 ft apart (Reef Wing SS/SD)
  need labels on opposite sides. Where a lane edge has no room for a new label, add a second leader to the
  existing label instead (TextNote.AddLeader).
- O68 A check round needs a CONTENT pass, not only visual: after moving POCs to C3 points, labels still said 'INV.'
  (model) and note 7 claimed every POC was at C3's point (24-071 CHK3). Whenever an arrow moves off the model exit,
  re-word its invert to 'EST. INV.' in the same task, and re-test every notes-block claim against the labels.
  A leaderless TBD note must sit >= 7 ft from any other label's symbol or it reads as pointing at it.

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

## 24-071 Bahia/Seas cleanup, run 20261209-VCL (bridge outage)
- O78: Revit 2025 and 2026 add-ins both use port 8080 (each Addins/<year>/revit_mcp_plugin/mcp-port.txt). With Citadel open in
  2026 the first scout hit the wrong model; when Jeremy opened R25 in 2025 the port changed hands mid-session, a request from this
  session never got a reply, and our revit-mcp server answered every call "busy" (its own activeRevitRequests counter, not Revit).
  /mcp reconnect cleared the counter; the add-in itself then timed out (5 s) with Revit idle until Revit was restarted.
  Rule: before dispatching after a port change, check `Get-NetTCPConnection -LocalPort 8080 -State Listen` -> owning Revit
  window title; "busy" = our own stuck request -> /mcp reconnect; 5 s timeout with Revit idle -> restart Revit. Also
  get_project_info health=true fails with "no matching request marker" on a working bridge: use compact get_project_info instead.
  Proposed (needs Jeremy's OK): give the 2026 add-in its own port (8081).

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

## 2026-12-11: concurrent projects (Paseo B17/B14 Revit run blocked by the Kiley Ranch KRD AutoCAD run)
- O80 One shared swarm/manifests/project.json made two live projects knock each other out: KRD (AutoCAD) overwrote it
  and project_app_guard blocked Paseo's revit-scout ("this project uses ['autocad']"); run_queue start would have
  restored ours and blocked KRD in turn. Now: each run registers swarm/manifests/active/<task_prefix>.json
  (tools/project_pointer.py register|touch|release|list|which; claude/hooks/projects.py), the app guard allows an app
  while ANY active project lists it, check_task finds the project by task-id prefix, run_queue init/start register
  and refresh only their own entry (never write project.json), bridge_timing logs a call under every active run on
  that app ("shared_with"). Agents read their entry, never the shared file. Entries expire after 24 h. -> agent
  (gen_agents COMMON/POINTER, acad-ops, revision-planner, response-writer, comment-tracker), MARKUP_SWARM_PROMPT
  Step 0 + section 6, hooks + tests (test_guards 150, tools/tests 85).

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

## 2026-12-11 speed pass (Jeremy: "do all"; speed over tokens; measured with tools/perf_report.py)
- O89 Bridge calls are ~5-15% of active run time; the rest is agent and orchestrator generation and handoffs (PSD:
  6 min median gap between a stage finishing and its successor starting; orchestrator 500-1,950 Opus turns at
  200-500k context; scripter-revit median 134k output tokens; script-checker 372 runs, 92% PASS).
- O90 Speed levers built in: orchestrator fast mode; per-agent `effort:` and `skills:` preload (build/gen_agents.py
  EFFORT/PRELOAD); `run_queue.py next` + tools/brief.py briefs; combined `dw-` dryrun+write stages;
  tools/precheck_fast.py before script-checker; Edit allowed on scripts/*.cs (writer_guard); shared Revit prelude
  (`// @prelude swarm`, library/revit/swarm_prelude.cs, -31% on the demo); 11 library probes + tools/verify_probe.py
  + expected.json "probe" objects; export-visual-sheets.cs; context hygiene (/clear at phase boundaries, no PNG reads).
- Rolled into: all agents (effort/skills), scripter-revit/acad, script-debugger, revit-writer, revit-scout, verifier
  (new "verifier" Bash profile), MARKUP_SWARM_PROMPT sections 1, 2, 6, 7 and section 13 (old 24-27 condensed).
- Open: first live run of a prelude script, a dw- stage and verify_probe; compare `perf_report.py runs` before/after.

## 25-021 Morning Vista WA17 (Bulletin 13 / Delta 15), run 20261211-WA17 (retro/20261211-WA17.md)
- R203 Copy-and-splice tasks (new meter, stub, header tee) get a scout probe per connection (target pipe, port
  direction, margins, clearance); a connection no pipe takes is a plan question, not writer retries (R4-T2 v17, R4-T4 v21).
- R204 AutoCAD: a vertex list built with cons is reversed before the shoelace sign; verify from raw group-10 order.
- R205 Re-created tags with broken host refs are measured against the host, not the old (far away) head (R13-T3).
- R206 Table/legend-row tasks: scout records minimum row height, row index and viewport outline; a legend row in a
  schedule committed by an earlier task is a second task (R5-T2 v7, R7-T1).
- R207 A new cloud overlapping a same-revision cloud is merged in the script; a rising warning count is read by
  description in the same task (R12-T1, R1-T1 HAND clouds).
- O91 AutoCAD cloud/tag tasks get a zoom-capable visual stage in the chain; expected.json state paths come from the
  task id (WA17-T2/T3 VIS unverifiable, wrong state-file task).
- O92 AutoCAD write tasks store pre-run entity count, layer count and DBMOD in expected.json (R10-T1, R11-T4 null).
- O93 An export with the same byte size as the previous one after a change is stale: re-export, compare page images.
- O94 Plans written as a REVISION_PLAN table become the run queue (tools/plan_table.py, run_queue init --from-table):
  WA17 ran a hand chain, so next/briefs/precheck_fast were unused.
- O95 Prelude scripts write full ids/cleanup params to an ids_file; the ~2.3 KB return truncated them in WA17.
- O96 precheck_fast.py --task-id prechecks the latest script version (WA17 re-versioned to v21).
- A74 When the coordinator changes the intended end state mid-task, regenerate expected.json and CHECK together and
  bump the version; a verifier never runs on a stale expected.json (R5-T4). (Retro's A71/A72 renumbered.)
- Speed pass in practice: 143 prelude scripts, no prelude compile problem in the logs read; 21 vprobe probes (first-
  time success not yet confirmed); dw- stages unused.
- Rolled into: revit-scout (R203/R206), acad-scout (O92), scripter-revit (R203/R205-R207/O95), scripter-acad
  (R204/A74/O91/O92), revit-writer (O93/O95), verifier (R204/A74/O91/O95), revision-planner (R203/R206/O91/O92/O94),
  revit + acad scripting-lessons, MARKUP_SWARM_PROMPT section 13. Tools: plan_table.py, prelude ids_file,
  precheck_fast --task-id.

## 2026-12-15/16 run 20261215-PKP (24-071 parking PC2, R25) - rolled in 2026-12-21 (section below)
- R208 Deleting one of two stacked duplicate title blocks: the delete cascades that TB's own revision-schedule set (ViewSchedule IsTitleblockRevisionSchedule, its ScheduleSheetInstance, a Viewport whose SheetId reads -1, nocat elements, GraphicsStyle). Cascade acceptance must be by GetDependentElements of the TARGET TB only (not all TB revision SSIs on the sheet - v2 bug) and must allow a revision-schedule viewport with no sheet id. 3 NO_GOs (v1-v3), nothing landed. CORRECTED by R226: the script route worked the next morning (PKP-R53-T1).
- R209 New revision on sheets that must print a letter: the default numbering sequence printed '1'; a single-value sequence ('PKP-B' = ['B']) gave 'B'. Script reports the printed number in the dry run and NO_GOs on mismatch (mkseq fallback).
- R210 Sticky schedule text edits: a text search across a sheet's schedules hits comparison/code rows too (P-P0.12 trap primer: 3 hits, 1 in scope). Target fixed cell addresses after the first dry run.
- O97 Template sticky schedules (P0 sheets) carry internal spreadsheet notes, other jobs' headers (26-001 Amara Bay, LADBS, 942 Mission Hotel) and hotel quantities into a new set. Run a full-set text sweep (internal notes / other editions / other jobs / decision contradictions) at intake, before the plan.
- O98 bash_allowlist_guard allows build_letter.py only at ~/.claude/skills/synced/...; the skill now lives under ~/.claude/plugins/synced/<id>/plan-check-response-letter/skills/... - response-writer blocked (REPORT.md).
- J16 (first logged as J13, already taken) Jeremy 12-16: no assumptions - open decisions go on the tracker as questions even overnight; unfixable items in the tracker manual list (memory no-assumptions-ask-on-tracker).
- R211 (PKP 12-16) Sticky P0 schedules are SHARED across buildings' P0 sheets (one ViewSchedule placed on P-P0.06, F-P0.06, D-P0.06, B-P0.06, S-P0.06 ...). Editing a cell edits every building. Before any schedule cell/row edit, list every sheet the schedule is placed on (ScheduleSheetInstance map) and NO_GO when a placement is outside the run's sheet scope unless the human allows it; the parking-scoped fix is a duplicate schedule swapped onto the in-scope sheet. Six edits leaked this run (gas calc, trap seal, fixture-unit calc, spec summary, abbreviations, fixture schedule).
- R212 (PKP 12-16): Sticky (Excel-linked) schedule edits must locate every cell by its ROW LABEL and column header, never by a row/col index taken from a scout; a "scheduled" value usually appears twice (equipment row + check block) - edit both. Index mapping in PKP-R39 v2-v4 changed the REQUIRED cells and missed the pump rows; only the visual check caught it (API verify passed).
- R213 (PKP 12-17): Before editing ANY shared sticky schedule (even under an "all buildings" approval), list its placements and refuse if none is on the run's own sheets (P-P): R48 v4 edited Sticky-P0.37, which sits only on other buildings' sheets; reverted.
- R214 (PKP 12-17): Shared sticky templates can carry another project's CONTENT (counts, provenance, pump results), not just names - on each parking sheet check every sticky for foreign numbers and swap to a filled parking-only copy or remove the instance from the sheet.

- R215 (PKP 12-16): Tags do not hide when a view filter hides their host pipes; after splitting plans by system filters, delete tags whose hosts are hidden by that view's filter, and tags on items that are piped only to the other set (decide by connected pipe system type, never by family names: storm pipes here are typed Sanitary and garage "area drains" go to sanitary).
- R216 (PKP 12-16): Placing one schedule on a second sheet makes Revit create '<name> InternalN' ViewSchedules; post-checks must tolerate them. Sheet-owned key plan/section linework is not copied by View.Duplicate/WithDetailing: copy sheet-owned elements (exclude images; a copied ImageInstance gets a new type).
- R217 (PKP 12-16): Task text must give ids, not display names: three dry runs stopped on name guards written from my wording (view, level, view-by-name). Scout ids for schedules may be ScheduleSheetInstance ids, not ViewSchedule ids.
- R218 (24-071 PKP 12-16): a new ViewSchedule's HEADER section in Revit 2025 starts at 1 row x 1 column, and InsertColumn on the header leaves column 0 at width 0 - so a sticky (header-cell) table must grow rows/columns from the live counts and then set every header column width explicitly. Jeremy: build the minimal base element first (create + place + text), then fix widths/merges/position in small follow-up edits, each checked from a sheet screenshot (library/export-sheet-image-PKP-IMG-T1.cs); fit/overlap is report-only, never a pre-write NO_GO. The scout's "free area" ignored the title block's inner border (~39 in on a 42 in sheet): read free areas from a screenshot, not from viewport outlines.
- R219 (24-071 PKP 12-16): Link display in R25: Get/SetLinkOverrides must use the link TYPE id (instance id returns null); copying a reference view's Revit Links V/G via a temp template only changes views that differ. When grids or colour still print after link fixes, check the source first: they were HOST grids (OST_Grids visible in the view) and another building's host plumbing, not the link. Pipes created by script land on the ACTIVE workset (here A-WASTE, hidden in the isometrics) - set the workset to match the connected equipment (A-WATER) in the same task. Sticky (header-cell) calc tables don't recalculate: write the result cells too.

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
- DECIDED 2026-12-22 (J25): "skip dry runs" covers renames, parameter changes and grouping only. (SET-T1, NAM-T1 were right;
  RMV-T2/T3 were deletes and right to run one.)
- Open: O102 checks in a library plot script; a revit_cs_check lint for R235.
- Files: build/lessons_2026-12-22.py; backup build/backup_2026-12-22/.

## 2026-12-23 review council test and the four builds (Jeremy: "build all, push to main"; retro/20261223-review-council-test.md)
- Q34 Test a review setup by replaying past scripts blind: 10 that failed, 10 that ran clean, rules frozen at a date before
  the failures, answer key locked first, two independent scorings. Result: script-checker 2 of 10 causes, one advisor 3,
  code seat + design seat 5, three seats 5 with one more false alarm. 10 cases from one Revit job: a lead, not proof.
- J26 High-risk Revit scripts (new piping, deletes, family placement, schedule cells, view templates) get review-code +
  review-design before the real run; writer_guard holds it until both cover the exact bytes. (GAS-T1, VNT-T1, RD-T1,
  R9-T1 landed wrong after a PASS precheck; this pair caught all four)
- J27 Hard stops in the hooks: no 4th different version of a task live, no Revit sync with an unverified write, without
  Jeremy's words (tools/stops.py). Replaces the honour system of R57/R117/R199 and O85/O100/O104. (WA17 R4-T4 ran 21
  versions; 252 of 619 successful model writes had a verify.json)
- J28 A reviewer who says a script would crash holds the run; no "minor" without the line that handles it. (R48-T1:
  three of six reviewers saw the blank-cell crash and let it run)
- O105 Persistent notice board (tools/board.py, board/): confirmed facts reach the next agent by themselves, matched to its
  script, across runs and projects. (M4-T1's debugger wrote "use ProjectElevation for Z" at 01:00; GAS-T1 ran 112 ft low at
  23:21 the same day, and the rule was already in scripting-lessons: a long file is not delivery)
- Rolled into: writer_guard, orchestrator_guard, run_stops, board_hook, bash_allowlist_guard; run_queue (adds the review
  stages), brief, revit_cs_check, lsp_lint, validate; all bridge and script agents; MARKUP_SWARM_PROMPT 4, 7, 8, 9, 13.
- Open: measure on the next runs (retro table): holds that were right, false alarms, tokens per script. The review covers
  Revit only; AutoCAD scripts were not in the test. A high-risk script is about 7 in 10 past tasks, so batch the reviews.
- Files: build/gen_agents_reviewers.py; tests tools/tests/test_stops_board.py + test_guards.py; backup build/backup_2026-12-23/.
