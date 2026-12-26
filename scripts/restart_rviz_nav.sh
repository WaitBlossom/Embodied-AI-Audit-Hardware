#!/bin/bash
# 重启 nav_live.rviz（含相机显示）
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
for p in $(pgrep -f 'rviz2 -d /home/lr/ProjectLab/realcar/nav_live[.]rviz'); do kill "$p" 2>/dev/null; done
sleep 1
setsid nohup rviz2 -d /home/lr/ProjectLab/realcar/nav_live.rviz > /tmp/rviz_nav_live.log 2>&1 < /dev/null &
sleep 6
pgrep -af 'rviz2' | cut -c1-90
tail -n 4 /tmp/rviz_nav_live.log | cut -c1-150
