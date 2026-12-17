#!/bin/bash
# WSL 侧 WiFi 链路：camera agent 10001 + board agent 10002 + 9999 解复用
set +u
PORTS="10001 10002" bash /mnt/d/ClaudeCode/projects/ProLab/scripts/wifi_agents_start.sh
sleep 1
for p in $(pgrep -f 'wsl_udp_demux[.]py'); do kill "$p" 2>/dev/null; done
sleep 0.5
setsid nohup python3 /mnt/d/ClaudeCode/projects/ProLab/scripts/wsl_udp_demux.py 9999 42001 42002 10001 10002 > /tmp/wsl_udp_demux.log 2>&1 < /dev/null &
sleep 1
echo "=== UDP listeners"
ss -lun | grep -E ':(9999|10001|10002)\b'
echo "=== demux log"
head -3 /tmp/wsl_udp_demux.log
