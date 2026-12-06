#!/usr/bin/env python3
"""在 GitHub Actions 环境里，把更新后的 source.json 同步到 gist。
从环境变量 GIST_TOKEN 读 token（存在仓库 Secrets）。"""
import os, json, urllib.request
GIST_ID = "da3bd69b68405473ed4b0aa174332683"
token = os.environ.get("GIST_TOKEN", "")
if not token:
    print("GIST_TOKEN not set, skip")
    raise SystemExit(0)
content = open("source.json", encoding="utf-8").read()
body = json.dumps({"files": {"source.json": {"content": content}}}).encode()
req = urllib.request.Request(f"https://api.github.com/gists/{GIST_ID}", data=body, method="PATCH", headers={
    "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
    "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
import urllib.error
for i in range(5):
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            print("gist synced:", r.status)
            break
    except urllib.error.HTTPError as e:
        print("gist HTTP", e.code)
        if e.code in (429,500,502,503,504):
            import time; time.sleep(2); continue
        break
    except Exception as e:
        print("gist err", type(e).__name__)
        import time; time.sleep(2)
