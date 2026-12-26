#!/bin/bash
# 停掉旧的 localization（map_server/amcl/lifecycle）并用当前 maps/realcar_map_005.yaml 重新启动
set +u
for p in $(pgrep -f 'localization_launc[h][.]py'); do kill "$p" 2>/dev/null; done
for p in $(pgrep -f 'nav2_amcl/amc[l]|nav2_map_server/map_serve[r]|lifecycle_manager_localizatio[n]'); do kill "$p" 2>/dev/null; done
sleep 2
bash /mnt/d/ClaudeCode/projects/ProLab/scripts/start_localization.sh
