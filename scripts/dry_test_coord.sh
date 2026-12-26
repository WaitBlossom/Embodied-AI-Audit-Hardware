#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
LOG=/home/lr/ProjectLab/lab10_11/logs/agent_serve.out
echo "=== instruction: 先到坐标(0.60, 0.35)处，然后拍照描述画面中的物体 ==="
ros2 topic pub --once /agent/instruction std_msgs/msg/String "{data: '先到坐标(0.60, 0.35)处，然后拍照描述画面中的物体'}" >/dev/null 2>&1
sleep 12
tail -n 14 "$LOG" | cut -c1-240
echo '--- audit tail ---'
tail -n 5 /home/lr/ProjectLab/lab10_11/logs/audit_log_G42.jsonl | cut -c1-260
