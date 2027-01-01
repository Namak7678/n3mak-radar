#!/usr/bin/env python3
"""Rebuild the per-record landing pages under /x/.

Run from a clone of this repo: python3 tools/build_records.py
"""
"""Build one landing page per named record in the N3mak exposure index.

Purpose: turn the index from a passive document into an inbound surface.
Anyone who searches a domain that appears in our index lands on that domain's
own record page, which states the claim, its limits, the free correction route,
and the paid next step.
"""
import json, os, re, html, unicodedata, datetime

import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "companies.json")
BASE = "https://namak7678.github.io/n3mak-radar"
ORDER = "https://namak7678.github.io/n3mak-pay/order.html"
MAIL = "issafam777@gmail.com"
OUT = os.path.join(ROOT, "x")

data = json.load(open(SRC))
recs = data["companies"]
gen = data.get("meta", {}).get("generated", "")
gen_date = datetime.date.today().isoformat()

def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    if len(s) > 58:
        s = s[:58].rsplit("-", 1)[0]
    return s or "record"

seen = {}
records = []
for r in recs:
    dom = (r.get("company") or "").strip()
    if not dom:
        continue
    s = slugify(dom)
    if s in seen:
        seen[s] += 1
        s = f"{s}-{seen[s]}"
    else:
        seen[s] = 1
    records.append({
        "domain": dom,
        "slug": s,
        "group": (r.get("group") or "unattributed").strip(),
        "cc": (r.get("country_code") or "").strip().upper(),
        "country": (r.get("country") or "").strip() or "Unknown",
    })

os.makedirs(OUT, exist_ok=True)
# --- merge fresh named signals from the auto-generated index.html feed ---
def load_feed():
    import re as _re
    try:
        h = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    except Exception:
        return []
    seg = h.split("Latest signals")
    if len(seg) < 2:
        return []
    out = []
    for name, details in _re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td><td>", seg[1]):
        name = html.unescape(_re.sub(r"<[^>]+>", "", name)).strip()
        details = html.unescape(_re.sub(r"<[^>]+>", "", details)).strip()
        if not name or "group:" not in details and "domain:" not in details:
            continue
        def grab(k):
            m = _re.search(k + r":\s*([^·]+)", details)
            return m.group(1).strip() if m else ""
        dom = grab("domain")
        out.append({"name": name, "domain": dom, "group": grab("group") or "unattributed",
                    "cc": grab("country").upper(), "date": grab("date")})
    return out

try:
    _sum = json.load(open(os.path.join(ROOT, "data", "summary.json")))
    CC2NAME = {c["country_code"].upper(): c["country"] for c in _sum.get("by_country", [])}
except Exception:
    CC2NAME = {}
feed = load_feed()
known = {r["domain"].lower() for r in records}
added = 0
for f in feed:
    key = (f["domain"] or f["name"]).lower()
    if not key or key in known:
        continue
    known.add(key)
    s2 = slugify(f["domain"] or f["name"])
    if s2 in seen:
        seen[s2] += 1
        s2 = f"{s2}-{seen[s2]}"
    else:
        seen[s2] = 1
    records.append({"domain": f["domain"] or f["name"], "slug": s2, "group": f["group"],
                    "cc": f["cc"], "country": CC2NAME.get(f["cc"], f["cc"] or "Unknown"), "date": f["date"]})
    added += 1
records.sort(key=lambda x: x["domain"].lower())
print("feed_records_added:", added)


CSS = ("body{background:#07080b;color:#eef1f8;font-family:system-ui,sans-serif;line-height:1.7;"
       "max-width:820px;margin:0 auto;padding:28px 18px}"
       "a{color:#22d3ee}h1{font-size:27px;word-break:break-word;margin:6px 0 4px}"
       "h2{font-size:17px;color:#22d3ee;margin:26px 0 6px}"
       "table{width:100%;border-collapse:collapse;font-size:14px;margin:10px 0}"
       "td,th{border:1px solid #232733;padding:9px;text-align:left;vertical-align:top}"
       "th{color:#98a2b6;font-weight:600;width:38%}"
       ".pill{display:inline-block;background:#3b0d16;color:#ff8fa3;border:1px solid #7f1d33;"
       "padding:4px 11px;border-radius:999px;font-size:12px;font-weight:700}"
       ".btn{display:inline-block;background:#22d3ee;color:#04121a;font-weight:700;padding:12px 20px;"
       "border-radius:10px;text-decoration:none;margin:8px 8px 8px 0}"
       ".ghost{background:transparent;color:#22d3ee;border:1px solid #22d3ee}"
       ".dim{color:#98a2b6;font-size:13px}.crumb{font-size:12px;color:#98a2b6}"
       "ol,ul{padding-left:22px}li{margin:5px 0}"
       "footer{margin-top:34px;border-top:1px solid #232733;padding-top:14px}")

def page(r):
    d, g, c = r["domain"], r["group"], r["country"]
    cc = r["cc"]
    title = f"{d} — leak-site claim record"
    desc = (f"{d} appears in the N3mak public exposure index as a listing published by the "
            f"{g} group ({c}). What the record says, what it does not prove, free correction, "
            f"and the full record.")
    country_link = f"{BASE}/{cc}.html" if cc else f"{BASE}/europe.html"
    subj = f"Correction request: {d}"
    mailto = f"mailto:{MAIL}?subject={subj.replace(' ', '%20')}"
    ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "url": f"{BASE}/x/{r['slug']}.html",
        "description": desc,
        "datePublished": gen_date,
        "dateModified": gen_date,
        "isPartOf": {"@type": "Dataset", "name": "N3mak Ransomware Leak-Site Exposure Index",
                     "url": f"{BASE}/dataset.html"},
        "about": {"@type": "Organization", "name": d},
        "publisher": {"@type": "Organization", "name": "N3mak Radar", "url": BASE},
    }
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | N3mak Exposure Index</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{BASE}/x/{r['slug']}.html">
<meta property="og:type" content="article">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{BASE}/x/{r['slug']}.html">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body>
<p class="crumb"><a href="{BASE}/">N3mak Radar</a> › <a href="{BASE}/x/">Exposure index</a> › {html.escape(d)}</p>
<h1>{html.escape(d)}</h1>
<p><span class="pill">LISTED — UNVERIFIED CLAIM</span></p>
<table>
<tr><th>Recorded name</th><td>{html.escape(d)}</td></tr>
<tr><th>Claimed by group</th><td>{html.escape(g)}</td></tr>
<tr><th>Country</th><td>{html.escape(c)}</td></tr>
<tr><th>Record status</th><td>Published claim, not independently verified</td></tr>
<tr><th>First seen in our feed</th><td>{r.get("date") or "not recorded"}</td></tr>
<tr><th>Index snapshot</th><td>{gen_date}</td></tr>
<tr><th>Record ID</th><td><code>{html.escape(r['slug'])}</code></td></tr>
</table>

<h2>What this record is</h2>
<p>A public ransomware leak-site listing carried this domain. N3mak records the claim as it was
published: the domain, the group that published it, and the country. Nothing here is produced by
touching the company's systems.</p>

<h2>What this record is not</h2>
<ul>
<li>It is not proof of a breach. A leak-site listing is a claim by a criminal group, and groups
publish names to create pressure.</li>
<li>It is not stolen data. N3mak does not host, copy or sell any leaked file, and this page
contains no leaked content.</li>
<li>It is not a verification service. We do not probe networks, and we do not contact the groups.</li>
</ul>

<h2>If this is your company</h2>
<ol>
<li><b>Check the claim yourself.</b> The free checker confirms whether the name is in the
current index and when it entered it: <a href="{BASE}/check.html">namak7678.github.io/n3mak-radar/check.html</a></li>
<li><b>Correct or remove it, free.</b> If the listing is wrong, old, or belongs to a different
entity with a similar name, write to <a href="{mailto}">{MAIL}</a> with the domain in the subject.
Wrong records are removed within 24 hours at no cost, no conditions, no sales call.</li>
<li><b>Get the full record, if you need it.</b> The paid record gives the group, first-seen date,
the full text of the published claim, and what it implies for your incident-response or insurer
paperwork: <a href="{ORDER}">prices and payment</a>.</li>
</ol>

<h2>Related</h2>
<p class="dim">Country index: <a href="{country_link}">{html.escape(c)}</a> ·
<a href="{BASE}/dataset.html">Open dataset (CC BY 4.0)</a> ·
<a href="{BASE}/x/">All named records</a> ·
<a href="{BASE}/services.html">Services</a> ·
<a href="https://t.me/N3mak_bot?start=radar_page">Telegram brief</a></p>

<footer><p class="dim">N3mak Radar records only what leak groups have already published. A listing
is an unverified claim, not an established fact. Correction and removal are free on request at
{MAIL}. Data licence CC BY 4.0 with attribution to N3mak Radar. Snapshot {gen_date}.</p></footer>
</body></html>"""

for r in records:
    with open(os.path.join(OUT, r["slug"] + ".html"), "w", encoding="utf-8") as f:
        f.write(page(r))

# hub page
rows = "\n".join(
    f'<tr><td><a href="{r["slug"]}.html">{html.escape(r["domain"])}</a></td>'
    f'<td>{html.escape(r["group"])}</td><td>{html.escape(r["cc"] or "—")}</td></tr>'
    for r in records)
hub = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Named exposure records — {len(records)} domains | N3mak Exposure Index</title>
<meta name="description" content="Every named record in the N3mak exposure index: {len(records)} domains, the group that published each claim, and the country. Free correction and removal on request.">
<link rel="canonical" href="{BASE}/x/">
<style>{CSS}</style></head><body>
<p class="crumb"><a href="{BASE}/">N3mak Radar</a> › Named records</p>
<h1>Named exposure records</h1>
<p class="dim">{len(records)} domains currently in the index, alphabetical. Snapshot {gen_date}.
Each page states the claim, its limits, and the free correction route.</p>
<p><a class="btn" href="{BASE}/check.html">Check a domain free</a>
<a class="btn ghost" href="{BASE}/dataset.html">Open dataset</a></p>
<table><tr><th>Domain</th><th>Group</th><th>CC</th></tr>
{rows}
</table>
<footer><p class="dim">A listing is an unverified claim by the group that published it, not proof of
a breach. N3mak hosts no leaked data. Corrections: {MAIL}.</p></footer>
</body></html>"""
with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
    f.write(hub)

# machine-readable index
with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as f:
    json.dump({"meta": {"name": "N3mak named exposure records",
                        "count": len(records), "snapshot": gen_date,
                        "license": "CC BY 4.0 — attribution N3mak Radar",
                        "caveat": "A leak-site listing is an unverified claim, not proof of a breach.",
                        "hub": f"{BASE}/x/"},
               "records": [{"domain": r["domain"], "group": r["group"],
                            "country": r["country"], "cc": r["cc"],
                            "page": f"{BASE}/x/{r['slug']}.html"} for r in records]},
              f, ensure_ascii=False, indent=1)

# sitemap: every html page in the repo
urls = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    if ".git" in dirpath:
        continue
    for fn in filenames:
        if not fn.endswith(".html"):
            continue
        rel = os.path.relpath(os.path.join(dirpath, fn), ROOT).replace(os.sep, "/")
        loc = f"{BASE}/{rel}"
        if rel == "index.html":
            loc = f"{BASE}/"
        pri = "1.0" if rel == "index.html" else ("0.8" if rel in
              ("check.html", "dataset.html", "x/index.html", "services.html") else "0.6")
        urls.append((loc, pri))
urls.sort()
today = datetime.date.today().isoformat()
sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for loc, pri in urls:
    sm.append(f"  <url><loc>{loc}</loc><lastmod>{today}</lastmod><priority>{pri}</priority></url>")
sm.append("</urlset>")
with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
    f.write("\n".join(sm))

with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
    f.write(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")

print(f"pages={len(records)} sitemap_urls={len(urls)} snapshot={gen_date}")
print("sample:", records[0]["slug"], records[-1]["slug"])
