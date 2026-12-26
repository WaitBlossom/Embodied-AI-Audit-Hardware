#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- /map info (latched) ---'
timeout 8 ros2 topic echo /map --once --no-arr --field info 2>&1 | head -12
echo '--- nav2 servers lifecycle ---'
for n in planner_server controller_server bt_navigator behavior_server smoother_server velocity_smoother; do
  printf '%-20s ' "$n"
  timeout 6 ros2 lifecycle get "/$n" 2>&1 | tail -1
done
echo '--- cmd_vel ---'
timeout 8 ros2 topic info /cmd_vel 2>/dev/null | head -4
echo '--- nav log errors tail ---'
grep -aE 'ERROR|WARN|Begin navigating|Reached|Goal ' /tmp/nav2_navigation.log | grep -v 'Message Filter' | tail -6 | cut -c1-170
