#!/bin/bash
source /opt/ros/humble/setup.bash >/dev/null 2>&1
export ROS_DOMAIN_ID=20
for t in /scan /odom /imu /espRos/esp32camera /scan_ros /odom_ros; do
  echo "--- $t"
  timeout 4 ros2 topic hz "$t" --window 10 2>&1 | grep -m1 'average rate' || echo "(no data)"
done
echo '--- pub info /scan'
ros2 topic info /scan 2>/dev/null | head -4
echo '--- clock_bridge log head/tail'
head -3 /tmp/clock_bridge.log 2>/dev/null | cut -c1-150
ls -la /tmp/clock_bridge.log
ps -o pid,pcpu,etime,cmd -p $(pgrep -f 'realcar/clock_bridge.py' | head -1) 2>/dev/null | cut -c1-100
