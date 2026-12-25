#!/bin/bash
# build_lab2_fw.sh — 编译 s2_esp32_usb（lab2 固件，v6 PID 闭环版），只编不烧
set +u
export IDF_SKIP_CHECK_SUBMODULES=1
export IDF_TOOLS_PATH=/home/lr/.espressif
cd /home/lr/esp/esp-idf && source ./export.sh >/dev/null 2>&1
cd /home/lr/s2_esp32_usb
idf.py build > /tmp/s2_build.log 2>&1
rc=$?
echo "BUILD_EXIT=$rc"
grep -nE 'error:|Error |FAILED|Project build complete|Successfully created' /tmp/s2_build.log | tail -15
tail -n 8 /tmp/s2_build.log
ls -la /home/lr/s2_esp32_usb/build/*.bin 2>/dev/null
