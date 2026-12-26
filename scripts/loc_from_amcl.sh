#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
cd /mnt/d/ClaudeCode/projects/ProLab/scripts
echo '--- localize_scan around current AMCL pose ---'
python3 -u localize_scan.py "$@" 2>&1 | grep -v 'sequence size' | grep -v -i warn | tail -3
echo '--- verify_amcl ---'
python3 -u verify_amcl.py 2>&1 | grep -v 'sequence size' | grep -v -i warn | tail -4
echo '--- tf map->base ---'
timeout 5 ros2 run tf2_ros tf2_echo map base_footprint 2>&1 | grep -E 'Translation|RPY \(degree\)' | tail -2
