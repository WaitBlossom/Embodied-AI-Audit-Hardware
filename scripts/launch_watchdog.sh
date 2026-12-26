#!/bin/bash
# 启动（若未运行）agent 看门狗
if pgrep -f 'agent_watchdog\.sh' >/dev/null; then
  echo "watchdog already running"
else
  setsid nohup bash /mnt/d/ClaudeCode/projects/ProLab/scripts/agent_watchdog.sh > /tmp/agent_watchdog.log 2>&1 < /dev/null &
  sleep 1
  echo "watchdog started"
fi
sleep 3
pgrep -af 'agent_watchdog\.sh' | cut -c1-100
echo '--- watchdog log ---'
cat /tmp/agent_watchdog.log 2>/dev/null
echo '--- agents ---'
pgrep -af 'micro_ros_ag[e]nt' | cut -c1-95
