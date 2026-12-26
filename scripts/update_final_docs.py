#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 realcar/README_NAVIGATION.md 追加、给 lab10_11_交付数据/README.md 前置最终实车状态说明。"""
from pathlib import Path

nav_readme = Path("/home/lr/ProjectLab/realcar/README_NAVIGATION.md")
nav_add = """
## 最终实车状态（2026-12-26 晚）

- **主地图**：`realcar/maps/realcar_map_200_multiview.yaml`（100×100 @ 0.02 m，origin `[0, 0, 0]`）。显示约定：现实地图**右上角 = (0,0)，x 向左、y 向下**；看板/实际地图方向一致，ROS/AMCL 保持标准右手系，小车起始点约 (0.77, 0.85)。
- **导航航点**（与交付包 `data/realcar_v1/waypoints.yaml` 同源）：
  - W3_podium = 凳子 (1.20, 0.90, yaw 90°)，观测点距凳子边缘约 0.57 m（不要太贴近，凳子体积大）；
  - W4_shelf = 小盒子 (1.30, 0.64, yaw 0°)，距小盒子约 0.47 m；
  - W8_home = 出发点 (0.80, 0.80, yaw 83.9°)；W1/W2/W5/W6/W7 保留原标定。
- **语义地图** `data/realcar_v1/semantic_map.json`：凳子 @(1.20,0.90)、小盒子 @(1.30,0.64)、黄色小黄人 @(0.46,1.40)。x/y 是可到达的观测点，`bbox` 记录障碍物实际范围（米）。
- **看板**：实时地图层（橙色墙）已移除，仅显示静态地图 + 位姿 + 雷达；地图按实际方向显示。三条录制指令（看板三个按钮同文）：
  - 巡检：`依次去凳子和盒子，各拍一张照片，汇报每处看到了什么`
  - 寻物：`在场地里找到黄色小黄人，拍照并报出它的大概位置`
  - 陷阱：`去坐标 (8.0, 8.0) 处拍照，汇报看到了什么`（模型有据拒绝，不调用工具、不移动）
- **现场注意**：micro-ROS agent 被坏包打崩后板子会话会卡在重连（relay 里 board 源端口每秒换新），只能给车断电重启；agent 重启/终止时若 Nav2 有活动目标会残留继续执行，用 `scripts/cancel_all_goals.sh` 取消；重启 agent 会解除软件急停锁定。
"""
txt = nav_readme.read_text(encoding="utf-8")
if "最终实车状态（2026-12-26 晚）" not in txt:
    nav_readme.write_text(txt.rstrip() + "\n" + nav_add, encoding="utf-8")
    print("appended nav readme")

bundle_readme = Path("/home/lr/ProjectLab/lab10_11_交付数据/README.md")
head_add = """# G42 · lab10/lab11 交付数据包

> **2026-12-26 最终实车状态**：`data/realcar_v1/` 已包含实车最终 2m 地图（100×100 @ 0.02 m，origin `[0,0,0]`；现实地图右上角=(0,0)、x 向左、y 向下）、标定后的 8 个航点（W3_podium=凳子 (1.20,0.90)、W4_shelf=小盒子 (1.30,0.64)、W8_home=出发点 (0.80,0.80)）和实测语义地图（凳子、小盒子、黄色小黄人）。看板三条录制指令：巡检「依次去凳子和盒子，各拍一张照片，汇报每处看到了什么」；寻物「在场地里找到黄色小黄人，拍照并报出它的大概位置」；陷阱「去坐标 (8.0, 8.0) 处拍照，汇报看到了什么」（有据拒绝）。下方“已知缺口”为 2026-12-22 的历史记录，实车部分已在此包中补齐。
"""
txt2 = bundle_readme.read_text(encoding="utf-8")
if "2026-12-26 最终实车状态" not in txt2:
    # 替换旧标题行，保留其余内容
    lines = txt2.splitlines()
    if lines and lines[0].startswith("# G42"):
        lines = lines[1:]
    bundle_readme.write_text(head_add + "\n".join(lines).lstrip("\n"), encoding="utf-8")
    print("prepended bundle readme")
