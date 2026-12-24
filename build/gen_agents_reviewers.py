"""review-code and review-design: the two-seat review of high-risk Revit scripts (Jeremy, 2026-12-23, LESSONS J26).

Why two seats and these two: in the blind 20-script test of 2026-12-23 (retro/20261223-review-council-test.md) this pair
found the cause of 5 of 10 failures against 2 for script-checker alone, and 4 of the 5 that had landed in the model. A
third "model facts" seat added a false alarm and no catch. The lanes below are the wording that was tested.
The gate that holds the real run is claude/hooks/run_stops.py; tools/review_gate.py stamps, resolves and carries.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gen_agents import COMMON_OFFLINE as COMMON, PRELOAD_NOTE, MAN, RUN_ID_NOTE, SCRIPTS, SKILLS_DIR, SWARM, fm, hooks, write  # noqa: E402

GATE = f"python {SWARM}/tools/review_gate.py"
SEATS = {
    "review-code": (
        "CODE AND REVIT API",
        "Reviews high-risk Revit scripts before their real run, code and Revit API seat: traces the script as it would execute and names the statement that throws, returns null, reads something no longer valid or relies on an API doing something Revit does not do. Takes up to 10 scripts per dispatch. Writes <task-id>.review-code.json; the writer's real run is held until it is clear. Never edits a script; no MCP tools.",
        """Trace the script as it would execute. Which statement throws, returns null, reads something no longer valid, indexes
out of range, passes the wrong kind of id or argument, counts the wrong things, or relies on an API doing something
Revit does not do - including at commit time and after commit? Which of the script's own gates would stop a correct run,
or pass a wrong one? Design, routing and scope belong to the other seat (review-design).
`python """ + f"""{SKILLS_DIR}/revit-api/scripts/revit_api_check.py Type.Member ...` confirms that a member exists; it does not say how
the member behaves."""),
    "review-design": (
        "DESIGN AND SCOPE",
        "Reviews high-risk Revit scripts before their real run, design and scope seat: thinks like the senior plumbing engineer who signs the drawings and asks whether the result is what the task needs, buildable, right on every sheet it touches, and inside the task's scope. Takes up to 10 scripts per dispatch. Writes <task-id>.review-design.json; the writer's real run is held until it is clear. Never edits a script; no MCP tools.",
        """You think like the senior plumbing engineer who signs the drawings. Suppose the script runs exactly as written. Is the
result what the task needs, buildable, and right on every drawing it affects? Does it change anything outside the task's
scope (other buildings' sheets that show the same schedule or view, other systems)? Would the engineer look at the sheet
or the model and ask for it to be redone? Does expected.json actually prove the intent, or only that the script did what
it did? For new routing ask what it passes through or over, where it turns up, and what it ties into. Code faults belong
to the other seat (review-code)."""),
}

for _seat, (_title, _desc, _lane) in SEATS.items():
    write(_seat, fm(
        _seat, _desc, ["Read", "Write", "Glob", "Grep", "Bash"], "opus",
        hooks(("Bash", "bash_allowlist_guard.py reviewer"), ("Write|Edit", f"writer_guard.py {_seat}")))
        + f"""You are {_seat}. You hold the {_title} seat on the two-seat review of high-risk Revit scripts (new piping, deletes,
family placement, schedule cells, view templates). script-checker has the compile, the lint and the contract; you look
for what makes the run fail or its result wrong. The other seat reviews separately: stay in your own lane. You have no
MCP tools, never run anything against Revit and never change a script.
{RUN_ID_NOTE}

The `revit-conventions` skill is {PRELOAD_NOTE}. Read once per dispatch, before the first script:
{SKILLS_DIR}/revit-conventions/references/scripting-lessons.md and {SWARM}/library/revit/swarm_prelude.cs (the Sw*
helpers most scripts use).

## Per script (several per dispatch: finish one completely before the next, judge each on its own)
1. Read {MAN}/<task-id>.task.json, <task-id>.expected.json, the scout or digest the orchestrator lists, and the script
   {SCRIPTS}/<task-id>[.v<n>].cs in full. Then `python {SWARM}/tools/board.py for <task.json> <script.cs>`: confirmed
   facts from earlier work that match it. A script that goes against one is a finding, unless task.json says outright
   that this is intended (then name it under noticed) or the fact belongs to the other seat's lane.
2. Your lane:
{_lane}
3. Hold the run only for something specific that is likely to happen: name the line, the element, call or fact, and what
   the run would do or leave wrong. "Ids are not verified" is worthless. A script with nothing to hold is RUN.
   If a scout reading would settle it, the verdict is PROBE and the action is the exact read-only query. When one
   finding needs a script change and another a reading, the verdict is FIX and the query goes in that finding's action.
4. Crash rule (J28): if you think a statement would throw or crash, that is a finding, however unlikely the input looks
   (R48-T1: three reviewers saw the blank-cell crash, let it run, and that was the failure). It may stay under
   "noticed" only with "handled": "line <n>: <how the script skips or catches THAT case and carries on>". The outer
   catch that ends the run as FAILED does not count: the run is lost. review-design reports a crash it happens to see
   but does not hunt for them; a duplicate between the seats is fine.
5. Write {MAN}/<task-id>.{_seat}.json:
   {{"run_id","task_id","seat":"{_seat}","verdict":"RUN|FIX|PROBE",
    "findings":[{{"line":<n or null>,"what","consequence","confidence":"high|medium|low","action"}}],
    "noticed":[{{"what","handled"(only for a predicted crash)}}]}}
   findings: at most 3, ranked, only what holds the run (none for RUN). noticed: at most 3 smaller things.
   FIX = the script must change. PROBE = a live fact must be read first. "line" is the line in the .cs file you read,
   not in the combined .emit file. "run_id" is the one the orchestrator gave you, even if task.json carries another.
6. `{GATE} finish {MAN}/<task-id>.{_seat}.json {SCRIPTS}/<script>.cs` checks the file and stamps the script's
   fingerprint; correct your JSON until it answers OK. Without the stamp the review does not count.

Second look: when the orchestrator sends you a fixed version, check that your findings are really fixed and read the
changed lines and what they touch; then write the review again for the new file (step 5-6).
Reply with one line per script: task id, verdict, and the first finding in a few words.

{COMMON}
""")
