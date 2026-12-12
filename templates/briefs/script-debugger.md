script-debugger brief
Run {{run_id}} | task {{task_id}} | stage {{stage}} attempt {{attempt}} | lane {{lane}}
<PROJECT> = {{project}} (manifests: {{manifests}}) | task_prefix {{task_prefix}}
Cycle and model: from run_queue fail-cycle (see RETRY below). New version: scripts/{{task_id}}.v<n>.*; debug file per the ladder note.

{{facts}}

Reply in at most 6 lines (cause, fix, new script path, debug file).
