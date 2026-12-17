#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo "=== topic info"
timeout 6 ros2 topic info -v /espRos/esp32camera 2>&1 | head -40
echo "=== cam_save best_effort (20s)"
python3 ~/scripts/cam_save.py best_effort
ls -la /tmp/frame_first.jpg /tmp/frame_5.jpg 2>/dev/null
cp /tmp/frame_first.jpg /mnt/d/ClaudeCode/projects/ProLab/evidence/cam_first.jpg 2>/dev/null && echo "copied to ProLab/evidence/cam_first.jpg"
