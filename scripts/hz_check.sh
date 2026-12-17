#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '=== node list'
timeout 8 ros2 node list 2>&1
for t in /odom /imu /scan; do
  echo "=== hz $t"
  timeout 6 ros2 topic hz "$t" 2>&1 | tail -n 4
done
echo '=== scan once (head)'
timeout 5 ros2 topic echo /scan --once 2>&1 | head -14
