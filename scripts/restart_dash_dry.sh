#!/bin/bash
# 清掉旧看板进程后重新起干跑看板
set +u
for p in $(pgrep -f 'dashboard/web_bridge[.]py|agent_serve[.]py'); do kill -9 "$p" 2>/dev/null; done
sleep 1
bash /mnt/d/ClaudeCode/projects/ProLab/scripts/start_dash_dry.sh
