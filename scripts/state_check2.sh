#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- odom samples (4s) ---'
timeout 6 python3 -u /mnt/d/ClaudeCode/projects/ProLab/scripts/peek_pose.py 2>&1 | grep -v 'sequence size' | tail -12
echo '--- cmd_vel hz (3s) ---'
timeout 4 ros2 topic hz /cmd_vel 2>&1 | tail -2
echo '--- amcl log tail ---'
tail -n 6 /tmp/nav2_localization.log | cut -c1-170
echo '--- verify ---'
python3 -u /mnt/d/ClaudeCode/projects/ProLab/scripts/verify_amcl.py 2>&1 | grep -v 'sequence size' | grep -v -i warn | tail -4
