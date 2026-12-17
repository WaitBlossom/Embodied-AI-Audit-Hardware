#!/bin/bash
# 备份当前板子 flash（lab2 s2_esp32_usb 固件），先不启动 app（--after no_reset）
set +u
cd /home/lr/esp/esp-idf && source ./export.sh >/dev/null 2>&1
PORT=${PORT:-/dev/ttyUSB0}
OUT=/mnt/d/ClaudeCode/projects/ProLab/backup
mkdir -p "$OUT"
echo "=== flash_id ==="
esptool.py --chip esp32s3 -p "$PORT" --after no_reset flash_id 2>&1 | grep -E 'Chip|Features|Crystal|MAC|Flash|Manufacturer|Device|Detected|WARNING|error' | head -20
echo "=== read_flash 4MB ==="
esptool.py --chip esp32s3 -p "$PORT" --baud 460800 --after no_reset read_flash 0 0x400000 "$OUT/s2_esp32_usb_backup_4MB.bin" 2>&1 | tail -5
ls -la "$OUT"
md5sum "$OUT/s2_esp32_usb_backup_4MB.bin" 2>/dev/null
