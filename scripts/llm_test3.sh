#!/bin/bash
set +u
cd /home/lr/ProjectLab
source lab7/set_env.sh
for m in deepseek-chat deepseek-reasoner; do
  echo "=== model=$m ==="
  LLM_MODEL=$m timeout 90 python3 lab7/llm_planner.py --dry-run --temperature 0.2 "去实验台拍张照片看看有什么" 2>&1 | tail -5 | cut -c1-240
done
