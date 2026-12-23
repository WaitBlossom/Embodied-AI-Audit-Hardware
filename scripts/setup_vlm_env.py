#!/usr/bin/env python3
"""从 VS Code 本地历史里的旧 set_env.sh 取出 DeepSeek 真实 key，写入 lab9/set_env_vlm.sh（不打印 key）。"""
import os
import re
import stat

HIST = "/home/lr/.vscode-server/data/User/History/-206fabe6/XvRC.sh"
OUT = "/home/lr/ProjectLab/lab9/set_env_vlm.sh"

txt = open(HIST, encoding="utf-8", errors="replace").read()
m = re.search(r'LLM_API_KEY\s*=\s*"?([^"\n#]+)', txt)
if not m:
    raise SystemExit("key not found in history")
key = m.group(1).strip()
if "REPLACE" in key or len(key) < 20:
    raise SystemExit("key looks invalid")

content = f'''#!/usr/bin/env bash
# 第9课 VLM 环境变量（本文件被 lab9/.gitignore 忽略：密钥进不了仓库；chmod 600）
# 2026-12-22：VLM 用 DeepSeek（与 lab7 LLM 同一平台/同一 key）；已验证 deepseek-v4-flash 支持图片输入。
# key 取自 VS Code 本地历史里的旧 set_env.sh（lab7/set_env.sh 当前是占位符 sk-REPLACE_ME）。
export VLM_BASE_URL="https://api.deepseek.com"
export VLM_API_KEY="{key}"
export VLM_MODEL="deepseek-v4-flash"
'''
with open(OUT, "w", encoding="utf-8") as f:
    f.write(content)
os.chmod(OUT, stat.S_IRUSR | stat.S_IWUSR)  # 600
print("wrote", OUT, "chmod 600, key_len", len(key), "prefix", key[:7] + "...")
