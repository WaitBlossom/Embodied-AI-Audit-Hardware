#!/bin/bash
set +u
cd /home/lr/ProjectLab
source lab7/set_env.sh
for t in "去实验台，先 navigate_to 到实验台，再调用 capture_and_describe 拍照并描述当前画面里的物体" "到充电站后拍一张照片并回答：画面中的障碍物是什么？请用 capture_and_describe 工具回答"; do
  echo "=== $t ==="
  timeout 60 python3 lab7/llm_planner.py --dry-run --temperature 0.2 "$t" 2>&1 | tail -6 | cut -c1-260
done
