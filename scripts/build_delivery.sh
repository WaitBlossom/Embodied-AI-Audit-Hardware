#!/bin/bash
# 组装 G42 最终交付目录（供组员使用），随后在 Windows 侧压缩为 zip
set -e
W=/home/lr/ProjectLab
D=/mnt/d/ClaudeCode/projects/ProLab
OUT="$D/deliverables/G42_最终交付_20261226"
rm -rf "$OUT"
mkdir -p "$OUT"

# 1) 交付数据包（含 realcar_v1 最终 bundle）
cp -r "$W/lab10_11_交付数据" "$OUT/1_交付数据包"

# 2) 看板
mkdir -p "$OUT/2_看板"
cp "$W/lab10_11/dashboard/dashboard.html" "$W/lab10_11/dashboard/web_bridge.py" "$OUT/2_看板/"

# 3) 任务链路 lab10_11
mkdir -p "$OUT/3_任务链路_lab10_11"
cp "$W/lab10_11/agent_serve.py" "$W/lab10_11/vlm_client.py" "$W/lab10_11/run_dashboard.sh" \
   "$W/lab10_11/setup_venv.sh" "$W/lab10_11/set_env_vlm.example.sh" "$OUT/3_任务链路_lab10_11/"
cp "$W/lab9/requirements.txt" "$OUT/3_任务链路_lab10_11/" 2>/dev/null || true
cp "$W/lab10_11/chain.jsonl" "$OUT/3_任务链路_lab10_11/" 2>/dev/null || true

# 4) 实车导航
mkdir -p "$OUT/4_实车_nav/maps"
cp "$W/realcar/clock_bridge.py" "$W/realcar/tf_broadcaster.py" "$W/realcar/waypoints.yaml" \
   "$W/realcar/nav2_params_realcar.yaml" "$W/realcar/start_navigation.sh" \
   "$W/realcar/start_dashboard.sh" "$W/realcar/mission_data.py" "$W/realcar/nav_live.rviz" \
   "$W/realcar/README_NAVIGATION.md" "$OUT/4_实车_nav/"
cp "$W/realcar/maps/realcar_map_200_multiview.pgm" "$W/realcar/maps/realcar_map_200_multiview.yaml" \
   "$W/realcar/maps/realcar_map_200_precise.pgm" "$W/realcar/maps/realcar_map_200_precise.yaml" \
   "$OUT/4_实车_nav/maps/"
cp "$D/maps/realcar_map_actual_preview.png" "$D/maps/dashboard_final_screenshot.png" "$OUT/4_实车_nav/maps/"

# 5) 改动的 lab7/lab8 文件
mkdir -p "$OUT/5_改动文件_lab7_lab8"
cp "$W/lab7/tools.py" "$OUT/5_改动文件_lab7_lab8/lab7_tools.py"
cp "$W/lab8/state_machine.py" "$OUT/5_改动文件_lab7_lab8/lab8_state_machine.py"

# 6) 联调脚本
mkdir -p "$OUT/6_联调脚本_scripts"
for f in start_dash_real.sh start_dash_dry.sh real_send_wait.sh record_instr_dry_test.sh \
         start_localization_200.sh restart_navigation.sh restart_clock_bridge.sh \
         cancel_all_goals.sh cancel_nav_goals.sh topic_rates.sh diag_car_cam.sh \
         verify_amcl.py set_initial_pose.py global_match_200.py localize_scan.py overlay_pose.py \
         goal_clearance.py map_geometry.py map_components.py check_bundle_semantic.py \
         kick_agents.sh restart_demux.sh agent_watchdog.sh start_agents.sh \
         restamp_dummy.py; do
  [ -f "$D/scripts/$f" ] && cp "$D/scripts/$f" "$OUT/6_联调脚本_scripts/"
done

# 7) 证据
mkdir -p "$OUT/7_证据"
cp "$W/lab10_11/chain.jsonl" "$OUT/7_证据/" 2>/dev/null || true
cp "$W/lab10_11/logs/audit_log_G42.jsonl" "$OUT/7_证据/" 2>/dev/null || true
cp -r "$W/lab10_11/vlm_images" "$OUT/7_证据/" 2>/dev/null || true

echo '--- assembled ---'
find "$OUT" -maxdepth 2 -type d | sed "s|$OUT|.|"
du -sh "$OUT"
echo '--- secret scan ---'
grep -raIlE 'sk-[a-zA-Z0-9]{16,}' "$OUT" 2>/dev/null | head -5 || true
find "$OUT" -iname '*set_env*' -o -iname '*sdkconfig*' -o -iname '*.env' | head
echo scan_done
