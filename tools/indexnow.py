#!/usr/bin/env python3
"""Submit every URL in sitemap.xml to IndexNow (Bing, Yandex, Seznam, Naver).

No account needed: the key file at the repo root proves host ownership.
"""
import json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://namak7678.github.io/n3mak-radar"
HOST = "namak7678.github.io"

keys = [f[:-4] for f in os.listdir(ROOT)
        if re.fullmatch(r"[0-9a-f]{32}\.txt", f)]
if not keys:
    sys.exit("no IndexNow key file found at repo root")
KEY = keys[0]

urls = re.findall(r"<loc>(.*?)</loc>", open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read())
if not urls:
    sys.exit("sitemap.xml has no URLs")

ok = bad = 0
for i in range(0, len(urls), 50):
    chunk = urls[i:i + 50]
    body = {"host": HOST, "key": KEY,
            "keyLocation": f"{BASE}/{KEY}.txt", "urlList": chunk}
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        urllib.request.urlopen(req, timeout=40)
        ok += len(chunk)
    except Exception as e:
        bad += len(chunk)
        print("batch", i, "failed:", e)
    time.sleep(1.2)
print(f"indexnow accepted={ok} failed={bad} total={len(urls)}")
