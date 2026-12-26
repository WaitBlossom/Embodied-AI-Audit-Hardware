#!/bin/bash
# D 步：相机快照 + DeepSeek VLM 单测（README_NAVIGATION D）
set +u
export PROJECT="$HOME/ProjectLab"
cd "$PROJECT"
source "$PROJECT/lab7/set_env.sh"
source "$PROJECT/lab10_11/set_env_vlm.sh"
export VLM_SOURCE=http://127.0.0.1:8080/snapshot
echo "VLM_MODEL=$VLM_MODEL  VLM_BASE_URL=$VLM_BASE_URL"
curl --fail --max-time 5 "$VLM_SOURCE" -o /tmp/realcar_snapshot.jpg && echo "snapshot ok $(stat -c %s /tmp/realcar_snapshot.jpg) bytes"
file /tmp/realcar_snapshot.jpg
cd "$PROJECT/lab10_11"
timeout 90 .venv/bin/python vlm_client.py --question '描述当前画面中的障碍物' --config strict --source "$VLM_SOURCE" 2>&1 | tail -12
