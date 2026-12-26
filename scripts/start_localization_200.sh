#!/bin/bash
# 用旋转裁剪的 2m×2m 地图重启 localization（map_server + amcl）
set +u
for p in $(pgrep -f 'localization_launc[h][.]py'); do kill "$p" 2>/dev/null; done
for p in $(pgrep -f 'nav2_amcl/amc[l]|nav2_map_server/map_serve[r]|lifecycle_manager_localizatio[n]'); do kill "$p" 2>/dev/null; done
sleep 2
MAP=${REALCAR_MAP:-/home/lr/ProjectLab/realcar/maps/realcar_map_200_multiview.yaml}
setsid nohup bash /home/lr/ProjectLab/realcar/start_navigation.sh "$MAP" localization > /tmp/nav2_localization.log 2>&1 < /dev/null &
sleep 8
echo '--- log tail ---'
tail -n 6 /tmp/nav2_localization.log | cut -c1-170
