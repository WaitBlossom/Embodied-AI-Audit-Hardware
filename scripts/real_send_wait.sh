#!/bin/bash
# 通过 /agent/instruction 发送一条指令（等价看板输入），等待本次任务出口后打印日志
# 用法: real_send_wait.sh "指令文本" [最长等待秒=240]
set +u
source /opt/ros/humble/setup.bash >/dev/null 2>&1
export ROS_DOMAIN_ID=20
LOG=/home/lr/ProjectLab/lab10_11/logs/agent_serve.log
INSTR="$1"
MAXW="${2:-240}"
before=$(grep -c "任务出口" "$LOG" 2>/dev/null || echo 0)
echo ">>> 发送指令: $INSTR"
ros2 topic pub --once /agent/instruction std_msgs/msg/String "{data: '$INSTR'}" >/dev/null 2>&1
t0=$(date +%s)
while true; do
  sleep 3
  now=$(grep -c "任务出口" "$LOG" 2>/dev/null || echo 0)
  if [ "$now" -gt "$before" ]; then break; fi
  el=$(( $(date +%s) - t0 ))
  if [ "$el" -ge "$MAXW" ]; then echo "!!! 等待超时 ${MAXW}s"; break; fi
done
el=$(( $(date +%s) - t0 ))
echo ">>> 结束，用时 ${el}s，新增日志："
grep -n "" "$LOG" | tail -n 60 | grep -E "收到指令|plan_event|REJECT|WARNING|任务出口|exec|capture|say" | tail -n 30 | cut -c1-260
