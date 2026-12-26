#!/bin/bash
# D 步真执行：用实车 2m bundle 启动 lab10_11 看板（真执行，接 Nav2 与 VLM）
set +u
cd /home/lr/ProjectLab
source lab7/set_env.sh
source lab10_11/set_env_vlm.sh
export VLM_SOURCE=${VLM_SOURCE:-http://127.0.0.1:8080/snapshot}
BUNDLE=/home/lr/ProjectLab/lab10_11_交付数据/data/realcar_v1
for p in $(pgrep -f 'dashboard/web_bridge[.]py|agent_serve[.]py'); do kill -9 "$p" 2>/dev/null; done
sleep 1
bash realcar/start_dashboard.sh "$BUNDLE"
