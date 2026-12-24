{{agent}} brief: review one high-risk Revit script before its real run
Run {{run_id}} | task {{task_id}} | stage {{stage}} attempt {{attempt}} | lane {{lane}}
<PROJECT> = {{project}} (manifests: {{manifests}}) | task_prefix {{task_prefix}}
task.json: {{manifests}}/{{task_id}}.task.json   expected.json: {{manifests}}/{{task_id}}.expected.json

{{facts}}

Write {{manifests}}/{{task_id}}.{{agent}}.json, then run review_gate.py finish on it; reply in at most 3 lines.
