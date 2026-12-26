#!/bin/bash
set +u
head -20 /home/lr/ProjectLab/realcar/nav_live.rviz
echo ...
grep -c 'Class:' /home/lr/ProjectLab/realcar/nav_live.rviz
python3 - <<'EOF'
import yaml
d = yaml.safe_load(open('/home/lr/ProjectLab/realcar/nav_live.rviz'))
print(list(d.keys()))
print('displays:', len(d['Visualization Manager']['Displays']))
EOF
