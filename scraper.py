"""Dagelijkse scraper: leest prijs + voorraad uit schema.org JSON-LD (werkt bij de meeste webshops).
Alleen stdlib. Respecteert robots.txt. Voeg producten toe in config.json."""
import csv, json, re, time, datetime, os, urllib.request, urllib.robotparser as rp
from urllib.parse import urlparse

CFG = json.load(open("config.json"))
UA = f"LegoRadarBot/1.0 (contact: {CFG['contact']})"
CSV = "data/prices.csv"
_robots = {}

def allowed(url):
    p = urlparse(url); base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        r = rp.RobotFileParser(base + "/robots.txt")
        try: r.read()
        except Exception: pass
        _robots[base] = r
    return _robots[base].can_fetch(UA, url)

def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)

def parse(html):
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try: data = json.loads(m.group(1))
        except Exception: continue
        for node in walk(data):
            t = node.get("@type")
            if t == "Product" or (isinstance(t, list) and "Product" in t):
                offers = node.get("offers")
                offer = (offers[0] if isinstance(offers, list) and offers else offers) or {}
                if isinstance(offer, dict) and ("price" in offer or "lowPrice" in offer):
                    price = float(str(offer.get("price", offer.get("lowPrice"))).replace(",", "."))
                    return price, "InStock" in str(offer.get("availability", ""))
    return None

def main():
    today = datetime.date.today().isoformat()
    new = not os.path.exists(CSV)
    with open(CSV, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["date", "set_id", "name", "shop", "price", "in_stock"])
        for p in CFG["products"]:
            for shop, url in p["urls"].items():
                try:
                    if not allowed(url): print("robots.txt verbiedt:", url); continue
                    html = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20).read().decode("utf-8", "ignore")
                    res = parse(html)
                    if res: w.writerow([today, p["set_id"], p["name"], shop, res[0], int(res[1])])
                    else: print("geen Product-data gevonden:", url)
                except Exception as e:
                    print("fout", url, e)
                time.sleep(CFG["delay_seconds"])

if __name__ == "__main__":
    main()
