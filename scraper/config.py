# ============================================================
#  Bocholt house listings - settings
# ============================================================

# Towns to keep. To widen the search add e.g. "rhede", "isselburg", "hamminkeln", "borken".
CITIES = ["bocholt"]

# Use a real browser (Playwright) where plain downloading finds nothing, and for JS-paged portals.
USE_BROWSER = True

# Max. number of result pages read per source.
MAX_PAGES = 10

# ------------------------------------------------------------
#  Portals and aggregators
#  "mode": "buy" or "rent"   "enabled": False switches a source off
#  "page_param": URL parameter(s) tried for page 2, 3, ... (the "next page" link is tried first)
# ------------------------------------------------------------
SOURCES = [
    # --- Immowelt ---
    {"name": "Immowelt", "mode": "buy", "enabled": True, "browser": True, "page_param": ["page", "sp"],
     "url": "https://www.immowelt.de/suche/kaufen/haus/nordrhein-westfalen/bocholt-46395/ad08de2281"},
    {"name": "Immowelt", "mode": "rent", "enabled": True, "browser": True, "page_param": ["page", "sp"],
     "url": "https://www.immowelt.de/suche/mieten/haus/nordrhein-westfalen/bocholt-46395/ad08de2281"},

    # --- Immosuchmaschine ---
    {"name": "Immosuchmaschine", "mode": "buy", "enabled": True, "browser": True, "page_param": ["page", "seite", "p"],
     "url": "https://www.immosuchmaschine.de/g/46395-bocholt/haus-kaufen"},
    {"name": "Immosuchmaschine", "mode": "rent", "enabled": True, "browser": True,
     "url": "https://www.immosuchmaschine.de/g/46395-bocholt/haus-mieten"},

    # --- Kleinanzeigen ---
    {"name": "Kleinanzeigen", "mode": "buy", "enabled": True,
     "url": "https://www.kleinanzeigen.de/s-haus-kaufen/bocholt/k0c208l1847"},
    # Houses for rent are listed inside "Mietwohnungen", so we search by keyword and keep houses only.
    {"name": "Kleinanzeigen", "mode": "rent", "enabled": True, "houses_only": True,
     "url": "https://www.kleinanzeigen.de/s-wohnung-mieten/bocholt/haus-mieten/k0c203l1847"},
    {"name": "Kleinanzeigen", "mode": "rent", "enabled": True, "houses_only": True,
     "url": "https://www.kleinanzeigen.de/s-wohnung-mieten/bocholt/einfamilienhaus/k0c203l1847"},

    # --- Blocked from GitHub's servers (HTTP 401), so switched off ---
    {"name": "ImmoScout24", "mode": "buy", "enabled": False,
     "url": "https://www.immobilienscout24.de/Suche/de/nordrhein-westfalen/borken-kreis/bocholt/haus-kaufen"},
    {"name": "ImmoScout24", "mode": "rent", "enabled": False,
     "url": "https://www.immobilienscout24.de/Suche/de/nordrhein-westfalen/borken-kreis/bocholt/haus-mieten"},
    {"name": "Nestoria", "mode": "buy", "enabled": False, "page_param": "page",
     "url": "https://www.nestoria.de/haus/kaufen/bocholt"},
    {"name": "Nestoria", "mode": "rent", "enabled": False, "page_param": "page",
     "url": "https://www.nestoria.de/haus/mieten/bocholt"},
]

# Narrower searches: each returns a different top batch, duplicates are merged afterwards.
_IW = "https://www.immowelt.de/suche/{mode}/haus/{f}nordrhein-westfalen/bocholt-46395/ad08de2281"
for _f in ["einfamilienhaus/", "mit-keller/", "mit-garten/", "mit-parkplatz/", "renovierungsbeduerftig/"]:
    SOURCES.append({"name": "Immowelt", "mode": "buy", "enabled": True, "url": _IW.format(mode="kaufen", f=_f)})
SOURCES.append({"name": "Immowelt", "mode": "rent", "enabled": True, "url": _IW.format(mode="mieten", f="einfamilienhaus/")})
for _t in ["einfamilienhaus", "doppelhaushaelfte", "reihenhaus", "mehrfamilienhaus"]:
    SOURCES.append({"name": "Immosuchmaschine", "mode": "buy", "enabled": True, "page_param": ["page", "seite", "p"],
                    "browser": _t in ("einfamilienhaus", "doppelhaushaelfte"),
                    "url": f"https://www.immosuchmaschine.de/g/46395-bocholt/{_t}-kaufen"})

# ------------------------------------------------------------
#  Estate agents in Bocholt
#  "site":    the agent's own website
#  "profile": a Jacasa page; the scraper reads the agent's website from its "zur Webseite" link
#  Houses only; buy/rent is decided by price (under 6,000 EUR = rent).
#  Removed: Hüls and Küppers & Kalter (their servers refuse GitHub), Edith Riedel and Immobilien Deppe (their own websites are offline); m² Immobilien = M-Quadrat.
# ------------------------------------------------------------
AGENTS = [
    {"name": "B. Tenbeck", "site": "https://tenbeck.de"},
    {"name": "Simon Vos Immobilien", "site": "https://www.simonvos.de"},
    {"name": "M-Quadrat Immobilien", "site": "https://m-quadrat-immobilien.de/"},
    {"name": "Tenhofen Immobilien", "site": "http://www.flaechenvermittlung.de/"},
    {"name": "André Melis Immobilien", "site": "https://www.melis-immobilien.de/"},
    {"name": "Meyering Immobilienkonzepte", "profile": "https://www.jacasa.de/immobilienmakler/meyering-immobilienkonzepte-bocholt"},
    {"name": "Max Stellmach real estate", "profile": "https://www.jacasa.de/immobilienmakler/max-stellmach-real-estate-bocholt"},
    {"name": "Volksbank Immobilien", "profile": "https://www.jacasa.de/immobilienmakler/volksbank-bocholt"},
    {"name": "VON POLL Bocholt", "profile": "https://www.jacasa.de/immobilienmakler/von-poll-immobilien-bocholt"},
    {"name": "UNLAND Immobilien", "profile": "https://www.jacasa.de/immobilienmakler/unland-immobilien-bvfi-regionaldirektion-bocholt"},
    {"name": "Sparkasse Immobilien", "profile": "https://www.jacasa.de/immobilienmakler/sparkasse-immobilien-bocholt"},
    {"name": "Pätzold & Tünte", "profile": "https://www.jacasa.de/immobilienmakler/immobilien-paetzold-hausmeisterservice-tuente-bocholt"},
    {"name": "Barking Immobilien", "profile": "https://www.jacasa.de/immobilienmakler/barking-immobilien-bocholt"},
    {"name": "Booms Immobilien", "profile": "https://www.jacasa.de/immobilienmakler/booms-immobilien-bocholt"},
    {"name": "GRENZLAND Immobilien", "profile": "https://www.jacasa.de/immobilienmakler/grenzland-immobilien-bocholt"},
    {"name": "Heselhaus und Partner", "profile": "https://www.jacasa.de/immobilienmakler/heselhaus-und-partner-bocholt"},
    {"name": "LBS Immobilien", "profile": "https://www.jacasa.de/immobilienmakler/lbs-immobilien-bocholt"},
    {"name": "Löwe Immobilien", "profile": "https://www.jacasa.de/immobilienmakler/loewe-immobilien-bocholt"},
    {"name": "Steinkamp Immobilien", "profile": "https://www.jacasa.de/immobilienmakler/steinkamp-immobilien-bocholt"},
]
