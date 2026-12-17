#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
source /home/lr/ros2_ws/install/setup.bash
export ROS_DOMAIN_ID=20
cp /home/lr/ProjectLab/lab2/bringup/config/x3pro.yaml /tmp/x3pro_usb.yaml
sed -i 's#port: /dev/robot_lidar#port: /dev/ttyUSB0#' /tmp/x3pro_usb.yaml
pkill -f 'ydlidar_ros2_driver_node' 2>/dev/null
sleep 1
setsid nohup ros2 run ydlidar_ros2_driver ydlidar_ros2_driver_node --ros-args --params-file /tmp/x3pro_usb.yaml > /tmp/ydlidar_usb.log 2>&1 < /dev/null &
sleep 2
ros2 lifecycle set /ydlidar_ros2_driver_node configure 2>&1 | tail -1
ros2 lifecycle set /ydlidar_ros2_driver_node activate 2>&1 | tail -1
sleep 2
timeout 6 ros2 topic hz /scan 2>&1 | tail -3
head -c 1500 /tmp/ydlidar_usb.log | tail -c 800
