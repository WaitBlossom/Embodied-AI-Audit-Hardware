#!/bin/bash
# 重启 Nav2 navigation 栈（保留 localization: map_server + amcl）
set +u
for p in $(pgrep -f 'navigation_launc[h][.]py'); do kill "$p" 2>/dev/null; done
for p in $(pgrep -f 'nav2_planner/planner_serve[r]|nav2_controller/controller_serve[r]|nav2_bt_navigator/bt_navigato[r]|nav2_behaviors/behavior_serve[r]|nav2_smoother/smoother_serve[r]|nav2_velocity_smoother/velocity_smoothe[r]|nav2_waypoint_follower/waypoint_followe[r]|lifecycle_manager_navigatio[n]'); do kill "$p" 2>/dev/null; done
sleep 2
MAP=${REALCAR_MAP:-/home/lr/ProjectLab/realcar/maps/realcar_map_200_multiview.yaml}
setsid nohup bash /home/lr/ProjectLab/realcar/start_navigation.sh "$MAP" navigation > /tmp/nav2_navigation.log 2>&1 < /dev/null &
sleep 9
tail -n 4 /tmp/nav2_navigation.log | cut -c1-170
