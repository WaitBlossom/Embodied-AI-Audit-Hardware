#!/bin/bash
# P3 验证：source lab9/set_env_vlm.sh 后跑一次 vlm_client strict 调用（用临时 counter/captures，不占正式额度）
set +u
cd /home/lr/ProjectLab/lab9
source set_env_vlm.sh
if [ -n "$VLM_API_KEY" ] && [ -n "$VLM_BASE_URL" ] && [ -n "$VLM_MODEL" ]; then
  echo "VLM_ENV_OK base=$VLM_BASE_URL model=$VLM_MODEL key_len=${#VLM_API_KEY}"
else
  echo "VLM_ENV_MISSING"; exit 1
fi
rm -f /tmp/vlm_test_calls.jsonl
timeout 150 python3 vlm_client.py \
  --image /mnt/d/ClaudeCode/projects/ProLab/evidence/cam_browser_snapshot.jpg \
  --question "画面里有灭火器吗？" --config strict \
  --counter /tmp/vlm_test_calls.jsonl --save-dir /tmp/vlm_test_caps --json
echo "rc=$?"
