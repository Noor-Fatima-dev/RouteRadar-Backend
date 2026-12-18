"""Turn the route list into stops with coordinates.

Usage (from the project root):
    python scripts/geocode_stops.py routes.txt            # looks stops up on OpenStreetMap (about 1 per second)
    python scripts/geocode_stops.py routes.txt --dry-run  # only checks that your file parses, no internet

Input: routes.txt, the table you pasted (tab separated: number, route name, stops). Header line is fine.
Output (in app/data/):
    routes.json       route name + ordered stop names (the stop names are unique per route)
    stops.csv         name, lat, lng, status, found_as   -> open it in Excel and review it
    .geocode_cache.json  remembers results, so re-running is quick and safe to stop and resume
"""
import csv
import json
import re
import sys
import time
from pathlib import Path

import httpx

CONTACT = "your-email@example.com"  # CHANGE THIS: OpenStreetMap asks you to identify yourself
OUT = Path("app/data")
CACHE = OUT / ".geocode_cache.json"
# A box around Lahore (left, top, right, bottom) so a name can't match a place in another city
VIEWBOX = "74.15,31.70,74.55,31.35"


def parse(path: str):
    routes, seen_dupes = [], []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        cols = line.split("\t")
        if len(cols) < 3 or not cols[0].strip().isdigit():
            continue  # header or blank line
        english = re.search(r"[A-Za-z].*", cols[1])  # route name is Urdu then English: keep the English part
        name = english.group(0).strip() if english else cols[1].strip()
        stops, count = [], {}
        for raw in cols[2].split(","):
            s = re.sub(r"\s+", " ", raw).strip()
            if not s:
                continue
            count[s.lower()] = count.get(s.lower(), 0) + 1
            if count[s.lower()] > 1:  # same stop twice in one route: our rule is "no repeats", so rename it
                seen_dupes.append((name, s))
                s = f"{s} ({count[s.lower()]})"
            stops.append(s)
        routes.append({"number": int(cols[0]), "name": name, "stops": stops})
    return routes, seen_dupes


def lookup(client: httpx.Client, name: str):
    base = re.sub(r"\s*\(\d+\)$", "", name)  # "Ferozepur Road (2)" is searched as "Ferozepur Road"
    r = client.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": f"{base}, Lahore", "format": "jsonv2", "limit": 1, "viewbox": VIEWBOX, "bounded": 1},
        headers={"User-Agent": f"uet-bus-tracker-student-project ({CONTACT})"},
        timeout=30,
    )
    r.raise_for_status()
    hit = r.json()
    if not hit:
        return {"lat": "", "lng": "", "status": "missing", "found_as": ""}
    return {"lat": round(float(hit[0]["lat"]), 6), "lng": round(float(hit[0]["lon"]), 6), "status": "check", "found_as": hit[0]["display_name"][:90]}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    dry = "--dry-run" in sys.argv
    routes, dupes = parse(sys.argv[1])
    names = list(dict.fromkeys(s for r in routes for s in r["stops"]))  # unique stop names, original order
    print(f"{len(routes)} routes, {len(names)} unique stops.")
    for route, stop in dupes:
        print(f"  note: '{stop}' appears twice in {route}; the second one was renamed '(2)'.")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "routes.json").write_text(json.dumps(routes, indent=2, ensure_ascii=False), encoding="utf-8")
    if dry:
        return print("Dry run: routes.json written, no lookups made.")

    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    with httpx.Client() as client:
        for i, name in enumerate(names, 1):
            if name not in cache:
                try:
                    cache[name] = lookup(client, name)
                except httpx.HTTPError as e:
                    print(f"  network problem on '{name}': {e}. Run the script again to resume.")
                    break
                CACHE.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
                time.sleep(1.1)  # OpenStreetMap's rule: at most 1 request per second
            print(f"[{i}/{len(names)}] {name}: {cache[name]['status']}")
    with open(OUT / "stops.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["name", "lat", "lng", "status", "found_as"])
        w.writeheader()
        for n in names:
            w.writerow({"name": n, **cache.get(n, {"lat": "", "lng": "", "status": "missing", "found_as": ""})})
    missing = sum(1 for n in names if cache.get(n, {}).get("status", "missing") == "missing")
    print(f"Done. {len(names) - missing} found, {missing} missing. Review app/data/stops.csv.")


if __name__ == "__main__":
    main()