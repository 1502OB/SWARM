# swarm

Claude Code agent tree for 120 Degreez plumbing work: Revit MCP, AutoCAD MCP and Bluebeam tasks (plan check markups, QA/QC passes, revisions, sheet publishing).

## What is tracked here

- `.claude/settings.json` - Claude Code project settings and hooks
- `build/` - `gen_agents*.py` and `gen_all.py`, which generate the agent definitions
- `claude/hooks/`, `claude/skills/` - mirror of `~/.claude/hooks` and the firm skills (acad-conventions, revit-conventions, revit-api, autocad-api, plumbing-code, run-tracker), synced by `build/sync_claude.py`
- `tools/`, `tools.json` - tool wrappers and the tool registry the agents call
- `scripts/`, `validate.py` - helper scripts and the manifest validator
- `templates/`, `schemas/` - task and manifest templates
- `checklists/`, `codes/` - plan check checklists and code references
- `library/` - shared LISP and other drafting assets
- `board/tool/` - the persistent notice board: confirmed Revit / AutoCAD facts, one JSON file each (`board/model/`, facts about one model, stays local)
- `*_SWARM_PROMPT.md`, `REVISION_PLAN.md`, `LESSONS.md` - orchestrator prompts and running notes

## What is NOT tracked (see `.gitignore`)

- Project folders (`22-001_...`, `26016_...`, etc.), `inputs/`, `archive/`, `backups/`
- Run output: `logs/`, `manifests/`, `cache/`, `locks/`, `ledger/`, `snapshots/`, `retro/`
- Any PDF, PNG, DWG, RVT or XLSX

Project data stays on Egnyte. This repo is the tooling only.

## Setup on a new machine

```
git clone <repo-url> %USERPROFILE%\swarm
cd %USERPROFILE%\swarm
python build\sync_claude.py install
python build\gen_all.py
```

On this machine, install the Revit bridge health patch with `python tools/patch_revit_mcp.py --health-only`.
After the base patch, install the codeFile / live-port patch with `python tools/patch_revit_mcp.py --codefile-only`
(LESSONS R70/R72/O37; re-run both after every revit-mcp plugin update, then reconnect /mcp).
Run it again after a Revit MCP update. Use `--health-only --check` to check compatibility and
`--health-only --restore` to restore the saved bundle. Reconnect only the Revit MCP server or start a new
Claude Code session to load the change. The added `get_project_info(health=true)` request checks the active
model with a five-second budget. AutoCAD already provides request-correlated file IPC and `system health`.

Then confirm the generated agents landed in `%USERPROFILE%\.claude\agents`. plumbing-code page renders (`*.png`) are not
in the repo; re-run `claude\skills\plumbing-code\scripts\code_index.py` on the L: source PDFs if the image pages are needed.

## Keeping hooks and skills in sync

Agents regenerate from `build/` (`gen_all.py`); hooks and skills are copied files, so they need a sync step:

- Edited a hook or skill in `~/.claude`: `python build\sync_claude.py pull`, then commit and push.
- Pulled changes from GitHub: `python build\sync_claude.py install` (backs up anything it overwrites to `build\backup_claude_*`).
- `python build\sync_claude.py status` lists anything that differs. The script never deletes files.
- Run `status` before every `pull`: `pull` copies every differing file from `~/.claude`, so a stale `~/.claude` (no
  `install` after the last commit) overwrites newer repo files (2026-11-19, LESSONS O42). After a roll-in commit run
  both `gen_all.py` and `sync_claude.py install`.

## Notice board, two-seat review and hard stops (2026-12-23)

- **Notice board** (`tools/board.py`): facts one agent confirmed and another needs. It outlives runs, sessions and
  projects. A hook posts `<task>.facts.json` and debug lessons; briefs and the two script checkers print only the facts that
  match the script. `board.py check` lists model facts to re-read and facts that keep being missed (make those a lint).
- **Two-seat review** (`review-code`, `review-design`, `tools/review_gate.py`): the real run of a high-risk Revit script
  waits for both reviews of the exact bytes. Dry runs do not wait. Up to 10 scripts per reviewer; small edits `carry`.
- **Hard stops** (`claude/hooks/run_stops.py`, `tools/stops.py`): no 4th different version of a task's script live, and no
  Revit sync while a write is unverified, until Jeremy says so (`stops.py approve-version` / `approve-sync --words`).
- **Crash rule** (`tools/crash_rule.py`): a predicted crash cannot be filed as a minor note.
- State: `locks/live_versions.jsonl`, `locks/syncs.jsonl`, `locks/version_approved.txt`, `locks/sync_approved.txt` (local).

After pulling this, run `python build/sync_claude.py install` and `python build/gen_all.py`, and start a new session.

## Running the approved work queue

The markup orchestrator represents each stage as JSON, with prerequisites named by stage ID. Use the approved
task plan to include the snapshot, relevant scout and precheck, write approval, dry-run/writer, applicable plots
and reviews, and verification/save/sync. For example, these could be two stages in a larger plan.

```json
{
  "run_id": "20261120-DEMO",
  "stages": [
    {"id": "scout-P1", "task": "C22-R1-T1", "lane": "revit", "after": []},
    {"id": "script-P1", "task": "C22-R1-T1", "lane": "offline", "after": ["scout-P1"]}
  ]
}
```

From the repo root, initialize `python tools/run_queue.py "<queue.json>" init "<plan.json>"`. Keep the queue
under the project's manifests folder and resume from that file. The main session owns all queue updates.
Use `ready` to select stages, `start <stage-id>` before dispatch, and `finish <stage-id> pass|fail|uncertain`
when the stage returns. Add new stages with `add "<plan.json>"`. A failed stage can be retried after correction
and any required approval, with `retry <stage-id> --after <new-precheck-stage>` when new prerequisites apply.
An uncertain write holds the bridge lane until read-only reconciliation establishes the outcome and the
orchestrator runs `resolve <stage-id> pass|fail`.

Since 2026-11-25 the queue also does the orchestrator's mechanical steps (one command, one JSON line back):

- `start <stage>` checks the shared project pointer (`swarm/manifests/project.json`) and restores this project's
  copy from `<project_folder>/manifests/project.json` if another session overwrote it (`init` writes that copy).
- `finish <stage> pass --scout <scout.json>` merges a scout into the model index; `--invalidate <scope> ...` /
  `--invalidate-all` invalidate after a write; an `uncertain` bridge finish invalidates the whole document. Set the
  stable document ids once with `project --revit-document-id <id> [--acad-document-id <path>]`.
- `fail-cycle <task> --cause "..." [--landed yes|no|maybe] [--approved-extra "..."]` counts failures and prints the
  next step of the debug ladder (debugger c1 sonnet, debugger c2 opus + ChatGPT, then exit 4 = ask Jeremy);
  `cycles` lists every task's count.
- `tools/make_task.py derive <base task.json> --task-id <id> --operation export-sheet|publish-sheet|read-only`
  writes and validates the task.json for derived tasks.

Use lanes `revit`, `acad`, `offline`, `tracker`, and `human`. The CAD lanes each admit one active stage.
Offline stages can overlap CAD stages. Use `report` to see per-task queue wait, lane time, human and tracker
wait, and reconciliation time. With `run_id` set in the active project pointer, the timing hook also
records completed CAD MCP durations that Claude Code makes available under `logs/<run-id>.bridge/`.
The report labels these separately as `bridge_tool_s`; work outside a queue interval is counted as unassigned.

### `next`, agent types, combined writer stages, fast precheck (2026-12-11)

`python tools/run_queue.py "<queue.json>" next [--finish <stage> pass|fail|uncertain [--scout <scout.json>]
[--invalidate <scope> ...|--invalidate-all]] [--max N] [--no-briefs] [--fast-precheck]` replaces the
finish / ready / start / check_task / model_index show / brief-writing round of turns with one call. It applies the
finish exactly like `finish`, then starts every dispatchable stage (one active stage per revit/acad lane, offline
unlimited unless `--max`), with the same project-registry check as `start` (a refusal is exit 2 and changes
nothing). Writer stages (agent revit-writer / acad-writer) first run `check_task.py`'s check on their task.json:
exit 1/2/3 (or no task.json) leaves the stage ready and lists it under `blocked` with the reason; the lane then goes
to the next ready stage. Each started stage (except orchestrator/human ones) gets a brief written by `tools/brief.py`
to `<project>/manifests/briefs/<stage>.<attempt>.md` (templates in `templates/briefs/<agent>.md`; task facts only).
Output, one JSON line:

```json
{"run_id": "...", "finished": {"id": "...", "status": "pass", "index": {}},
 "started": [{"stage": "dw-T1", "task": "C22-R1-T1", "lane": "revit", "agent": "revit-writer",
              "kind": "dryrun+write", "check": "ok | warn:<...> | n/a", "brief": "<path>"}],
 "blocked": [{"stage": "...", "task": "...", "lane": "...", "agent": "...", "reason": "check_task exit 3 ..."}],
 "waiting_on": [{"stage": "...", "task": "...", "lane": "...", "status": "running|uncertain"}],
 "human": [{"stage": "...", "task": "..."}], "pending": 4}
```

Optional plan fields per stage (backward compatible): `"agent"` (the agent type to dispatch) and `"kind"`. Without
`"agent"` it is inferred from the lane and the stage-id prefix: `script-*` scripter-revit/scripter-acad (task.json
app, else the task's script extension .cs/.lsp, else the project's only app), `precheck-*` script-checker (Revit;
AutoCAD = orchestrator lint), `dryrun-*` / `dw-*` / `write-*` / `export-*` / `publish-*` revit-writer or
acad-writer, `verify-*` verifier, `visual-*` visual-verifier, `scout-*` revit-scout / acad-scout, `snapshot*`
snapshot-taker, `sync*` orchestrator, `debug-*` script-debugger; human lane = human, tracker lane = orchestrator.

Combined writer stage: `"kind": "dryrun+write"` (or a `dw-` stage id) is ONE writer agent that runs the dry run and,
only if every GO condition holds, the real write in the same session (brief line `mode: dryrun+write`). It finishes
pass/fail/uncertain like a write stage; fail-cycle and the debug ladder are unchanged. Opt-in per stage; plain
`dryrun-` / `write-` stages keep working (`mode: dryrun` / `mode: write`).

`--fast-precheck`: a ready `precheck-*` stage first tries `tools/precheck_fast.py <task.json>` (deterministic
compile + lint + gotcha gate for low-risk Revit tasks; rule in its header). A PASS writes `<task>.precheck.json` in
script-checker's exact format (plus `"checker": "precheck_fast"`), finishes the stage at once (`auto_passed`) and its
dependents start in the same call; otherwise the stage starts for script-checker with `fast_precheck` = the reason.

### Queue from the plan's task table (2026-12-14, O94)

`python tools/plan_table.py <REVISION_PLAN.md> [--out <plan.json>] [--dw] [--tasks <id,...> [--keep-deps]]
[--run-id ID] [--prefix P] [--app revit|acad] [--dry-run]` turns the planner's markdown task table into a plan.json
for `init` / `add`; `run_queue.py <q> init --from-table <REVISION_PLAN.md> [--dw]` does both in one call (the plan is
saved as `<queue>.from-table.plan.json`, the converter summary is under `"table"`). A task table has an agent column
(agent / agent chain / writer) and a depends/gate or order column; task, req, change, sheet, order/batch and
weight/effort columns are used when present. Per task: `[scout-] script- precheck- (Revit) dw-` (with `--dw`) or
`dryrun- [approve-] write-`, then `verify-` and, when the sheet column names P-sheets, `export-`/`publish-` ->
`visual-`. Jeremy sees the dry run (`approve-`, even with `--dw`) when the row deletes, is model-wide/shared-type or
mentions a dialog. Gates become human stages: `Q3` / "Q3 not vetoed" -> shared `gate-Q3`; "Jeremy OK", "pilot look",
"R3-T2 OK", chain "-> Jeremy look" -> `look-<pilot>` after the pilot's verify/visual; "Ac3 saved" -> `save-<task>`
(acad-ops); anything it cannot read -> `hold-<task>` listed under `unresolved`. Task and gate dependencies wait at
the dry-run stage, so scripts are written ahead; calc dependencies (`R5-C1`, chain precursors like `C3 -> scripter`)
wait at the script. Rows without a task id or a writer are listed under `skipped` with their line. Exit 1 = plan
written but something is skipped or unresolved: read the summary before `next`. Snapshot, sync and plot stages are
still added with `add`. Row-level text applies to every task of a multi-task row (T4/T5/T6 all split if it deletes).

The scoped model cache uses the stable document identity and run ID. An entry covers only its named scope.
Use `python tools/model_index.py show|merge|invalidate …` from the orchestrator as documented in the
markup prompt. A fresh scout is required for missing or invalidated target evidence. The writer's live
preflight and dry run still run before the edit.

For QA/QC, run `python tools/sheet_tool.py prep "<src>" "<renders>" "<text>"` after collecting one PDF per sheet.
For a new review round, add `--reuse-from "<prior-run>"`. The batch checks the source content and render settings
before reusing complete outputs. Add `--workers 2` to lower parallel processing on a machine with less memory.
