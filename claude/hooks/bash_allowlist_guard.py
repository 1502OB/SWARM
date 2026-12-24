"""PreToolUse guard: per-agent Bash allowlist. Usage: bash_allowlist_guard.py <profile>

doc-scout:       the pdf_intake.py helper (scan|crop|find) and ls.
response-writer: the plan-check-response-letter build_letter.py and swarm/tools/docx_check.py.
sheet-reviewer:  swarm/tools/sheet_tool.py render|zoom|text.
markup-locator:  swarm/tools/sheet_tool.py grid|check|zoom.
qaqc-checker:    swarm/tools/sheet_tool.py zoom.
swarm-validate:  swarm/validate.py (writers, verifier). snapshot-taker: tools/snapshot_backup.py.
visual-verifier: tools/visual_crop.py. script-debugger: tools/lspcheck.py, validate.py. filer: tools/file_deliverable.py.
scripter + script-debugger (2026-11-09): also acad_api_check.py --lsp (autocad-api skill) and tools/lsp_collide.py.
2026-11-11: tools/revit_cs_check.py (offline Revit C# compile) for scripter, script-debugger, script-checker, revit-writer.
acad-writer: validate.py, tools/acad_dsd.py (--sheets-file for several sheets), tools/merge_ops.py. acad-ops: merge_ops.py.
Paths are computed at runtime (hooks/paths.py: SWARM_HOME, CLAUDE_CONFIG_DIR, else under the user's home).
One command per call: no chaining, pipes, redirects or substitution. Exit code 2 blocks the call.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import CLAUDE, SWARM, path_re  # noqa: E402  (2026-11-09: no hard-coded user folder)

# A double-quoted argument may contain '&' (literal inside "..." in bash): Egnyte folder names like "Blocks_6&7"
# (LESSONS O32, 2026-11-17). Unquoted '&', and $ ` ; | < > anywhere, stay blocked.
ARG = r'("[^"$`;|<>\r\n]*"|[^\s"$`;&|<>]+)'
# claude.ai-synced skills live under a per-user folder <account id>_<skill id>: skills/synced/<ids>/<skill>/ until
# 2026-12, plugins/synced/<ids>/<skill>/skills/<skill>/ since (LESSONS O98, 24-071 PKP). Both layouts are allowed.
IDS = r"[/\\][0-9a-f-]+_[0-9a-f-]+"
PCR = ("(?:" + path_re(CLAUDE, "skills/synced") + IDS + r"[/\\]plan-check-response-letter"
       + "|" + path_re(CLAUDE, "plugins/synced") + IDS
       + r"[/\\]plan-check-response-letter[/\\]skills[/\\]plan-check-response-letter"
       + r")[/\\]scripts[/\\]build_letter\.py")


def sw(rel):
    """Regex for a file under the swarm folder, e.g. sw("tools/lsp_lint.py")."""
    return path_re(SWARM, rel)


def script(path, sub=""):
    return re.compile(rf'^python3? "?{path}"? {sub}{ARG}( {ARG})*\s*$', re.IGNORECASE)


API_CHECK = path_re(CLAUDE, "skills/autocad-api/scripts/acad_api_check.py")
# 2026-11-09 (plan 2.4, LESSONS A40/A48): scripter + script-debugger check their own .lsp (api checker, collisions);
# acad-writer writes publish DSDs and merges attempt logs; acad-ops merges attempt logs. Multi-sheet publish takes
# --sheets-file <list.txt> (or quote the path: "&" is allowed inside double quotes since 2026-11-17, LESSONS O32).
LSP_CHECKS = [script(API_CHECK), script(sw("tools/lsp_collide.py"))]
# 2026-11-11: offline compile + contract lint of Revit C# (plugin's Roslyn, RevitAPI 2025; no Revit needed).
CS_CHECK = script(sw("tools/revit_cs_check.py"))
# 2026-11-20 (LESSONS R58): scripter + script-debugger run the Revit API member checker themselves.
REVIT_API_CHECK = script(path_re(CLAUDE, "skills/revit-api/scripts/revit_api_check.py"))

# 2026-12-23 (LESSONS O105/J26): board lookup for the script agents (read-only `for`; posting goes through facts.json);
# the review seats stamp their own review.
BOARD = script(sw("tools/board.py"), r"for ")
REVIEW = script(sw("tools/review_gate.py"), r"(risk|finish) ")

PROFILES = {
    "doc-scout": [
        script(sw("tools/pdf_intake.py"), r"(scan|crop|find) "),
        re.compile(rf"^ls( {ARG})*\s*$"),
    ],
    "response-writer": [
        script(PCR),
        script(sw("tools/docx_check.py")),
    ],
    "sheet-reviewer": [script(sw("tools/sheet_tool.py"), r"(render|zoom|text) ")],
    "markup-locator": [script(sw("tools/sheet_tool.py"), r"(grid|check|zoom) ")],
    "qaqc-checker": [script(sw("tools/sheet_tool.py"), r"zoom ")],
    # swarm-upgrade 2026-11-04 (HOOK_PATCH_2026-11-04.md)
    "swarm-validate": [script(sw("validate.py"))],
    # 2026-12-11 speed pass: the verifier also generates its read-only probe from expected.json (tools/verify_probe.py)
    "verifier": [script(sw("validate.py")), script(sw("tools/verify_probe.py"))],
    "snapshot-taker": [script(sw("tools/snapshot_backup.py"))],
    "visual-verifier": [script(sw("tools/visual_crop.py"))],
    "script-debugger": [script(sw("tools/lspcheck.py")), script(sw("validate.py")),
                        script(sw("tools/lsp_lint.py")), script(sw("tools/lsp_dryrun.py"))] + LSP_CHECKS + [CS_CHECK, REVIT_API_CHECK, BOARD],
    "filer": [script(sw("tools/file_deliverable.py"))],
    # 2026-11-06: scripter checks its own AutoLISP before handing it back (lint + headless dry run on a drawing copy)
    "scripter": [script(sw("tools/lsp_lint.py")), script(sw("tools/lsp_dryrun.py")),
                 script(sw("validate.py")), script(sw("tools/verify_probe.py"))] + LSP_CHECKS + [CS_CHECK, REVIT_API_CHECK, BOARD],
    # 2026-11-11: offline gate before any Revit run; revit-writer compiles the exact file right before its dry run
    "script-checker": [CS_CHECK, script(sw("validate.py")), BOARD],
    "reviewer": [REVIEW, BOARD, REVIT_API_CHECK],
    "revit-writer": [script(sw("validate.py")), CS_CHECK],
    # 2026-11-09: writers keep validate.py; acad-writer adds the DSD writer and the attempt-log merge
    "acad-writer": [script(sw("validate.py")), script(sw("tools/acad_dsd.py")), script(sw("tools/merge_ops.py"))],
    "acad-ops": [script(sw("tools/merge_ops.py"))],
    # 2026-11-25 (swarm review, fix 5): completeness agents run their own exact-arithmetic / diff tools instead of
    # handing each run back to the orchestrator. set_assemble splice (writes the dated set) stays with the orchestrator.
    "calc-auditor": [script(sw("tools/sheet_tool.py"), r"(render|zoom|text) "), script(sw("tools/calc_check.py"))],
    "set-assembler": [script(sw("tools/sheet_tool.py"), r"(render|zoom|text) "),
                      script(sw("tools/set_assemble.py"), r"(diff|index) ")],
}
SHEET = "python .../swarm/tools/sheet_tool.py"


def block(msg):
    sys.stderr.write("BLOCKED by bash_allowlist_guard: " + msg + "\n")
    sys.exit(2)


def main():
    profile = sys.argv[1] if len(sys.argv) > 1 else ""
    if profile not in PROFILES:
        block(f"unknown profile '{profile}'")
    try:
        payload = json.load(sys.stdin)
    except Exception:
        block("could not parse hook input")
    if payload.get("tool_name") != "Bash":
        sys.exit(0)
    cmd = str((payload.get("tool_input") or {}).get("command", "")).strip()
    if any(p.match(cmd) for p in PROFILES[profile]):
        sys.exit(0)
    allowed = {
        "doc-scout": "python .../swarm/tools/pdf_intake.py scan|crop|find <args>, or ls <paths>",
        "response-writer": "python .../plan-check-response-letter/scripts/build_letter.py <json> -o <docx>, "
                           "or python .../swarm/tools/docx_check.py <docx>",
        "sheet-reviewer": f"{SHEET} render|zoom|text <args>",
        "markup-locator": f"{SHEET} grid|check|zoom <args>",
        "qaqc-checker": f"{SHEET} zoom <args>",
        "swarm-validate": "python .../swarm/validate.py <schema> <file>",
        "verifier": "python .../swarm/validate.py <schema> <file>, or python .../swarm/tools/verify_probe.py "
                    "<expected.json> --out <probe.cs> [--task-id <id>]",
        "snapshot-taker": "python .../swarm/tools/snapshot_backup.py <run-id> <file> [<file> ...]",
        "visual-verifier": "python .../swarm/tools/visual_crop.py <pdf> <page> <x0,y0,x1,y1> <task-id> [--units in]",
        "script-debugger": "python .../swarm/tools/lspcheck.py | lsp_lint.py | lsp_collide.py <file.lsp>, lsp_dryrun.py "
                           "<lsp> <dwg> <TASK>, python .../.claude/skills/autocad-api/scripts/acad_api_check.py --lsp "
                           "<file.lsp> [--with <lib.lsp>], python .../swarm/tools/revit_cs_check.py <script.cs>, or "
                           "python .../swarm/validate.py <schema> <file>",
        "filer": "python .../swarm/tools/file_deliverable.py <source> <destination folder> <new name> <project>",
        "scripter": "python .../swarm/tools/lsp_lint.py | lsp_collide.py <file.lsp>, python .../swarm/tools/lsp_dryrun.py "
                    "<script.lsp> <drawing.dwg> <TASK> [--run], python .../.claude/skills/autocad-api/scripts/"
                    "acad_api_check.py --lsp <file.lsp> [--with <lib.lsp>], python .../swarm/tools/revit_cs_check.py "
                    "<script.cs> [--json <out>], python .../swarm/tools/verify_probe.py <expected.json> --out <probe.cs>, or "
                    "python .../swarm/validate.py <schema> <file>",
        "acad-writer": "python .../swarm/validate.py <schema> <file>, python .../swarm/tools/acad_dsd.py <args> "
                       "(several sheets: --sheets-file <list.txt>; quote any path with \"&\"), or "
                       "python .../swarm/tools/merge_ops.py <args>",
        "acad-ops": "python .../swarm/tools/merge_ops.py <args>",
        "calc-auditor": f"{SHEET} render|zoom|text <args>, or python .../swarm/tools/calc_check.py <checks.json> <out.json>",
        "set-assembler": f"{SHEET} render|zoom|text <args>, or python .../swarm/tools/set_assemble.py diff|index <args>",
        "script-checker": "python .../swarm/tools/revit_cs_check.py <script.cs> [--json <out.json>] [--quiet], or "
                          "python .../swarm/validate.py <schema> <file>",
        "reviewer": "python .../swarm/tools/review_gate.py finish <review.json> <script.cs> | risk <script.cs>, python "
                    ".../swarm/tools/board.py for <task.json> <script.cs>, or python .../.claude/skills/revit-api/scripts/"
                    "revit_api_check.py <Type.Member> ...",
        "revit-writer": "python .../swarm/validate.py <schema> <file>, or python .../swarm/tools/revit_cs_check.py "
                        "<script.cs> [--quiet]",
    }.get(profile, "nothing (no help text for this profile)")
    block(f"{profile} may only run: {allowed}. One command per call, no chaining, pipes, redirects or $(). "
          "Read JSON with the Read tool.")


if __name__ == "__main__":
    main()
