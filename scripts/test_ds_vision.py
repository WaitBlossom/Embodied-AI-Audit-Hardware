#!/usr/bin/env python3
"""测试 DeepSeek 模型：文本与图片输入各试一次，打印返回结构摘要（不打印密钥）。"""
import base64
import json
import re
import sys
import urllib.error
import urllib.request

HIST = "/home/lr/.vscode-server/data/User/History/-206fabe6/XvRC.sh"
IMG = "/mnt/d/ClaudeCode/projects/ProLab/evidence/cam_browser_snapshot.jpg"
txt = open(HIST, encoding="utf-8", errors="replace").read()
key = re.search(r'LLM_API_KEY\s*=\s*"?([^"\n#]+)', txt).group(1).strip()
base = "https://api.deepseek.com"
with open(IMG, "rb") as f:
    b64 = base64.b64encode(f.read()).decode()


def call(model, content, max_tokens=150):
    body = {"model": model, "messages": [{"role": "user", "content": content}],
            "max_tokens": max_tokens, "temperature": 0.2}
    req = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + key,
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read().decode()
        d = json.loads(raw)
        ch = (d.get("choices") or [{}])[0]
        msg = ch.get("message", {})
        print(f"  [{model}] finish={ch.get('finish_reason')} keys={list(msg.keys())} "
              f"content={str(msg.get('content'))[:160]!r} "
              f"reasoning={str(msg.get('reasoning_content'))[:120]!r} "
              f"usage={d.get('usage')}")
    except urllib.error.HTTPError as e:
        print(f"  [{model}] HTTP {e.code}: {e.read().decode(errors='replace')[:250]}")
    except Exception as e:
        print(f"  [{model}] {type(e).__name__}: {e}")


models = sys.argv[1:] or ["deepseek-flash", "deepseek-v4-flash"]
print("== image+text")
for m in models:
    call(m, [
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}},
        {"type": "text", "text": "画面里有什么？只描述确定看到的。"},
    ], max_tokens=800)
