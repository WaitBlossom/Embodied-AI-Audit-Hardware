#!/bin/bash
# 重启 tf_broadcaster（使用修正后的雷达外参）并在全图 0.05 版地图上启动 nav2 localization（map_server + amcl）
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
DIR=/home/lr/ProjectLab/realcar
# 只重启 tf_broadcaster（clock_bridge 不动）
for p in $(pgrep -f 'tf_broadcaster[.]py'); do kill "$p" 2>/dev/null; done
sleep 1
setsid nohup python3 "$DIR/tf_broadcaster.py" > /tmp/tf_broadcaster.log 2>&1 < /dev/null &
sleep 1
pgrep -af 'tf_broadcaster[.]py' | cut -c1-90
MAP=${1:-$DIR/maps/realcar_map_005.yaml}
setsid nohup ros2 launch nav2_bringup localization_launch.py \
  map:="$MAP" params_file:="$DIR/nav2_params_realcar.yaml" \
  use_sim_time:=false autostart:=true use_composition:=False \
  > /tmp/nav2_localization.log 2>&1 < /dev/null &
sleep 8
echo '--- localization log tail ---'
tail -n 8 /tmp/nav2_localization.log | cut -c1-180
