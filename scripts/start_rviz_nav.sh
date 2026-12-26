#!/bin/bash
# 用 nav2_default_view.rviz 改一份实车导航实时视图（LaserScan 话题改 /scan_ros）并启动 rviz2
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
DIR=/home/lr/ProjectLab/realcar
sed -e 's#Value: /scan$#Value: /scan_ros#' \
    /opt/ros/humble/share/nav2_bringup/rviz/nav2_default_view.rviz > "$DIR/nav_live.rviz"
grep -n 'Value: /scan_ros' "$DIR/nav_live.rviz" | head -2
setsid nohup rviz2 -d "$DIR/nav_live.rviz" > /tmp/rviz_nav_live.log 2>&1 < /dev/null &
sleep 6
pgrep -af 'rviz2' | cut -c1-100
tail -n 3 /tmp/rviz_nav_live.log | cut -c1-160
