#!/bin/bash
set +u
export IDF_SKIP_CHECK_SUBMODULES=1
if [ ! -d ~/ProjectLab/s3_esp32_wifi/components/micro_ros_espidf_component ]; then
  mkdir -p ~/ProjectLab/s3_esp32_wifi/components
  cp -a ~/s1_esp32_idf/components/micro_ros_espidf_component ~/ProjectLab/s3_esp32_wifi/components/
  echo "component copied"
fi
C=~/ProjectLab/s3_esp32_wifi/components/micro_ros_espidf_component
# 注意顺序：toolchain -> install -> libmicroros.a，否则 make 会误判要重跑 colcon
touch "$C/esp32_toolchain.cmake"
touch "$C/micro_ros_src/install"
touch "$C/libmicroros.a"
grep -n 'BUILD_WLAN_INTERFACE' "$C/CMakeLists.txt" | head -2
grep -n 'MAX_PUBLISHERS' "$C/colcon.meta" | head -2

cd ~/ProjectLab/s3_esp32_wifi
source ~/esp/esp-idf/export.sh >/dev/null 2>&1
idf.py build > /tmp/s3_build.log 2>&1
rc=$?
echo "BUILD_EXIT=$rc"
grep -nE 'error:|Error |FAILED|Project build complete|Successfully created' /tmp/s3_build.log | tail -15
tail -n 12 /tmp/s3_build.log
ls -la ~/ProjectLab/s3_esp32_wifi/build/*.bin ~/ProjectLab/s3_esp32_wifi/build/bootloader/bootloader.bin ~/ProjectLab/s3_esp32_wifi/build/partition_table/partition-table.bin 2>/dev/null
