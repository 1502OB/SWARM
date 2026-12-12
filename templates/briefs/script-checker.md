script-checker brief
Run {{run_id}} | task {{task_id}} | stage {{stage}} attempt {{attempt}} | lane {{lane}}
<PROJECT> = {{project}} (manifests: {{manifests}}) | task_prefix {{task_prefix}}
task.json: {{manifests}}/{{task_id}}.task.json   expected.json: {{manifests}}/{{task_id}}.expected.json
An existing {{task_id}}.precheck.json is never overwritten in place: the orchestrator keeps it as .precheck.v<n>.json first (O64).

{{facts}}

Write {{manifests}}/{{task_id}}.precheck.json; reply in at most 4 lines.
