#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
pkill -f 'rviz[2]' 2>/dev/null
sleep 1
setsid nohup rviz2 -d /home/lr/ProjectLab/realcar/slam_live_view.rviz > /tmp/rviz_live.log 2>&1 < /dev/null &
sleep 5
pgrep -af 'rviz[2]' | head -3
echo '--- log ---'
tail -n 5 /tmp/rviz_live.log | cut -c1-220
