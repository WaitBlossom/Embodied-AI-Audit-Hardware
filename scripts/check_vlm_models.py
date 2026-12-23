#!/usr/bin/env python3
"""从候选 env 文件（lab7/set_env.sh 与 VS Code 本地历史里的旧版本）提取 DeepSeek 配置，
向 /models 查询可用模型（不打印密钥本身，只打印前缀/长度/掩码）。"""
import glob
import json
import re
import urllib.request

CANDIDATES = [
    "/home/lr/ProjectLab/lab7/set_env.sh",
    "/home/lr/.vscode-server/data/User/History/-206fabe6/XvRC.sh",
    "/home/lr/.vscode-server/data/User/History/-206fabe6/dDUi.sh",
]


def parse(path):
    txt = open(path, encoding="utf-8", errors="replace").read()
    kv = {}
    for m in re.finditer(r'(LLM_BASE_URL|LLM_API_KEY|LLM_MODEL|VLM_[A-Z_]+)\s*=\s*"?([^"\n#]*)"?', txt):
        kv[m.group(1)] = m.group(2).strip()
    return kv


def mask(k):
    return (k[:7] + "..." + k[-4:]) if len(k) > 12 else ("(placeholder)" if "REPLACE" in k else "(short)")


for p in CANDIDATES:
    try:
        kv = parse(p)
    except FileNotFoundError:
        print(p, "missing")
        continue
    key = kv.get("LLM_API_KEY", "")
    print(f"--- {p}")
    print("   base =", kv.get("LLM_BASE_URL"), "| model =", kv.get("LLM_MODEL"),
          "| key =", mask(key), "len", len(key))
    if not key or "REPLACE" in key:
        continue
    base = (kv.get("LLM_BASE_URL") or "https://api.deepseek.com").rstrip("/")
    req = urllib.request.Request(base + "/models", headers={"Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode())
        print("   models:", [m.get("id") for m in data.get("data", [])])
    except Exception as e:
        print("   /models failed:", type(e).__name__, e)
        if hasattr(e, "read"):
            print("   ", e.read().decode(errors="replace")[:200])
