#!/bin/bash
# 重启 WSL UDP demux（相机 42001→10001 / 板子 42002→10002），旧日志转存
set +u
for p in $(pgrep -f 'wsl_udp_demux[.]py'); do kill "$p" 2>/dev/null; done
sleep 1
if [ -f /tmp/wsl_udp_demux.log ]; then mv -f /tmp/wsl_udp_demux.log /tmp/wsl_udp_demux.log.$(date +%H%M); fi
setsid nohup python3 /mnt/d/ClaudeCode/projects/ProLab/scripts/wsl_udp_demux.py 9999 42001 42002 10001 10002 > /tmp/wsl_udp_demux.log 2>&1 < /dev/null &
sleep 4
pgrep -af 'wsl_udp_demux[.]py' | cut -c1-100
echo '--- log ---'
cat /tmp/wsl_udp_demux.log | head -12
echo '--- relay ---'
tail -n 2 /mnt/d/ClaudeCode/projects/ProLab/logs/udp_relay.log
