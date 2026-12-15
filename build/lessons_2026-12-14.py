"""One-off: roll in the 25-021 Morning Vista WA17 retro on 2026-12-14 (Jeremy: "Roll in wa17").

Source: retro/20261211-WA17.md. New: R203-R207, O91-O96, A74 (the retro's A71/A72 were renumbered: A71-A73 exist).
Tools (built alongside): O94 tools/plan_table.py + run_queue init --from-table, O95 prelude ids_file side file,
O96 precheck_fast.py --task-id (latest version).
Idempotent: insertions skip when their first line is present. Text inserted into gen_agents*.py lands inside
f-strings: no braces, no backslashes.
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
P67 = "build/gen_agents_p67.py"
UP = "build/gen_agents_upgrade.py"
ACS = "claude/skills/acad-conventions/references/scripting-lessons.md"
SL = "claude/skills/revit-conventions/references/scripting-lessons.md"
MK = "MARKUP_SWARM_PROMPT.md"
LS = "LESSONS.md"

# ============================================================ revit-scout
insert(G, "    Report only; never fix.\n", """\
- 2026-12-14 (25-021 WA17; LESSONS R203/R206):
  * Copy-and-splice tasks (new meter, stub, header tee; R203): per planned connection the target pipe (id, size,
    system), the free port's direction, the margins to the pipe ends and the clearance to other elements. A
    connection no pipe takes is reported as a plan-time question (WA17 R4-T2 reached v17, R4-T4 v21 on live tests).
  * Table-row / legend-row tasks (R206): the schedule's minimum row height, the target row index (as printed), the
    viewport outline vs the schedule extents, and whether the legend row belongs to a schedule an earlier task commits.
""")

# ============================================================ acad-scout
insert(G, "  DWG; report copies of the value in blocks that are never inserted / never plotted as a separate list.\n", """\
- 2026-12-14 (WA17; LESSONS O92): for every task that writes a DWG record the pre-run baseline: total entity count
  (model + paper space), layer count and DBMOD, so the planner can put them in expected.json ("nothing else changed"
  is checked against these numbers; WA17 R10-T1/R11-T4 ended null "needs a baseline count").
""")

# ============================================================ scripter-revit
insert(G, "         the count in the dry run, never an \"expected failure\" call to learn it.\n", """\
       * 2026-12-14 (25-021 WA17, LESSONS R203/R205-R207/O95):
         Splices (R203): the dry run checks every connection against the scout's connection probe and stops NO_GO
         naming the connection when no pipe takes it; never iterate tee points live version after version.
         Broken-ref tags (R205): when re-creating tags whose host reference is broken, measure the new head against
         the HOST; the old tag's head is expected to be far away (R13-T3 failed 'head moved' by design).
         Rows (R206): a legend row in a schedule an earlier task commits is a second task, not a wait inside one
         script; respect the scout's minimum row height. Clouds (R207): a new cloud overlapping an existing cloud of
         the same revision is merged in the script (delete old + create merged, listed non-restorable), not left to
         HAND; a warning count that rises is read by description in the same task.
         Prelude scripts (O95): full id/cleanup lists go to the prelude's ids_file (the return is capped near 2.3 KB);
         never rely on the return for cleanup ids or exact numbers.
""")

# ============================================================ scripter-acad
insert(G, "       expected.json lists each unplotted copy as \"left alone\" (id, value, reason).\n", """\
     2026-12-14 (25-021 WA17, LESSONS R204/A74/O91/O92):
     - Cloud direction (R204): a vertex list built with cons is reversed before the shoelace sign is read; CHECK
       takes the sign from the raw group-10 order.
     - End state changed mid-task (A74): when the coordinator changes the intended value, regenerate expected.json AND
       the CHECK from the same source and bump the version; never leave a CHECK testing the old layout (R5-T4).
     - Paths and baselines (O91/O92): state-file paths in expected.json are built from THIS task id; expected.json
       carries the scout's pre-run entity count, layer count and DBMOD for "nothing else changed".
""")

# ============================================================ revit-writer
insert(G, "  * EXP-* / visual export tasks come to you, never to revit-scout (the read-only guard blocks Document.Export).\n", """\
- 2026-12-14 (WA17; LESSONS O93/O95): an export whose byte size equals the previous export of the same sheet after a
  change is stale: re-export once to a new name, report both sizes and say "compare page images" (R4-T6). Prelude
  scripts print `ids_file: <path>`: copy created/deleted ids and cleanup params into write.json/write.log.md from that
  file, never from the capped return.
""")

# ============================================================ verifier
insert(G, "- Your reply: the status (PASS / PASS_API_ONLY / FAIL) and the list of failed item ids. Nothing else.\n", """\
- 2026-12-14 (WA17; LESSONS R204/A74/O91/O95): AutoCAD cloud direction comes from the raw group-10 vertex order
  (never from a list you built with cons, R204). An expected.json that no longer matches the coordinator's intended
  end state is reported "stale expected.json" and not verified (A74). Visual items that need a zoom go to the
  visual-verifier stage (null "visual"), never a guess from get_screenshot (O91). Ids to check come from the
  writer's ids_file when the write log names one (O95).
""", before=True)

# ============================================================ revision-planner
insert(P67, "  * Narratives/letters are the LAST task, reading every value from verified manifests (O86).\n", """\
- 2026-12-14 (25-021 WA17; LESSONS R203/R206/O91/O92/O94):
  * Copy-and-splice tasks get a scout connection probe first (R203); a connection with no taker is an Open question.
  * Table/legend-row tasks: the scout's row-height floor and row index are in the task; a legend row in a schedule an
    earlier task commits is its own task (R206).
  * AutoCAD cloud/tag tasks get a visual stage (visual-verifier on an exported view) in the chain, not a verifier VIS
    item; every AutoCAD write task's expected.json carries the scout's entity/layer/DBMOD baseline (O91/O92).
  * Write the task table so tools/plan_table.py turns it into the run queue (task id, depends on, gate, sheets
    columns; README queue section); the orchestrator runs `run_queue.py <q> init --from-table` (O94).
""")

# ============================================================ skills: scripting lessons
append(SL, """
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
""")
append(ACS, """
## Morning Vista WA17 (2026-12-14 roll-in; swarm/LESSONS.md R204, A74, O91, O92; retro/20261211-WA17.md)
- Cloud direction (R204): reverse a cons-built vertex list before the shoelace sign; verify from raw group-10 order
  (the WA17 verifier flipped a sign this way).
- Intended end state changed mid-task (A74): regenerate expected.json and CHECK together and bump the version
  (R5-T4 CHECK failed on the old 2in size the coordinator had changed to 2-1/2in).
- Cloud/tag tasks get a zoom-capable visual stage in the chain (O91); expected.json state paths come from the task id.
- Every DWG write task's expected.json carries pre-run entity count, layer count and DBMOD (O92).
""")

# ============================================================ orchestrator prompt (section 13)
insert(MK, "- Combined multi-building sets bookmark with tools/bookmark_multi.py <in> <out> <sheets.json> <prefix,prefix>.\n", """\
- WA17 (2026-12-14; R203/R206/O91-O96/A74): copy-and-splice and table-row tasks get their scout probes BEFORE the
  scripter (R203/R206); AutoCAD cloud/tag tasks get a visual stage (O91) and expected.json baselines (O92). A stale
  export (same bytes after a change) is re-exported (O93). Turn a REVISION_PLAN table into the queue with
  `run_queue.py <q> init --from-table <REVISION_PLAN.md> [--dw]` (O94) instead of running a hand chain; re-versioned
  tasks precheck with `precheck_fast.py --task-id <id>` (latest version, O96; a task with a write log or debug
  history still goes to script-checker); writers read the prelude ids_file (O95).
  When the coordinator changes an intended value mid-task, expected.json and CHECK are regenerated together (A74).
""")

# ============================================================ LESSONS
append(LS, """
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
""")

print("changed:", sorted(set(changed)))
