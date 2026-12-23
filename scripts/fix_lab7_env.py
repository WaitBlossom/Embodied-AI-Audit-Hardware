#!/usr/bin/env python3
"""把 lab7/set_env.sh 里被换成占位符的 LLM_API_KEY 恢复为 VS Code 本地历史里的真实 DeepSeek key（不打印 key）。"""
import os
import re
import stat

HIST = "/home/lr/.vscode-server/data/User/History/-206fabe6/XvRC.sh"
ENV = "/home/lr/ProjectLab/lab7/set_env.sh"
key = re.search(r'LLM_API_KEY\s*=\s*"?([^"\n#]+)', open(HIST, encoding="utf-8", errors="replace").read()).group(1).strip()
txt = open(ENV, encoding="utf-8").read()
new = re.sub(r'(export LLM_API_KEY=")[^"]*(")', lambda m: m.group(1) + key + m.group(2), txt)
if new == txt:
    print("no change")
else:
    open(ENV, "w", encoding="utf-8").write(new)
    os.chmod(ENV, stat.S_IRUSR | stat.S_IWUSR)
    print("lab7/set_env.sh key restored, chmod 600, key_len", len(key))
