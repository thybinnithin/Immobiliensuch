import html as htmllib, json, re, hashlib, time, pathlib, datetime as dt
from urllib.parse import urljoin, urlparse
import requests, urllib3
from bs4 import BeautifulSoup
from config import SOURCES, CITIES, MAX_PAGES
try:
    from config import AGENTS
except ImportError:
    AGENTS = []
try:
    from config import USE_BROWSER
except ImportError:
    USE_BROWSER = True

ROOT = pathlib.Path(__file__).resolve().parent.parent
urllib3.disable_warnings()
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



NAV = ("nächste seite", "weiter", "next", "›", "»", "nächste", "zurück", "vorherige seite", "previous")
PRICE = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d{3,})(?:,\d{1,2})?\s*(?:€|EUR)|(?:€|EUR)\s*(\d{1,3}(?:\.\d{3})+|\d{3,})|(\d{1,3}(?:\.\d{3})+),-")


def parse_text(t):
    m = PRICE.search(t)
    rooms = re.search(r"(\d+(?:,\d)?)\s*(?:Zimmer|Zi\b)", t)
    plot = re.search(r"(\d[\d.]*)\s*m[²2]\s*Grundst", t)
    area = re.search(r"(\d[\d.]*(?:,\d+)?)\s*m[²2](?!\s*Grundst)", t)
    ad = re.search(r"([A-ZÄÖÜ][\wäöüß\-]*(?:str\.|straße|strasse|weg|allee|platz|gasse|ring|damm|ufer)\s?\d+\s?[a-zA-Z]?,\s*)?(\d{5}\s+[A-ZÄÖÜ][\wäöüß\-]+)", t) \
        or re.search(r"[A-ZÄÖÜ][\wäöüß\-]+[ ,]+\(?\d{5}\)?", t)
    return dict(price=num(m.group(1) or m.group(2) or m.group(3)) if m else None,
                rooms=num(rooms.group(1)) if rooms else None,
                plot=num(plot.group(1)) if plot else None,
                area=num(area.group(1)) if area else None,
                address=ad.group(0).strip() if ad else "")


def p_cards(text, base):
    """Reads each result card's visible text, so it does not depend on CSS class names."""
    soup, out, seen = BeautifulSoup(text, "html.parser"), [], set()
    for a in soup.find_all("a", href=True):
        if a["href"].startswith(("#", "javascript", "mailto", "tel")): continue
        node, t = a, a.get_text(" ", strip=True)
        if t.lower() in NAV or t.isdigit(): continue
        for _ in range(5):
            if PRICE.search(t) or node.parent is None: break
            if len(node.parent.find_all("a")) > 3: break   # parent holds several cards: stop
            node = node.parent
            t = node.get_text(" ", strip=True)
        if not t or len(t) > 700 or not PRICE.search(t): continue
        if node is not a and any(x is not a and PRICE.search(x.get_text(" ", strip=True)) for x in node.find_all("a")):
            continue   # the card belongs to another link that carries the price itself
        d = parse_text(t)
        if not (d["area"] or d["rooms"]): continue
        url = urljoin(base, a["href"]).split("#")[0]
        if url in seen: continue
        seen.add(url)
        img = node.find("img")
        h = node.find(["h1", "h2", "h3", "h4"])
        title = h.get_text(" ", strip=True) if h else a.get_text(" ", strip=True)
        d.update(title=title if len(title) > 12 else t[:100], url=url, _text=t[:400],
                 image=(img.get("src") or img.get("data-src")) if img else None)
        out.append(d)
    return out


def page_url(url, param, n):
    return f"{url}{'&' if '?' in url else '?'}{param}={n}"


def load(url, kl):
    r = requests.get(url, headers=HEADERS, timeout=30)
    print(f"   {url} -> HTTP {r.status_code}, {len(r.text)} bytes")
    r.raise_for_status()
    if kl:
        got = p_kleinanzeigen(r.text, url) or p_cards(r.text, url)
    else:
        got = max([p_jsonld(r.text, url), p_cards(r.text, url), p_nextdata(r.text, url)], key=len)
    return r.text, got


def next_link(text, base):
    soup = BeautifulSoup(text, "html.parser")
    a = soup.select_one("a[rel~=next], a.pagination-next")
    if not a:
        a = next((x for x in soup.find_all("a", href=True)
                  if {x.get_text(" ", strip=True).lower(), x.get("title", "").strip().lower()} & {"nächste seite", "weiter", "next", "›", "»", "nächste"}), None)
    if not a or a["href"].strip() in ("", "#"): return None
    return urljoin(base, a["href"])


def scrape(src):
    kl = "kleinanzeigen" in src["url"]
    params = src.get("page_param") or []
    if isinstance(params, str): params = [params]
    url = src["url"]
    text, got = load(url, kl)
    rows, seen = list(got), {g["url"] for g in got}
    if not got:
        print("   no listings recognised. Page starts with:", BeautifulSoup(text, "html.parser").get_text(" ", strip=True)[:300])
        return rows
    for n in range(2, MAX_PAGES + 1):
        cands = [c for c in [next_link(text, url)] + [page_url(src["url"], p, n) for p in params] if c]
        for c in cands:
            time.sleep(3)
            try:
                t2, g2 = load(c, kl)
            except Exception as e:
                print("   page failed:", e); continue
            new = [g for g in g2 if g["url"] not in seen]
            if new:
                rows += new; seen.update(g["url"] for g in new); text, url = t2, c
                break
        else:
            break
    return rows




# ---------- real browser (Playwright) for JavaScript-driven sites ----------
_PW = {"pw": None, "browser": None, "ctx": None, "started": None, "ok": True}
BROWSER_TOTAL = 35 * 60      # seconds the browser may be used per run
AGENT_BROWSER_BUDGET = 18 * 60
CONSENT = re.compile(r"(alle akzeptieren|alles akzeptieren|akzeptieren|alle zulassen|zustimmen|einverstanden|accept all)", re.I)
NEXT_BTN = re.compile(r"^\s*(nächste seite|weiter|mehr ergebnisse|weitere ergebnisse|mehr anzeigen|mehr laden)\s*$", re.I)


def _browser():
    if not _PW["ok"]: return None
    if _PW["ctx"]: return _PW["ctx"]
    try:
        from playwright.sync_api import sync_playwright
        _PW["pw"] = sync_playwright().start()
        _PW["browser"] = _PW["pw"].chromium.launch(headless=True)
        _PW["ctx"] = _PW["browser"].new_context(user_agent=HEADERS["User-Agent"], locale="de-DE",
                                               viewport={"width": 1366, "height": 900})
        _PW["started"] = time.time()
    except Exception as e:
        print("[browser] not available:", str(e)[:150]); _PW["ok"] = False
    return _PW["ctx"]


def close_browser():
    for k in ("ctx", "browser"):
        try: _PW[k] and _PW[k].close()
        except Exception: pass
    try: _PW["pw"] and _PW["pw"].stop()
    except Exception: pass
    _PW.update(pw=None, browser=None, ctx=None)


def _open(url):
    ctx = _browser()
    if ctx is None: raise RuntimeError("browser not available")
    if time.time() - _PW["started"] > BROWSER_TOTAL: raise RuntimeError("browser time budget used up")
    page = ctx.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    try: page.wait_for_load_state("networkidle", timeout=12000)
    except Exception: pass
    try: page.get_by_role("button", name=CONSENT).first.click(timeout=2500)   # cookie banner
    except Exception: pass
    for _ in range(4):
        try: page.mouse.wheel(0, 3000); page.wait_for_timeout(700)
        except Exception: break
    page.wait_for_timeout(2000)
    return page


def render(url):
    """Open the page in a real browser. Returns [(html, base_url), ...] for the page and its iframes."""
    page = _open(url)
    try:
        out = [(page.content(), page.url)]
        for fr in page.frames:
            if fr == page.main_frame or not fr.url.startswith("http"): continue
            try: out.append((fr.content(), fr.url))
            except Exception: pass
        return out
    finally:
        page.close()


def scrape_browser(src):
    """Portal search in a real browser, clicking 'next page' / 'more results' to get past JS paging."""
    page = _open(src["url"])
    rows, seen = [], set()
    try:
        for n in range(1, MAX_PAGES + 1):
            text, base = page.content(), page.url
            got = max([p_jsonld(text, base), p_cards(text, base), p_nextdata(text, base)], key=len)
            new = [g for g in got if g["url"] not in seen]
            print(f"   [browser] {src['name']} page {n}: {len(got)} cards, {len(new)} new")
            if not new: break
            seen.update(g["url"] for g in new); rows += new
            nxt = page.get_by_text(NEXT_BTN).first
            if nxt.count() == 0: break
            nxt.click(timeout=4000)
            page.wait_for_timeout(3000)
    except Exception as e:
        print("   [browser] stopped:", str(e)[:100])
    finally:
        page.close()
    return rows


# ---------- estate-agent websites ----------
HOUSE = re.compile(r"(einfamilien|zweifamilien|mehrfamilien|doppelhaus|doppelhaushälfte|reihen\w*haus|haus|häuser|bungalow|villa|landhaus|hofstelle|resthof)", re.I)
FLAT = re.compile(r"(wohnung|apartment|penthouse|maisonette|garage|stellplatz|büro|gewerbe|lager|praxis|grundstück|baugrundstück)", re.I)
KEEP = re.compile(r"(kauf|miet|angebot|objekt|immobilie|haus|häuser|haeuser|bestand|portfolio|aktuell)", re.I)
SKIP = re.compile(r"(impressum|datenschutz|kontakt|bewert|verkaufen|team|über-uns|ueber|karriere|blog|ratgeber|agb|jobs|presse|news|wertermittlung|suchprofil|login|cookie|finanzier)", re.I)
AGENT_MAX_PAGES = 8
STRONG = re.compile(r"(einfamilien|zweifamilien|mehrfamilien|doppelhaus|reihen\w*haus|bungalow|villa|landhaus|resthof|bauernhaus|stadthaus)", re.I)
NOHOUSE = re.compile(r"(wohnung|apartment|penthouse|maisonette|büro|gewerbe|lager|praxis|bauland|baugrundstück|stellplatz)", re.I)


def is_house(title, text=""):
    t = re.sub(r"einliegerwohnung", "", title, flags=re.I)
    if NOHOUSE.search(t) and not STRONG.search(t): return False
    return bool(HOUSE.search(t) or STRONG.search(text))


def get(url):
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
        except requests.exceptions.SSLError:
            r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
        if r.status_code in (429, 503) and attempt < 2:
            time.sleep(15 * (attempt + 1)); continue
        r.raise_for_status()
        return r.text


def resolve_site(profile):
    """Jacasa profile pages carry a 'zur Webseite' link to the agent's own site."""
    for a in BeautifulSoup(get(profile), "html.parser").find_all("a", href=True):
        if "zur webseite" in a.get_text(" ", strip=True).lower() and a["href"].startswith("http"):
            return htmllib.unescape(a["href"].strip()).split("?")[0]
    return None


TECH = {"onOffice": r"onoffice", "FlowFact": r"flowfact", "Propstack": r"propstack", "immosolve": r"immosolve",
        "Immowelt": r"immowelt\.de", "ImmoScout24": r"immobilienscout24\.de", "OpenImmo": r"openimmo"}
SOLD = re.compile(r"\b(verkauft|vermietet)\b", re.I)


def fetch_pages(url, browser):
    return render(url) if browser else [(get(url), url)]


def crawl_agent(name, site, browser=False):
    host = urlparse(site).netloc.lower().removeprefix("www.")
    home_parts = fetch_pages(site, browser)
    pages = [site]
    for text, base in home_parts[:1]:
        for a in BeautifulSoup(text, "html.parser").find_all("a", href=True):
            u = urljoin(site, a["href"]).split("#")[0]
            pu = urlparse(u)
            if pu.scheme not in ("http", "https") or pu.netloc.lower().removeprefix("www.") != host: continue
            label = a.get_text(" ", strip=True).lower() + " " + pu.path.lower()
            if SKIP.search(label) or not KEEP.search(label): continue
            if u not in pages: pages.append(u)
    pages = pages[:(6 if browser else AGENT_MAX_PAGES)]
    rows, seen, tech, frames = [], set(), set(), set()
    for pg in pages:
        try: parts = home_parts if pg == site else fetch_pages(pg, browser)
        except Exception: continue
        for text, base in parts:
            low = text.lower()
            tech |= {k for k, rx in TECH.items() if re.search(rx, low)}
            frames |= set(re.findall(r"<iframe[^>]+src=[\"']https?://([^/\"']+)", low))
            for g in p_cards(text, base):
                if g["url"] in seen or SOLD.search(g.get("_text", "")): continue
                seen.add(g["url"]); rows.append(g)
        if not browser: time.sleep(1.5)
    out, dropped = [], []
    for g in rows:
        title, t = g.get("title", ""), g.get("_text", "")
        if not is_house(title, t):
            dropped.append(title[:45]); continue
        g["mode"] = "rent" if (g.get("price") or 0) < 6000 else "buy"
        g["_agent"] = True
        out.append(g)
    info = f"pages={len(pages)}, cards={len(rows)}"
    if not out and dropped: info += ", not houses: " + " | ".join(dropped[:3])
    if tech: info += ", mentions: " + "/".join(sorted(tech))
    if frames: info += ", iframes: " + ", ".join(sorted(frames)[:3])
    return out, info


def collect_agents(state):
    sites, rows, t0 = state.setdefault("_sites", {}), [], time.time()
    for ag in AGENTS:
        name, site = ag["name"], ag.get("site") or sites.get(ag["name"])
        if not site and ag.get("profile"):
            try: site = resolve_site(ag["profile"])
            except Exception as e: print(f"[agent] {name}: could not read profile ({e})")
        if not site:
            print(f"[agent] {name}: no website found"); continue
        sites[name] = site
        got, info, mode = [], "", "plain"
        if not ag.get("browser"):
            try: got, info = crawl_agent(name, site)
            except Exception as e: info = f"FAILED ({str(e)[:100]})"
        if not got and USE_BROWSER and time.time() - t0 < AGENT_BROWSER_BUDGET:
            try:
                got2, info2 = crawl_agent(name, site, browser=True)
                got, info, mode = got2, (info + " -> " if info else "") + info2, "browser"
            except Exception as e:
                info += f" -> browser failed ({str(e)[:80]})"
        print(f"[agent] {name} ({site}): {len(got)} house listings [{mode}] ({info})")
        for g in got: g["source"] = name
        rows += got
    return rows


def keep(r):
    if r.get("_agent") and not r.get("address"): return True
    hay = (r.get("address", "") + " " + r.get("title", "") + " " + r.get("_text", "")).lower()
    if r.get("_agent") and re.search(r"\b4639[579]\b", hay): return True   # Bocholt postcodes
    return not hay.strip() or any(c in hay for c in CITIES)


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
            if not any(x["source"] == l["source"] or x["url"] == l["url"] for x in o["links"]):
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
    agent_rows = collect_agents(state)
    for mode in ("buy", "rent"):
        raw = []
        for src in (s for s in SOURCES if s["mode"] == mode and s.get("enabled") and not s["url"].startswith("PASTE")):
            try:
                rows = scrape(src)
                if src.get("browser") and USE_BROWSER:
                    have = {r["url"] for r in rows}
                    try: rows += [r for r in scrape_browser(src) if r["url"] not in have]
                    except Exception as e: print("   [browser] failed:", str(e)[:100])
                if src.get("houses_only"):
                    rows = [r for r in rows if is_house(r.get("title", ""), r.get("_text", ""))]
                print(f"[{mode}] {src['name']}: {len(rows)} listings")
            except Exception as e:
                print(f"[{mode}] {src['name']}: FAILED ({e})"); continue
            for r in rows: r["source"] = src["name"]
            raw += rows
            time.sleep(3)
        raw += [dict(r) for r in agent_rows if r["mode"] == mode]
        raw = [r for r in raw if keep(r)]
        final = merge(raw)
        for l in final:
            l["id"] = hashlib.sha1(keys(l)[0].encode()).hexdigest()[:10]
            l["first_seen"] = state.setdefault(mode + l["id"], TODAY)
            l["is_new"] = l["first_seen"] == TODAY
            for k in ("_text", "_agent", "mode"): l.pop(k, None)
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
    close_browser()
    (ROOT / "docs" / "index.html").write_text(
        '<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
        '<title>Bocholt houses</title><body style="font:18px system-ui;max-width:30rem;margin:4rem auto;padding:0 1rem">'
        '<h1>Houses in Bocholt</h1><p><a href="buy/">Buy</a> · <a href="rent/">Rent</a></p>')
    state_path.write_text(json.dumps(state, indent=0))


if __name__ == "__main__":
    main()
