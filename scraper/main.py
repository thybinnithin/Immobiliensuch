import json, re, hashlib, time, pathlib, datetime as dt
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
from config import SOURCES, CITIES, MAX_PAGES

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.5",
}
TODAY = dt.date.today().isoformat()


def num(v):
    if v is None: return None
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, dict): return num(v.get("value") or v.get("amount") or v.get("min"))
    m = re.search(r"\d[\d.]*(?:,\d+)?", str(v))
    if not m: return None
    try: return float(m.group(0).replace(".", "").replace(",", "."))
    except ValueError: return None


def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)


# ---------- parsers: each returns a list of raw listing dicts ----------
def p_kleinanzeigen(text, base):
    soup, out = BeautifulSoup(text, "html.parser"), []
    for a in soup.select("article.aditem"):
        link = a.select_one("a[href*='/s-anzeige/']")
        if not link: continue
        tags = [t.get_text(" ", strip=True) for t in a.select(".simpletag")]
        desc = (a.select_one(".aditem-main--middle--description") or a).get_text(" ", strip=True)
        plot = re.search(r"Grundst\w*\D{0,15}(\d[\d.]*)\s*m", desc)
        img = a.select_one("img")
        loc = a.select_one(".aditem-main--top--left")
        h2 = a.select_one("h2")
        out.append(dict(
            title=(h2 or link).get_text(" ", strip=True), url=urljoin(base, link["href"]),
            price=num((a.select_one(".aditem-main--middle--price-shipping--price") or a).get_text(" ", strip=True)),
            area=next((num(t) for t in tags if "m²" in t), None),
            rooms=next((num(t) for t in tags if "Zi" in t), None),
            plot=num(plot.group(1)) if plot else None,
            address=loc.get_text(" ", strip=True) if loc else "",
            image=img.get("src") if img else None))
    return out


def p_jsonld(text, base):
    soup, out = BeautifulSoup(text, "html.parser"), []
    for s in soup.select('script[type="application/ld+json"]'):
        try: data = json.loads(s.string or "")
        except ValueError: continue
        for n in walk(data):
            if not (n.get("url") and (n.get("offers") or n.get("floorSize") or n.get("numberOfRooms"))): continue
            addr = n.get("address") or {}
            if isinstance(addr, dict):
                addr = " ".join(str(addr.get(k, "")) for k in ("streetAddress", "postalCode", "addressLocality")).strip()
            offers = n.get("offers") or {}
            if isinstance(offers, list): offers = offers[0] if offers else {}
            img = n.get("image")
            out.append(dict(title=n.get("name", ""), url=urljoin(base, n["url"]),
                            price=num(offers.get("price")) if isinstance(offers, dict) else None,
                            area=num(n.get("floorSize")), rooms=num(n.get("numberOfRooms")),
                            plot=None, address=str(addr),
                            image=(img[0] if isinstance(img, list) and img else img) if isinstance(img, (str, list)) else None))
    return out


def p_nextdata(text, base):
    """Heuristic for sites that ship their listings as embedded JSON."""
    soup, out = BeautifulSoup(text, "html.parser"), []
    for s in soup.select("script"):
        body = s.string or ""
        if not body.strip().startswith(("{", "[")): continue
        try: data = json.loads(body)
        except ValueError: continue
        for n in walk(data):
            price = n.get("price") or n.get("buyingPrice") or n.get("rentPrice")
            area = n.get("livingSpace") or n.get("livingArea") or n.get("area")
            url = n.get("url") or n.get("href") or n.get("exposeUrl")
            if price is None or area is None or not url: continue
            addr = n.get("address") or n.get("location") or ""
            if isinstance(addr, dict): addr = " ".join(str(v) for v in addr.values() if isinstance(v, (str, int)))
            out.append(dict(title=str(n.get("title") or n.get("name") or ""), url=urljoin(base, str(url)),
                            price=num(price), area=num(area), rooms=num(n.get("rooms") or n.get("numberOfRooms")),
                            plot=num(n.get("plotArea") or n.get("landArea")), address=str(addr), image=None))
    return out


def fetch(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.text


def scrape(src):
    url, rows = src["url"], []
    for page in range(MAX_PAGES):
        text = fetch(url)
        if "kleinanzeigen" in url:
            got = p_kleinanzeigen(text, url)
            nxt = BeautifulSoup(text, "html.parser").select_one("a.pagination-next")
            url_next = urljoin(url, nxt["href"]) if nxt else None
        else:
            got = p_jsonld(text, url) or p_nextdata(text, url)
            url_next = None
        rows += got
        if not got or not url_next: break
        url = url_next
        time.sleep(3)
    return rows


# ---------- dedupe ----------
def norm(s):
    s = (s or "").lower().replace("straße", "str").replace("strasse", "str")
    return re.sub(r"[^a-z0-9]", "", s)


def keys(l):
    ks = []
    if re.search(r"[a-zäöüß.]\s+\d{1,3}[a-z]?\b", l.get("address") or ""):
        ks.append("a:" + norm(l["address"]))
    if l.get("price") and l.get("area"):
        ks.append("p:%d|%d|%s" % (round(l["price"] / 500), round(l["area"]), l.get("rooms") or 0))
    ks.append("u:" + l["url"].split("?")[0])
    return ks


def merge(listings):
    out, idx = [], {}
    for l in listings:
        ks = keys(l)
        hit = next((idx[k] for k in ks if k in idx), None)
        if hit is None:
            l["links"] = [{"source": l["source"], "url": l["url"]}]
            out.append(l); hit = len(out) - 1
        else:
            o = out[hit]
            if not any(x["url"] == l["url"] for x in o["links"]):
                o["links"].append({"source": l["source"], "url": l["url"]})
            for f in ("price", "area", "rooms", "plot", "image"):
                if not o.get(f) and l.get(f): o[f] = l[f]
            if len(l.get("address", "")) > len(o.get("address", "")): o["address"] = l["address"]
        for k in ks: idx.setdefault(k, hit)
    return out


def main():
    state_path = ROOT / "data" / "state.json"
    state = json.loads(state_path.read_text())
    tpl = (ROOT / "scraper" / "template.html").read_text()
    for mode in ("buy", "rent"):
        raw = []
        for src in (s for s in SOURCES if s["mode"] == mode and s.get("enabled") and not s["url"].startswith("PASTE")):
            try:
                rows = scrape(src)
                print(f"[{mode}] {src['name']}: {len(rows)} listings")
            except Exception as e:
                print(f"[{mode}] {src['name']}: FAILED ({e})"); continue
            for r in rows: r["source"] = src["name"]
            raw += rows
            time.sleep(3)
        raw = [r for r in raw if not r.get("address") or any(c in (r["address"] + r.get("title", "")).lower() for c in CITIES)]
        final = merge(raw)
        for l in final:
            l["id"] = hashlib.sha1(keys(l)[0].encode()).hexdigest()[:10]
            l["first_seen"] = state.setdefault(mode + l["id"], TODAY)
            l["is_new"] = l["first_seen"] == TODAY
        print(f"[{mode}] {len(raw)} raw -> {len(final)} unique")
        d = ROOT / "docs" / mode
        d.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(final, ensure_ascii=False).replace("</", "<\\/")
        (d / "index.html").write_text(
            tpl.replace("__DATA__", payload).replace("__MODE__", mode)
               .replace("__TITLE__", "Houses for sale" if mode == "buy" else "Houses for rent")
               .replace("__OTHER__", "../rent/" if mode == "buy" else "../buy/")
               .replace("__OTHERLABEL__", "Rent" if mode == "buy" else "Buy")
               .replace("__UPDATED__", TODAY))
    (ROOT / "docs" / "index.html").write_text(
        '<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
        '<title>Bocholt houses</title><body style="font:18px system-ui;max-width:30rem;margin:4rem auto;padding:0 1rem">'
        '<h1>Houses in Bocholt</h1><p><a href="buy/">Buy</a> · <a href="rent/">Rent</a></p>')
    state_path.write_text(json.dumps(state, indent=0))


if __name__ == "__main__":
    main()
