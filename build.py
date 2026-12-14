"""Maakt trendscore + dashboard (docs/index.html) + downloadbare docs/latest.csv. `python build.py --demo` vult voorbeelddata."""
import csv, json, sys, random, datetime, collections
CSV = "data/prices.csv"

def demo():
    random.seed(1); rows = []
    sets = [("10316","Rivendell",499.99),("10333","Barad-dûr",459.99),("75313","AT-AT",849.99),("10305","Lion Knights' Castle",399.99),("21348","Dungeons & Dragons",359.99)]
    for d in range(14, -1, -1):
        day = (datetime.date.today() - datetime.timedelta(days=d)).isoformat()
        for sid, n, p in sets:
            for shop in ("shop-a", "shop-b", "shop-c"):
                bump = 1 + (0.015 * (14 - d) if sid in ("10316", "75313") else 0)
                stock = 0 if (sid in ("10316", "75313") and d < 5 and shop != "shop-c") else 1
                rows.append([day, sid, n, shop, round(p * bump * random.uniform(.97, 1.0), 2), stock])
    with open(CSV, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date","set_id","name","shop","price","in_stock"]); w.writerows(rows)

def build():
    rows = list(csv.DictReader(open(CSV)))
    dates = sorted({r["date"] for r in rows}); last = dates[-1]
    old_day = max([d for d in dates if d <= (datetime.date.fromisoformat(last) - datetime.timedelta(days=7)).isoformat()], default=dates[0])
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows: by[r["set_id"]][r["date"]].append(r)
    out = []
    for sid, days in by.items():
        now = days.get(last)
        if not now: continue
        avg = lambda rs: sum(float(x["price"]) for x in rs) / len(rs)
        p_now, p_old = avg(now), avg(days.get(old_day, now))
        chg = (p_now / p_old - 1) * 100
        oos = sum(1 for x in now if x["in_stock"] == "0") / len(now)
        score = round(50 * oos + min(50, max(0, chg * 5)))
        out.append({"set_id": sid, "name": now[0]["name"], "prijs": round(min(float(x["price"]) for x in now), 2), "gem_prijs": round(p_now, 2),
                    "verandering_7d_pct": round(chg, 1), "uitverkocht_pct": round(oos * 100), "shops": len(now), "score": score})
    out.sort(key=lambda x: -x["score"])
    with open("docs/latest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    json.dump(out, open("docs/latest.json", "w"), ensure_ascii=False)
    open("docs/index.html", "w", encoding="utf-8").write(HTML.replace("__DATA__", json.dumps(out, ensure_ascii=False)).replace("__DATE__", last))

HTML = """<!doctype html><html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LEGO Radar NL/BE</title>
<style>:root{--bg:#fff;--fg:#1a1a1a;--mut:#666;--line:#e3e3e3;--acc:#d01012}@media(prefers-color-scheme:dark){:root{--bg:#161616;--fg:#eee;--mut:#999;--line:#333}}
body{font:15px system-ui,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:16px;max-width:900px;margin:auto}h1{margin:0 0 4px}p{color:var(--mut);margin:0 0 14px}
.w{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}th:first-child,td:first-child{text-align:left}
th{cursor:pointer;color:var(--mut);font-weight:600}.s{display:inline-block;min-width:36px;padding:2px 8px;border-radius:99px;background:var(--acc);color:#fff;text-align:center}.up{color:#c0392b}.dn{color:#1e8449}</style></head><body>
<h1>🧱 LEGO Radar NL/BE</h1><p>Bijgewerkt: __DATE__ · Hoge score = vaker uitverkocht en prijs stijgt · <a href="latest.csv" style="color:var(--acc)">download CSV</a></p>
<div class="w"><table id="t"><thead><tr><th data-k="name">Set</th><th data-k="prijs">Laagste €</th><th data-k="verandering_7d_pct">Prijs 7d</th><th data-k="uitverkocht_pct">Uitverkocht</th><th data-k="score">Score</th></tr></thead><tbody></tbody></table></div>
<script>const D=__DATA__;let k="score",d=-1;function r(){D.sort((a,b)=>(a[k]>b[k]?1:-1)*d);document.querySelector("tbody").innerHTML=D.map(x=>`<tr><td>${x.name} <span style="color:var(--mut)">${x.set_id}</span></td><td>${x.prijs.toFixed(2)}</td><td class="${x.verandering_7d_pct>0?"up":"dn"}">${x.verandering_7d_pct>0?"+":""}${x.verandering_7d_pct}%</td><td>${x.uitverkocht_pct}%</td><td><span class="s">${x.score}</span></td></tr>`).join("")}
document.querySelectorAll("th").forEach(h=>h.onclick=()=>{const n=h.dataset.k;d=n==k?-d:-1;k=n;r()});r()</script></body></html>"""

if __name__ == "__main__":
    if "--demo" in sys.argv: demo()
    build()
