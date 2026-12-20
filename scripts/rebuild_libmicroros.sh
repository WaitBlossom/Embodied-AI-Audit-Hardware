#!/bin/bash
# 重建 libmicroros.a（在 WSL 里运行：wsl -d Ubuntu-22.04 bash /mnt/d/.../rebuild_libmicroros.sh）
# 背景：话题频率问题——UDP MTU 512 导致 odom/scan 多分片 + 可靠流同步 ACK；
#       改 colcon.meta：UCLIENT_UDP_TRANSPORT_MTU=1400、UCLIENT_MIN_HEARTBEAT_TIME_INTERVAL=10、
#       RMW_UXRCE_STREAM_HISTORY=8，重建后拷回 ~/ProjectLab/s3_esp32_wifi 组件。
set +u
export IDF_SKIP_CHECK_SUBMODULES=1
EXT=/home/lr/s1_esp32_idf/components/micro_ros_espidf_component
DST=/home/lr/ProjectLab/s3_esp32_wifi/components/micro_ros_espidf_component
IDF=/home/lr/esp/esp-idf
source $IDF/export.sh >/dev/null 2>&1

echo "=== colcon build (log /tmp/colcon_rebuild.log)"
cd $EXT/micro_ros_src
unset AMENT_PREFIX_PATH
. ../micro_ros_dev/install/local_setup.sh
colcon build --merge-install --packages-ignore-regex=.*_cpp \
  --metas $EXT/colcon.meta \
  --cmake-args \
    "--no-warn-unused-cli" \
    -DCMAKE_POSITION_INDEPENDENT_CODE:BOOL=OFF \
    -DTHIRDPARTY=ON \
    -DBUILD_SHARED_LIBS=OFF \
    -DBUILD_TESTING=OFF \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE=$EXT/esp32_toolchain.cmake \
    -DCMAKE_VERBOSE_MAKEFILE=OFF > /tmp/colcon_rebuild.log 2>&1
rc=$?
echo "COLCON_EXIT=$rc"
tail -5 /tmp/colcon_rebuild.log
[ $rc -ne 0 ] && { echo "colcon failed"; exit 1; }

echo "=== verify config baked in"
grep -h "UCLIENT_UDP_TRANSPORT_MTU\|UCLIENT_MIN_HEARTBEAT_TIME_INTERVAL" \
  $EXT/micro_ros_src/install/include/uxr/client/config.h 2>/dev/null | head -4

echo "=== archive libmicroros.a"
cd $EXT/micro_ros_src
rm -rf libmicroros && mkdir libmicroros && cd libmicroros
for file in $(find $EXT/micro_ros_src/install/lib/ -name '*.a'); do
  folder=$(echo $file | sed -E "s/(.+)\/(.+).a/\2/")
  mkdir -p $folder; cd $folder; xtensa-esp32s3-elf-ar x $file
  for f in *; do mv $f ../$folder-$f; done
  cd ..; rm -rf $folder
done
xtensa-esp32s3-elf-ar rc -s libmicroros.a *.obj
cp libmicroros.a $EXT/
cd .. && rm -rf libmicroros
rm -rf $EXT/include && mkdir -p $EXT/include && cp -R $EXT/micro_ros_src/install/include/. $EXT/include/
ls -la --time-style=+%H:%M:%S $EXT/libmicroros.a

echo "=== copy to ProjectLab component"
cp $EXT/libmicroros.a $DST/libmicroros.a
rm -rf $DST/include && mkdir -p $DST/include && cp -R $EXT/include/. $DST/include/
cp $EXT/colcon.meta $DST/colcon.meta
touch $DST/esp32_toolchain.cmake $DST/micro_ros_src/install $DST/libmicroros.a
echo "REBUILD_DONE"
