#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- /map info ---'
timeout 8 ros2 topic echo /map --once --no-arr --field info 2>&1 | head -12
echo '--- lifecycle loc/nav ---'
for n in map_server amcl planner_server controller_server bt_navigator velocity_smoother; do
  printf '%-18s ' "$n"
  timeout 6 ros2 lifecycle get "/$n" 2>&1 | tail -1
done
echo '--- global costmap info ---'
timeout 6 ros2 topic echo /global_costmap/costmap --once --no-arr --field info 2>&1 | grep -E 'resolution|width|height' | head -3
echo '--- nav log recent errors ---'
grep -aE 'ERROR|out of bounds|Begin navigating|Goal ' /tmp/nav2_navigation.log | grep -v 'Message Filter' | tail -5 | cut -c1-180
echo '--- dashboard procs ---'
pgrep -af 'dashboard/web_bridge[.]py|agent_serve[.]py' | cut -c1-110
