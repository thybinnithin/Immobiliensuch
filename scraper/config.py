# Towns to keep. Add "rhede", "isselburg", "hamminkeln" to widen the search area.
CITIES = ["bocholt"]

# One entry per (source, mode). If a source shows 0 listings in the Actions log,
# open the search on that site in your browser, set your filters, and paste the
# resulting URL here. Set "enabled": False to switch a source off.
SOURCES = [
    {"name": "Immowelt", "mode": "buy",
     "url": "https://www.immowelt.de/suche/bocholt/haeuser/kaufen", "enabled": True},
    {"name": "Immowelt", "mode": "rent",
     "url": "https://www.immowelt.de/suche/bocholt/haeuser/mieten", "enabled": True},
    {"name": "ImmoScout24", "mode": "buy",
     "url": "https://www.immobilienscout24.de/Suche/de/nordrhein-westfalen/borken-kreis/bocholt/haus-kaufen", "enabled": True},
    {"name": "ImmoScout24", "mode": "rent",
     "url": "https://www.immobilienscout24.de/Suche/de/nordrhein-westfalen/borken-kreis/bocholt/haus-mieten", "enabled": True},
    # Kleinanzeigen: paste your own search URL (category "Häuser zum Kauf" / "Häuser zur Miete", location Bocholt)
    {"name": "Kleinanzeigen", "mode": "buy", "url": "PASTE_URL_HERE", "enabled": True},
    {"name": "Kleinanzeigen", "mode": "rent", "url": "PASTE_URL_HERE", "enabled": True},
    # Local agents / banks with plain HTML or JSON-LD pages can be added the same way.
]
MAX_PAGES = 3
