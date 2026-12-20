# Towns to keep. Add "rhede", "isselburg", "hamminkeln" to widen the search area.
CITIES = ["bocholt", "rhede", "isselburg", "hamminkeln", "borken"]
MAX_PAGES = 10

# "page_param": name of the site's page-number URL parameter (for results over several pages).
# Set "enabled": False to switch a source off.
SOURCES = [
    # --- Immowelt ---
    {"name": "Immowelt", "mode": "buy", "enabled": True, "page_param": ["page", "sp"],
     "url": "https://www.immowelt.de/suche/kaufen/haus/nordrhein-westfalen/bocholt-46395/ad08de2281"},
    {"name": "Immowelt", "mode": "rent", "enabled": True, "page_param": ["page", "sp"],
     "url": "https://www.immowelt.de/suche/mieten/haus/nordrhein-westfalen/bocholt-46395/ad08de2281"},
    {"name": "Immowelt", "mode": "buy", "enabled": False,
     "url": "https://www.immowelt.de/suche/bocholt/haeuser/kaufen"},
    {"name": "Immowelt", "mode": "rent", "enabled": False,
     "url": "https://www.immowelt.de/suche/bocholt/haeuser/mieten"},
    # --- Aggregators ---
    {"name": "Immosuchmaschine", "mode": "buy", "enabled": True,
     "url": "https://www.immosuchmaschine.de/g/46395-bocholt/haus-kaufen"},
    {"name": "Immosuchmaschine", "mode": "rent", "enabled": True,
     "url": "https://www.immosuchmaschine.de/g/46395-bocholt/haus-mieten"},
    {"name": "Nestoria", "mode": "buy", "enabled": False, "page_param": "page",
     "url": "https://www.nestoria.de/haus/kaufen/bocholt"},
    {"name": "Nestoria", "mode": "rent", "enabled": False, "page_param": "page",
     "url": "https://www.nestoria.de/haus/mieten/bocholt"},
    # --- Kleinanzeigen: paste your own search URL (Haeuser zum Kauf / zur Miete, Ort Bocholt) ---
    {"name": "Kleinanzeigen", "mode": "buy", "enabled": True, "url": "https://www.kleinanzeigen.de/s-haus-kaufen/46397/c208l1850"},
    {"name": "Kleinanzeigen", "mode": "rent", "enabled": True, "url": "https://www.kleinanzeigen.de/s-wohnung-mieten/46397/c203l1850"},
    # --- Nestoria and ImmoScout24 block GitHub's servers (HTTP 401), so it is off ---
    {"name": "ImmoScout24", "mode": "buy", "enabled": False,
     "url": "https://www.immobilienscout24.de/Suche/de/nordrhein-westfalen/borken-kreis/bocholt/haus-kaufen"},
    {"name": "ImmoScout24", "mode": "rent", "enabled": False,
     "url": "https://www.immobilienscout24.de/Suche/de/nordrhein-westfalen/borken-kreis/bocholt/haus-mieten"},
]
_IW = "https://www.immowelt.de/suche/{mode}/haus/{f}nordrhein-westfalen/bocholt-46395/ad08de2281"
for f in ["einfamilienhaus/", "mit-keller/", "mit-garten/", "mit-parkplatz/", "renovierungsbeduerftig/"]:
    SOURCES.append({"name": "Immowelt", "mode": "buy", "enabled": True, "url": _IW.format(mode="kaufen", f=f)})
SOURCES.append({"name": "Immowelt", "mode": "rent", "enabled": True, "url": _IW.format(mode="mieten", f="einfamilienhaus/")})
for t in ["einfamilienhaus", "doppelhaushaelfte", "reihenhaus", "mehrfamilienhaus"]:
    SOURCES.append({"name": "Immosuchmaschine", "mode": "buy", "enabled": True,
                    "url": f"https://www.immosuchmaschine.de/g/46395-bocholt/{t}-kaufen"})
