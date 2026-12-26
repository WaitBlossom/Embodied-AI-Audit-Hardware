#!/bin/bash
set +u
cd /home/lr/ProjectLab
source lab7/set_env.sh
for t in "先导航到坐标(0.60, 0.35)，然后拍照描述画面中的物体" "到坐标 x=0.60 y=0.35 处，拍一张照片并描述看到的画面" "去坐标(0.60, 0.35)那里，拍照然后告诉我画面里有什么"; do
  echo "=== $t ==="
  timeout 60 python3 lab7/llm_planner.py --dry-run --temperature 0.2 "$t" 2>&1 | tail -8 | cut -c1-300
done
