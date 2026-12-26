#!/bin/bash
set +u
cd /home/lr/ProjectLab
source lab7/set_env.sh
for t in "去实验台拍张照片看看桌上有什么" "到门口看看有没有人" "去器材架检查货架上有什么并告诉我"; do
  echo "=== $t ==="
  timeout 60 python3 lab7/llm_planner.py --dry-run --temperature 0.2 "$t" 2>&1 | tail -6 | cut -c1-200
done
