#!/bin/bash
set +u
cd ~/ProjectLab
git commit -q -F - <<'EOF'
实车四电机固件+轮速闭环PID+两轮标定(196.1mm/0.2987m)；新增realcar标定/建图/地图/RViz；同步lab10_11、lab5/8/9与交付数据

- s3_esp32_wifi: 恢复四电机(对齐RacingTask/lab2)，10ms增量式PID轮速闭环(kp1.0 ki0.2 kd0.2,死区200/400ticks)，
  标注轮周长196.1mm/轮距0.2987m；M_CTR改GPIO恒高；sdkconfig密码脱敏***
- lab2/firmware: 同步PID闭环与标定常量
- realcar/: 新增 calib(标定/直行测试)、建图(clock_bridge时间戳同步/tf/slam参数/RViz/crop_map)、maps
- 其它: lab10_11新增、lab5/8/9与lab10_11_交付数据更新、.gitignore补.venv
EOF
echo "COMMIT_EXIT=$?"
git log --oneline -2
echo "== status after commit:"; git status --short | head -10
