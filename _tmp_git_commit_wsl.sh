#!/bin/bash
set +u
cd ~/ProjectLab
rm -rf realcar/calib/__pycache__
chmod 755 s3_esp32_wifi/main/CMakeLists.txt
# stage everything except sdkconfig, then stage a sanitized sdkconfig blob
git add -A -- . ':(exclude)s3_esp32_wifi/sdkconfig'
clean=$(sed -E 's/^(CONFIG_ESP_WIFI_PASSWORD=).*/\1"***"/' s3_esp32_wifi/sdkconfig | git hash-object -w --stdin)
git update-index --cacheinfo 100644,$clean,s3_esp32_wifi/sdkconfig
echo "== staged sdkconfig PASSWORD line (must be ***):"
git show :s3_esp32_wifi/sdkconfig | grep 'CONFIG_ESP_WIFI_PASSWORD'
echo "== staged stats:"
git diff --cached --stat | tail -25
echo "== staged file count:"
git diff --cached --name-only | wc -l
echo "== check no .venv staged:"
git diff --cached --name-only | grep -c '\.venv/' || true
echo "== check secrets in staged:"
git diff --cached --name-only -z | xargs -0 grep -l -E 'sk-[A-Za-z0-9]{16,}' 2>/dev/null | head -5 || true
