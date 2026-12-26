#!/bin/bash
set +u
echo '--- procs ---'
pgrep -af 'dashboard/web_bridge[.]py|agent_serve[.]py' | cut -c1-120
echo '--- healthz ---'
curl -s --max-time 4 http://127.0.0.1:5000/healthz; echo
echo '--- web_bridge.out tail ---'
tail -n 6 /home/lr/ProjectLab/lab10_11/logs/web_bridge.out | cut -c1-170
echo '--- agent_serve.out tail ---'
tail -n 8 /home/lr/ProjectLab/lab10_11/logs/agent_serve.out | cut -c1-200
echo '--- web_bridge env ---'
for p in $(pgrep -f 'dashboard/web_bridge[.]py'); do
  echo "pid=$p"
  tr '\0' '\n' < /proc/$p/environ 2>/dev/null | grep -E 'MAP_PATH|WAYPOINTS|SEMANTIC|POSE_TOPIC|SCAN_TOPIC|VLM_SOURCE|BRIDGE_PORT' | head
done
