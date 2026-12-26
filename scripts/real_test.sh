#!/bin/bash
# D 步真执行测试：发送「先到坐标(0.60, 0.35)处，然后拍照描述画面中的物体」并等待任务结束
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
LOG=/home/lr/ProjectLab/lab10_11/logs/agent_serve.out
INSTR="先到坐标(0.60, 0.35)处，然后拍照描述画面中的物体"
before=$(wc -l < "$LOG")
echo "=== instruction: $INSTR ==="
ros2 topic pub --once /agent/instruction std_msgs/msg/String "{data: '$INSTR'}" >/dev/null 2>&1
for i in $(seq 1 30); do
  sleep 5
  if tail -n +$((before + 1)) "$LOG" | grep -q '任务出口'; then break; fi
  echo "[$((i*5))s] $(tail -n 1 "$LOG" | cut -c1-150)"
done
echo '=== agent_serve.out (new lines) ==='
tail -n +$((before + 1)) "$LOG" | cut -c1-260
echo '=== audit tail ==='
tail -n 10 /home/lr/ProjectLab/lab10_11/logs/audit_log_G42.jsonl | cut -c1-300
echo '=== chain tail ==='
tail -n 5 /home/lr/ProjectLab/lab10_11/chain.jsonl | cut -c1-260
