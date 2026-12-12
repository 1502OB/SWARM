scripter-acad brief: ONE batched .lsp + expected.json for this task
Run {{run_id}} | task {{task_id}} | stage {{stage}} attempt {{attempt}} | lane {{lane}}
<PROJECT> = {{project}} (manifests: {{manifests}}) | task_prefix {{task_prefix}}
Script: scripts/{{task_id}}[.v<n>].lsp.

{{facts}}

Write {{manifests}}/{{task_id}}.expected.json; reply with the lsp_lint, lsp_collide, acad_api_check, validate and dry-run lines (A40).
