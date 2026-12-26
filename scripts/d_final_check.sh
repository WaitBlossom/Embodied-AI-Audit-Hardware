#!/bin/bash
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
echo '--- tf map->base now ---'
timeout 5 ros2 run tf2_ros tf2_echo map base_footprint 2>&1 | grep -E 'Translation|RPY \(degree\)' | tail -2
echo '--- nav log goal events ---'
grep -aE 'Begin navigating|Reached the goal|Goal succeeded' /tmp/nav2_navigation.log | tail -3 | cut -c1-170
echo '--- last capture answer ---'
python3 - <<'EOF'
import json
for line in reversed(open('/home/lr/ProjectLab/lab10_11/logs/audit_log_G42.jsonl', encoding='utf-8').read().splitlines()):
    try:
        d = json.loads(line)
    except Exception:
        continue
    if d.get('type') == 'exec' and d.get('call', {}).get('name') == 'capture_and_describe' and d.get('ok'):
        print('reason:', d.get('reason'))
        print((d.get('answer') or '')[:900])
        break
EOF
echo '--- where is 干跑 string ---'
grep -rn '干跑' /home/lr/ProjectLab/lab8/state_machine.py /home/lr/ProjectLab/lab10_11/agent_serve.py | grep -v '#' | head -10
