#!/bin/bash
source /opt/ros/humble/setup.bash >/dev/null 2>&1
export ROS_DOMAIN_ID=20
echo '--- odom move'
cd /home/lr/ProjectLab/lab10_11
.venv/bin/python /mnt/d/ClaudeCode/projects/ProLab/scripts/peek_pose.py 2>&1 | grep odom
echo '--- nav log tail'
tail -n 6 /tmp/nav2_navigation.log | cut -c1-170
echo '--- camera topic'
timeout 4 ros2 topic hz /espRos/esp32camera --window 10 2>&1 | grep -m1 'average rate' || echo '(no data)'
timeout 4 ros2 topic hz /image_raw --window 10 2>&1 | grep -m1 'average rate' || echo '(no data /image_raw)'
echo '--- snapshot twice'
curl -s -m 6 -o /tmp/s1.jpg -w 's1 http=%{http_code} bytes=%{size_download}\n' http://127.0.0.1:8080/snapshot
sleep 2
curl -s -m 6 -o /tmp/s2.jpg -w 's2 http=%{http_code} bytes=%{size_download}\n' http://127.0.0.1:8080/snapshot
md5sum /tmp/s1.jpg /tmp/s2.jpg
echo '--- cam procs'
pgrep -af 'cam_mjpeg|10001' | grep -v pgrep | cut -c1-110
tail -n 3 /tmp/agent_10001.log | cut -c1-150
echo '--- relay'
tail -n 3 /mnt/d/ClaudeCode/projects/ProLab/logs/udp_relay.log
