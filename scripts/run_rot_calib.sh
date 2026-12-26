#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
for args in "0.5 1.5" "0.5 3.0" "0.4 3.0"; do
  echo "=== wz/dur = $args ==="
  timeout 40 python3 -u /mnt/d/ClaudeCode/projects/ProLab/scripts/exp_rot_sign.py $args 2>&1 | grep -v 'sequence size' | grep -v -i warn | tail -5
done
