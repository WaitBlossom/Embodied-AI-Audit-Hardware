#!/bin/bash
# save_map.sh —— 保存当前 /map 为带时间戳的 maps/realcar_map_YYYYmmdd_HHMM.*
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
cd /home/lr/ProjectLab/realcar
TS=$(date +%Y%m%d_%H%M)
OUT=/home/lr/ProjectLab/realcar/maps/realcar_map_$TS
timeout 20 ros2 run nav2_map_server map_saver_cli -f "$OUT" --ros-args -p map_topic:=/map 2>&1 | tail -3
ls -l --time-style='+%H:%M:%S' "$OUT".*
cat "$OUT.yaml"
