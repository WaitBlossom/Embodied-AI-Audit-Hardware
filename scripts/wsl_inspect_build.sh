#!/bin/bash
B=/home/lr/s1_esp32_idf/components/micro_ros_espidf_component/micro_ros_src
echo "--- build dirs"; ls $B/build | head -5
echo "--- rmw_microxrcedds objs newer than 20:00 / total"
find $B/build/rmw_microxrcedds -name '*.obj' -o -name '*.o' | while read f; do stat -c '%y %n' "$f"; done | sort | awk '{print $2, $4}' | head -0
find $B/build/rmw_microxrcedds \( -name '*.obj' -o -name '*.o' \) -newermt '2026-12-20 20:00' | wc -l
find $B/build/rmw_microxrcedds \( -name '*.obj' -o -name '*.o' \) | wc -l
echo "--- microxrcedds_client objs newer / total"
find $B/build/microxrcedds_client \( -name '*.obj' -o -name '*.o' \) -newermt '2026-12-20 20:00' | wc -l
find $B/build/microxrcedds_client \( -name '*.obj' -o -name '*.o' \) | wc -l
echo "--- archives"
find $B/install/lib -name 'librmw_microxrcedds*.a' -exec ls -la --time-style=+%m-%d_%H:%M {} \;
find $B/install/lib -name 'libmicroxrcedds_client*.a' -exec ls -la --time-style=+%m-%d_%H:%M {} \;
echo "--- sample rmw obj timestamps"
find $B/build/rmw_microxrcedds \( -name '*.obj' -o -name '*.o' \) -printf '%TH:%TM %f\n' | sort | head -8
echo "--- lib dir listing"
ls $B/install/lib | grep -iE 'rmw|microxrce' | head
