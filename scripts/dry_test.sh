#!/bin/bash
# D 步干跑测试：通过 /agent/instruction 发送指令（等价于看板输入），观察 plan→audit→exec→report
set +u
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=20
LOG=/home/lr/ProjectLab/lab10_11/logs/agent_serve.out
send() {
  echo "=== instruction: $1 ==="
  ros2 topic pub --once /agent/instruction std_msgs/msg/String "{data: '$1'}" >/dev/null 2>&1
  sleep "${2:-8}"
  tail -n 12 "$LOG" | cut -c1-200
}
send "去充电站" 8
send "去器材架并描述看到的物体" 12
