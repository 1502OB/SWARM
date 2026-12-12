revit-writer brief (task facts only; your agent definition carries the procedure)
Run {{run_id}} | task {{task_id}} | stage {{stage}} attempt {{attempt}} | lane {{lane}}
<PROJECT> = {{project}} (manifests: {{manifests}}) | task_prefix {{task_prefix}}
mode: {{mode}}
{{mode_rule}}
Script by path only: revit_cs_check.py --reuse-precheck {{manifests}}/{{task_id}}.precheck.json --task-id {{task_id}} --emit-file.

{{facts}}

Log to {{manifests}}/{{task_id}}.write.json and .write.log.md; reply in at most 6 lines (status, COUNTS, post_warnings).
