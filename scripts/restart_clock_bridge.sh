#!/bin/bash
# 只重启 clock_bridge（时钟桥）
set +u
source /opt/ros/humble/setup.bash >/dev/null 2>&1
export ROS_DOMAIN_ID=20
for p in $(pgrep -f 'realcar/clock_bridge' | grep -v $$); do kill "$p" 2>/dev/null; done
sleep 1
setsid nohup python3 /home/lr/ProjectLab/realcar/clock_bridge.py > /tmp/clock_bridge.log 2>&1 < /dev/null &
sleep 6
echo '--- procs'
pgrep -af 'realcar/clock_bridge|realcar/tf_broadcaster' | grep -v pgrep | cut -c1-100
echo '--- clock log'
tail -n 3 /tmp/clock_bridge.log | cut -c1-160
echo '--- scan_ros'
timeout 5 ros2 topic echo /scan_ros --once --field header.stamp 2>&1 | head -3
echo '--- odom_ros'
timeout 5 ros2 topic echo /odom_ros --once --field header.stamp 2>&1 | head -3
