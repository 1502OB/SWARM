# swarm prelude for Revit bridge scripts

`swarm_prelude.cs` holds the boilerplate almost every writer script repeated: parameter parsing, result/log files,
the capped return, failure and dialog capture, and the dry-run harness. It is not a script on its own;
`tools/revit_cs_check.py` puts it into scripts that ask for it. Every name it defines starts with `sw` (values) or `Sw`
(functions), so it cannot collide with script names.

## Opting in
Put this line among the header comments, within the first 15 lines:

    // @prelude swarm

The checker inserts the prelude right after the script's leading comment block (the run of `//` and blank lines at
the top), so line 1 stays the `// <task-id> v<n>` marker the writer passes as expectMarker. Scripts without the line
are compiled, linted, hashed and emitted exactly as before.

Minimal shape (transactionMode "none"):

    // T-1 v1
    // what it does; transactionMode "none"; parameters: [0] "dryrun"|"write", [1] request id, [2] flags
    // @prelude swarm
    try
    {
        string g = SwInit("T-1", @"C:\Users\Jeremy\swarm\<project>\manifests\"); if (g != null) return g;
        g = SwDocGuard("PLMB-24220-VILLAGE"); if (g != null) return g;
        SwDialogsOn();                      // only when the change can raise a dialog
        SwStage("plan");  ... read, build the plan, return SwNoGo("...") on a precondition ...
        var r = SwTx("T-1", () => { /* change */ return null; }, () => /* measure */ null, () => /* re-read */ null);
        if (r.State == "GO") return SwResult("DRYRUN GO T-1: would_edit=" + n, n, 0, 0);
        if (r.State != "DONE") return SwResult(r.State + " T-1: " + r.Why, 0, 0, 1);
        return SwResult("WRITE DONE T-1", n, 0, 0);
    }
    catch (Exception ex) { return SwFailEx(ex); }
    finally { SwRelease(); }

## Helpers (one line each; the full list is also in the prelude's header comment)
- `swMode`, `swDry`, `swReq`, `swFlags`: parameters[0] ("dryrun" default; "write" or "run" are real runs, anything else is dry), dry flag, parameters[1] ("-" default), parameters[2] lower-case.
- `SwArg(i)`, `SwFlag(name)`, `SwFlagValue(name)`: parameters[i] trimmed; flag token present (e.g. `allowwarn`); value of `name=value`.
- `SwInit(task, dir, extraModes...)`: sets `swTask` and `swOutBase = <dir>\<task>.<mode>.<req>`; returns a FAILED return for an unknown mode, else null.
- `SwDocGuard(parts...)`: NO_GO return unless document.Title contains every part (case-insensitive).
- `SwStage(name)`: sets `swStage` (named in FAILED returns) and writes a progress line.
- `SwNorm`, `SwCut`, `SwJ`, `SwQ`, `SwIds`: normalise for name matching; cap text; JSON-escape; quoted JSON string; `[1,2,3]` from ElementIds or numbers.
- `SwProgress`, `SwLog`, `SwDetail`, `SwCleanup`: .progress.txt line; .log.txt line; capped return detail (full in .ids.txt); cleanup_params token (full in .ids.txt).
- `SwIdList(kind, ids)`: records a full id list, e.g. `SwIdList("created", newIds)`, `"changed"`, `"deleted"`; written only to `.ids.txt` as `<kind> n=<count> [1,2,3]` (never capped).
- `SwWriteOut(suffix, text)`: writes `<outBase><suffix>`, e.g. `.restore.json`.
- `SwBorrowed(ids)`: ids OwnedByOtherUser (R42).
- `SwFailuresOn/Off`: FailuresProcessing capture into `swFailErr`, `swFailWarn`, `swFailTxt`; errors roll back.
- `SwDialogsOn(autoOk...)/SwDialogsOff`: DialogBoxShowing capture; tokens matching the dialog id or message get OverrideResult(1) (e.g. `"Dialog_Revit_PasteSimilarSymbolsPaste"`, R135), others are cancelled and listed in `swDlgUnknown`.
- `SwTx(name, act, measure, reread)`: own-Transaction pattern (R99): act, Regenerate, measure; dry run or a problem -> RollBack (status checked) + reread; write -> Commit. For view/sheet/layout changes.
- `SwGroup(name, act, measure, reread)`: TransactionGroup pattern (R47/R134): act, Commit (must be `Committed failureTotal=0`; warnings need flag `allowwarn`), measure; dry run -> group RollBack + reread; write -> Assimilate. Geometry, pipes and deletes only (R86); the lint warns `L5-dryrun-group`.
  Both return `(State, Why)`: `GO`, `DONE`, `NO_GO`, `ROLLED_BACK`, `ROLLBACK_FAILED` or `FAILED`; `swTxLine` holds `commit: <status> failureTotal=<n> err= warn= rollback=<status>`. act/measure/reread return null or "" when fine, else the problem text. Both need transactionMode "none".
- `SwResult(head, done, skipped, failed, detail)`: the return, at most 2300 characters:
  1. `done=<n> skipped=<n> failed=<n> req=<req> <task> <DRYRUN|WRITE|RUN>`
  2. the head (`DRYRUN GO ...`, `NO_GO ...`, `WRITE DONE ...`, `ROLLED_BACK ...`)
  3. `dlg auto_ok=<n> unknown=<n> ids=[...] | commit: ... | failures err=<n> warn=<n> (...)`
  4. `cleanup_params: ...` (only when SwCleanup was called; capped at 400 characters)
  5. `ids_file: <absolute path>` (only when SwInit got a folder; `ids_file: none (<error>)` if the write failed)
  6. capped detail, then a last line repeating `done=<n> skipped=<n> failed=<n>`.
  It first writes `<outBase>.ids.txt` (O95, uncapped), then `<outBase>.result.txt` (the script owns that file, O67/R126) and `<outBase>.log.txt` (full detail, cleanup list, failures, log). A head starting `DRYRUN GO` or `GO` becomes `NO_GO` (done=0, failed>=1) when an unknown dialog, a failure error or an un-allowed warning was captured (R134).
- `SwNoGo(why, failed)`, `SwFail(msg)`, `SwFailEx(ex)`: `NO_GO <task>: why` and `FAILED <task> @<stage>: msg` returns.
- `SwRelease()`: unsubscribes both handlers and rolls back an open harness transaction. SwResult calls it; also call it in `finally`.

## The ids file (O95, 2026-12-14)
The return is capped at 2300 characters, and in WA17 that cut cleanup_params and per-id lists in nearly every write log
and mangled capped numbers. So SwResult also writes `<dir>\<task>.<mode>.<req>.ids.txt` (same base as .result.txt,
.log.txt and .progress.txt; e.g. `MVL-WA17R4-T4.write.R4T4-RUN-1.ids.txt`) and prints its absolute path as
`ids_file: <path>`. Writers, cleanup scripts and verifiers read cleanup params, id lists and detail from that file,
never from the capped return. Layout (plain text, one section per header):

    req=<req> task=<task> mode=<DRYRUN|WRITE|RUN> utc=<iso>
    done=<n> skipped=<n> failed=<n>
    head: <full head>
    ---- cleanup_params (<n>)
    <token>,<token>,...
    ---- ids (<n> lists)
    created n=3 [101,102,103]
    ---- detail
    <SwResult detail argument, then each SwDetail line, one per line>
    ---- failures (<n>)
    <captured failure lines>
    ---- end

Only scripts that called SwInit with a folder write it (the write / dry-run prelude, as for the other files); read-only
scouts cannot use the prelude. A dry run writes its own `.dryrun.<req>.ids.txt`, so it never overwrites the write's file.

## Changing the prelude
Any edit of `swarm_prelude.cs` changes the combined sha256 of every prelude script, so every existing precheck PASS
for a prelude script stops being reused: re-precheck (script-checker or `tools/precheck_fast.py --task-id <id>`) before
the next run. v2 (2026-12-14, O95) added the ids file.

## Checker behaviour (tools/revit_cs_check.py)
- Compile uses the combined text. Errors report the script line; an error inside the prelude has `line` 0, `prelude_line` N and says "prelude line N". `live_line` is the line the bridge prints for the combined file.
- The contract lint runs on the script text and counts prelude calls: SwResult/SwNoGo/SwFail/SwFailEx satisfy L6, SwDocGuard satisfies L7, swDry/swMode/SwTx/SwGroup satisfy L4, SwTx/SwGroup count as an own Transaction (L1 infers "none", L2 fires in "auto", L3 is satisfied). New rules: P0-prelude (unknown name or unreadable file), P1-prelude-init (SwInit never called), P2-prelude-content (the prelude itself breaks the deny/UI/IO rules).
- The sha256 of a prelude script, in evidence rows, precheck rows and reuse, is the sha256 of the combined text. Changing the prelude changes it, so an old PASS is not reused and needs a new precheck. Evidence rows also carry `prelude` {name, path, sha256, source_sha256, insert_after_line, emit}.
- `--reuse-precheck ... --emit-file` writes the combined text to `<script dir>/.emit/<script file name>` (atomically, never over the source) and prints `codeFile` = that path, `sha256` = its sha (equal to the precheck sha), `expectMarker` = line 1, plus `source`, `prelude`, `prelude_sha256`. `--emit-code` prints the combined text.
- The read-only guard used by scouts and the verifier blocks Transaction, UIApplication and File calls, so read-only scout scripts cannot use this prelude.

Demo: `examples/prelude-demo.cs` is scripts/VPP-ROUTE-T1.cs on the prelude (29,483 -> 20,484 bytes; compiles and lints clean, not run live).
