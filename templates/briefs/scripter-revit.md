scripter-revit brief: ONE batched C# script + cleanup + expected.json for this task
Run {{run_id}} | task {{task_id}} | stage {{stage}} attempt {{attempt}} | lane {{lane}}
<PROJECT> = {{project}} (manifests: {{manifests}}) | task_prefix {{task_prefix}}
Line 1 marker: // {{task_id}} v<n>. Script: scripts/{{task_id}}[.v<n>].cs, cleanup scripts/{{task_id}}.cleanup.cs.

{{facts}}

Write {{manifests}}/{{task_id}}.expected.json; reply in at most 6 lines (paths, revit_cs_check result).
