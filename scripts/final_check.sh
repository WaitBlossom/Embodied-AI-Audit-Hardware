#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- camera topics hz ---'
timeout 5 ros2 topic hz /espRos/esp32camera 2>&1 | tail -1
timeout 6 ros2 topic hz /image_raw 2>&1 | tail -2
timeout 5 ros2 topic hz /camera_info 2>&1 | tail -1
echo '--- wifi_cam_bridge log tail ---'
tail -n 2 /tmp/wifi_cam_bridge.log 2>/dev/null | cut -c1-150
echo '--- 8080 stats ---'
curl -s --max-time 4 http://127.0.0.1:8080/stats; echo
echo '--- nav2 lifecycle ---'
for n in planner_server controller_server bt_navigator behavior_server smoother_server velocity_smoother; do
  printf '%-20s ' "$n"
  timeout 6 ros2 lifecycle get "/$n" 2>&1 | tail -1
done
echo '--- nav log recent ---'
grep -aE 'Begin navigating|Reached the goal|Goal succeeded|ERROR|out of bounds' /tmp/nav2_navigation.log | tail -4 | cut -c1-170
echo '--- agents ---'
pgrep -af 'udp4 --port 1000[12]' | cut -c1-85
