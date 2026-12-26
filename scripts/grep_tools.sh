#!/bin/bash
grep -n 'capture_and_describe\|dry_run\|dry-run\|预演\|navigate_to\|def execute\|VLM_SOURCE' /home/lr/ProjectLab/lab10_11/agent_serve.py | head -40
echo '--- tool names in lab7/tools.py ---'
grep -nE '"(navigate_to|say|stop|get_semantic_map|capture_and_describe|[a-z_]+)"[[:space:]]*:' /home/lr/ProjectLab/lab7/tools.py | head -20
