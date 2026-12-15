#!/usr/bin/env python3
"""Publish the single React site and compatibility redirects (no second site)."""
from __future__ import annotations
import hashlib
import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REACT = ROOT / "web/dist"
SITE = ROOT / "site"
STAGE = ROOT / ".pages-stage"
BASE = "/italy-family-trip-2026/"
sys.path.insert(0, str(ROOT / "scripts"))
from trip_app import build_data
from render_documents import build_documents

def redirect_html(destination: str, mode: str = "") -> str:
    # Map old anchors and query parameters into the React route.
    script = """
const base = %s, route = %s, mode = %s;
const params = new URLSearchParams(location.search);
let target = base + route;
if (mode === 'map') {
  const date = params.get('date');
  const region = params.get('region');
  target = base + (region ? '?region=' + encodeURIComponent(region) : '') + '#/map'
    + (date && /^\\d{4}-\\d{2}-\\d{2}$/.test(date) ? '/' + date : '');
} else if (mode === 'restaurants') {
  target += location.search;
} else if (mode === 'home') {
  const date = params.get('date');
  const view = params.get('view');
  if (view === 'map') target = base + '#/map' + (date && /^\\d{4}-\\d{2}-\\d{2}$/.test(date) ? '/' + date : '');
  else if (date && /^\\d{4}-\\d{2}-\\d{2}$/.test(date)) target = base + '#/day/' + date;
} else if (route.startsWith('#/docs/') && location.hash.length > 1) {
  target += '/' + location.hash.slice(1);
}
location.replace(target);
""" % (json.dumps(BASE), json.dumps(destination), json.dumps(mode))
    fallback = html.escape(BASE + destination, quote=True)
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            '<meta name="robots" content="noindex"><title>여행수첩 이동</title>'
            f'<script>{script}</script></head><body><a href="{fallback}">새 여행수첩 열기</a></body></html>')

def check_before_publish():
    required = ("index.html", "data/trip-data.json", "data/reservations.json",
                "data/documents.json", "photos/positano.jpg", "sw.js", "manifest.webmanifest",
                "assets/journey/icon-192.png", "assets/journey/icon-512.png",
                "assets/map/restaurants.html", "assets/map/restaurants.js",
                "assets/map/restaurants.css", "assets/map/restaurants.json", "assets/map/places.geojson")
    for name in required:
        path = REACT / name
        if not path.is_file() or not path.stat().st_size:
            raise SystemExit(f"Missing build output: {name}")
    trip = json.loads((REACT / "data/trip-data.json").read_text(encoding="utf-8"))
    if trip != build_data(ROOT) or len(trip["days"]) != 11:
        raise SystemExit("Trip data is stale or incomplete")
    meal_photos = json.loads((ROOT / 'web/src/meal-photos.json').read_text(encoding='utf-8'))
    for key in meal_photos['photos']:
        thumbnail = REACT / 'photos' / 'sm' / (key + '.jpg')
        if not thumbnail.is_file() or not thumbnail.stat().st_size:
            raise SystemExit(f'Missing restaurant thumbnail: {key}')
    docs = json.loads((REACT / "data/documents.json").read_text(encoding="utf-8"))
    if docs != build_documents(ROOT):
        raise SystemExit("Document data is stale")
    reservations = json.loads((REACT / "data/reservations.json").read_text(encoding="utf-8"))
    if not reservations.get("intro") or not reservations.get("sections"):
        raise SystemExit("Reservation data missing")
    if BASE + "assets/" not in (REACT / "index.html").read_text(encoding="utf-8"):
        raise SystemExit("Vite base does not target project root")

def render_pwa_worker() -> None:
    """Generate an offline shell cache from the exact Vite build output.

    Hashed JS/CSS must be precached on the first installation, because the app
    loads them before service worker registration.
    """
    files = sorted(
        p for p in REACT.rglob("*")
        # Web-font subsets are cached at runtime on first use (only the subsets a
        # page needs), instead of precaching every Korean unicode-range file.
        if p.is_file() and p.name != "sw.js" and p.suffix != ".woff2"
    )
    paths = ["./"] + [p.relative_to(REACT).as_posix() for p in files]
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(REACT).as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    version = digest.hexdigest()[:16]

    source = (REACT / "sw.js").read_text(encoding="utf-8")
    if source.count("__VERSION__") != 1 or source.count("__PRECACHE__") != 1:
        raise SystemExit("Pages promotion blocked: malformed service-worker template")
    worker = source.replace("__VERSION__", version).replace(
        "__PRECACHE__", json.dumps(paths, ensure_ascii=False, separators=(",", ":"))
    )
    (STAGE / "sw.js").write_text(worker, encoding="utf-8")
    print(f"PWA shell: {len(paths)} URLs cached; build version {version}")


def publish():
    check_before_publish()
    if STAGE.exists():
        shutil.rmtree(STAGE)
    shutil.copytree(REACT, STAGE)
    render_pwa_worker()
    routes = {
        "itinerary": ("#/docs/itinerary", ""), "checklist": ("#/docs/checklist", ""),
        "accommodation": ("#/docs/accommodation", ""), "rome": ("#/docs/rome", ""),
        "naples": ("#/docs/naples", ""), "day-trips": ("#/docs/day-trips", ""),
        "decisions": ("#/docs/decisions", ""), "reservations": ("#/reservations", ""),
        "map": ("#/map", "map"), "restaurants": ("#/restaurants", "restaurants"),
    }
    redirects = {"preview/index.html": ("#/", "home"), "legacy/index.html": ("#/", "home"),
                 "assets/map/map.html": ("#/map", "map"),
                 "legacy/assets/map/map.html": ("#/map", "map"),
                 "legacy/assets/map/restaurants.html": ("#/restaurants", "restaurants")}
    for name, target in routes.items():
        redirects[name + "/index.html"] = target
        redirects["legacy/" + name + "/index.html"] = target
    for name, (route, mode) in redirects.items():
        path = STAGE / name
        if path.exists():
            raise SystemExit(f"Redirect collision: {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(redirect_html(route, mode), encoding="utf-8")
    # Retire the previous /legacy/ registration on its next update. Never delete
    # caches belonging to other apps; the root React worker owns its own cache.
    (STAGE / "legacy/sw.js").write_text(
        "self.addEventListener('install',()=>self.skipWaiting());"
        "self.addEventListener('activate',e=>e.waitUntil((async()=>{"
        "await self.registration.unregister();"
        "for(const client of await self.clients.matchAll({type:'window'})){"
        "if(client.url.startsWith(self.registration.scope)) await client.navigate(client.url);"
        "}})()));", encoding="utf-8")
    if SITE.exists():
        shutil.rmtree(SITE)
    STAGE.rename(SITE)
    print(f"React Pages published; {len(redirects)} compatibility redirects")

if __name__ == "__main__":
    publish()
