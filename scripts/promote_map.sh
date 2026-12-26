#!/bin/bash
# 把 20261226_1703 这张图设为主地图（备份旧的 realcar_map），并重建干净地图
set -e
cd /home/lr/ProjectLab/realcar/maps
# 1) 备份旧主地图
if [ -f realcar_map.pgm ]; then
  cp -f realcar_map.pgm realcar_map_20261225_2029.pgm
  cp -f realcar_map.yaml realcar_map_20261225_2029.yaml
  sed -i 's/^image: .*/image: realcar_map_20261225_2029.pgm/' realcar_map_20261225_2029.yaml
  echo "old main map backed up to realcar_map_20261225_2029.*"
fi
# 2) 新图设为主地图
cp -f realcar_map_20261226_1703.pgm realcar_map.pgm
cp -f realcar_map_20261226_1703.yaml realcar_map.yaml
sed -i 's/^image: .*/image: realcar_map.pgm/' realcar_map.yaml
cat realcar_map.yaml
# 3) 重建干净地图
cd /home/lr/ProjectLab/realcar
python3 build_map_from_history.py --in-pgm maps/realcar_map.pgm --out-pgm maps/realcar_map_clean.pgm | tail -30
