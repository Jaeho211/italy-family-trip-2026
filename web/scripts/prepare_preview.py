#!/usr/bin/env python3
"""Prepare React data directly from the authoritative Markdown and GeoJSON.

Tourist photos use freely licensed Wikimedia Commons files. Restaurant photos
also include curated public-source photos with unverified reuse rights, by the
owner's explicit request (see web/PHOTO_CREDITS.md). No runtime hotlinks.
"""
import argparse
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
import markdown
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
sys.path.insert(0, str(ROOT / "scripts"))
from trip_app import build_data
from render_documents import build_documents
PHOTOS = {
    "rome": "Colosseum, Rome.jpg",
    # Distinct date covers: never repeat a same-day stop photograph.
    "leonardo-express": "Leonardo Express trains at Fiumicino Station.jpg",
    "plebiscito-cover": "Piazza del Plebiscito (Naples).jpg",
    "gregorio-street-cover": "Napoli, Via San Gregorio Armeno.jpg",
    "pantheon-cover": "Pantheon, Rome, from the front.jpg",
    "gianicolo-cover": "Panorama di Roma.jpg",
    "colosseum-cover": "Colosseum of Rome, Italy.jpg",
    "pantheon": "Façade of the Pantheon, Rome, Italy.jpg",
    "vatican": "Saint Peter Basilica Rome.jpg",
    "civita": "Civita di Bagnoregio aerial panorama. June 2024.jpg",
    "trevi": "Trevi Fountain (Unsplash).jpg",
    "plebiscito": "San Francesco di Paola, Naples, 18 Feb 2018.jpg",
    "toledo": "Toledo (Metropolitana di Napoli L1).jpg",
    "trastevere": "Piazza di Santa Maria - Trastevere - Rome, Italy - DSC00438.jpg",
    "positano": "Positano, Italy (Unsplash).jpg",
    "amalfi": "Amalfi Coast, Amalfi, Italy (Unsplash a2-FEzCN84Q).jpg",
    "pompeii": "Composition ruins Pompeii.jpg",
    "pompeii-forum": "Forum (Pompeii) and the Vesuvio.jpg",
    "ravello": "Villa Rufolo - 01.jpg",
    "termini": "Roma Termini - Platform 01.jpg",
    "gregorio": "Via San Gregorio Armeno.jpg",
    "navona": "Piazza Navona Roma (15528474152).jpg",
    "vatican-museums": "Museo Chiaramonti - Vatican Museums - DSC00667.jpg",
    "orvieto-duomo": "Facade of Duomo di Orvieto7474.jpg",
    "spanish-steps": "Spanish Steps 2014.jpg",
    "forum": "Forum Romanum (9809573253).jpg",
    "napoli-centrale": "Napoli Centrale Station Entrance 01.jpg",
    "praiano": "View of Praiano from the sea, 2010.jpg",
    "sant-angelo": "Castel Sant'Angelo at dusk, Rome, Italy.jpg",
    "orvieto": "Another aerial perspective of Orvieto to reveal its flat summit on a large butte of volcanic tuff.jpg",
    "galleria-umberto": "Umberto-1-Roof.jpg",
    "sant-elmo": "Sant'Elmo e San Martino Napoli3.jpg",
    "pozzo-patrizio": "Pozzo san patrizio orvieto.JPG",
    # 2026-11-25: photographs for multi-place steps and map places.
    "duomo-napoli": "Cathedral (Naples) - Interior 222.jpg",
    "spaccanapoli": "View of Spaccanapoli and the Centro Direzionale from Castel Sant'Elmo, Naples, 2010.jpg",
    "santa-chiara": "Naples - Santa Chiara - Cloitre - Banc.jpg",
    "gesu-nuovo": "Gesùnuovo.JPG",
    "via-toledo": "Palazzi di via Toledo.jpg",
    "toledo-escalator": "Toledo Station Mezzanine 01.jpg",
    "castel-dell-ovo": "Castel dell'Ovo (Naples) 02.jpg",
    "costanzi": "Teatro dell'Opera, Roma.jpg",
    "navona-fountain": "0 Piazza Navone - Fontana dei Fiumi (1).JPG",
    "campo-fiori": "Piazza Farnese y Campo de' Fiori 36.jpg",
    "conciliazione": "View along Via della Conciliazione.jpg",
    "ponte-sant-angelo": "Castel Sant'Angelo, Rome, from the Ponte Sant'Angelo.jpg",
    "trinita": "0 L'église de la Trinità dei Monti à Rome 2.JPG",
    "pincio": "Rome (26432070296).jpg",
    "popolo": "Piazza del Popolo 2023.jpg",
    "forum-arch": "Forum Romanum through Arch of Septimius Severus Forum Romanum Rome.jpg",
    "palatine": "Palatine Hill from Circus Maximus Rome.jpg",
    "gianicolo": "Blick vom Gianicolo 1.jpg",
    "acqua-paola": "Fontana dell'Acqua Paola, 1608-12. Roma, sul Gianicolo -FG1.jpg",
    "santa-maria-trastevere": "Santa Maria in Trastevere 14.jpg",
    "ponte-sisto": "Images from Roma Project 10.jpg",
    # CC BY-SA (allowed from 2026-11-25 for places without CC0/CC BY photos).
    "via-chiaia": "Neapol via chiaia przy numerze 56.jpg",
    "san-carlo": "Napoli - Teatro San CarloFacciata.jpg",
    "palazzo-reale": "Facciata del Palazzo Reale, Napoli.jpg",
    "repubblica": "Fountain of the Naiads, Piazza della Repubblica, Rome.jpg",
    "santa-maria-angeli": "Rom, die Kirche S. Maria degli Angeli e dei Martiri, Innenansicht.JPG",
    "santa-maria-maggiore": "Santa Maria Maggiore Nave.jpg",
}

FORUM_GUIDE = json.loads((WEB / 'src/forum-guide.json').read_text(encoding='utf-8'))
for entry in FORUM_GUIDE:
    key = entry['file']
    if not all(entry.get(k) for k in ('filename', 'alt', 'title', 'description', 'source', 'author', 'license', 'licenseUrl')):
        raise ValueError(f'Incomplete Forum guide photo: {key}')
    if not entry['source'].startswith('https://commons.wikimedia.org/wiki/File:'):
        raise ValueError(f'Invalid Forum guide photo source: {key}')
    if entry.get('existing'):
        if PHOTOS.get(key) != entry['filename']:
            raise ValueError(f'Existing Forum guide photo mismatch: {key}')
    else:
        if key in PHOTOS:
            raise ValueError(f'Duplicate Forum guide photo key: {key}')
        PHOTOS[key] = entry['filename']

MEAL_PHOTO_REGISTRY = json.loads((WEB / 'src/meal-photos.json').read_text(encoding='utf-8'))
for key, entry in MEAL_PHOTO_REGISTRY['photos'].items():
    if entry.get('existing'):
        if PHOTOS.get(key) != entry['filename']:
            raise ValueError(f'Existing meal photo mismatch: {key}')
    else:
        if key in PHOTOS:
            raise ValueError(f'Duplicate meal photo key: {key}')
        PHOTOS[key] = entry['filename']

FULL_WIDTH = 1600   # hero/feature photographs
SMALL_BOX = 640     # thumbnails in step strips, map popups and the place list
PHOTO_CACHE = ROOT / '.cache/travel-photos'
PHOTO_CACHE_VERSION = 1  # Bump when changing photo encoding/processing semantics.

USER_AGENT = "ItalyFamilyFieldNotes/0.2 (https://github.com/Jaeho211/italy-family-trip-2026)"


def get_bytes(url, limit=10_000_000):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json,image/jpeg,*/*"})
    with urllib.request.urlopen(request, timeout=40) as response:
        payload = response.read(limit + 1)
        if len(payload) > limit:
            raise RuntimeError(f"Remote photo exceeds size limit: {url}")
        return payload


def fetch_photo(key, filename, dst):
    title = "File:" + filename
    query = urllib.parse.urlencode({
        "action": "query", "format": "json", "formatversion": "2",
        "prop": "imageinfo", "iiprop": "url|mime",
        "iiurlwidth": "1440", "titles": title,
    })
    endpoint = "https://commons.wikimedia.org/w/api.php?" + query
    normalized = filename.replace(" ", "_")
    digest = hashlib.md5(normalized.encode("utf-8")).hexdigest()
    quoted = urllib.parse.quote(normalized)
    original = f"https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{quoted}"
    thumb_base = f"https://upload.wikimedia.org/wikipedia/commons/thumb/{digest[0]}/{digest[:2]}/{quoted}"
    candidates = []
    try:
        payload = json.loads(get_bytes(endpoint))
        pages = payload.get("query", {}).get("pages", [])
        if pages and pages[0].get("imageinfo"):
            info = pages[0]["imageinfo"][0]
            if info.get("mime") == "image/jpeg":
                candidates.append(info.get("thumburl") or info["url"])
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise  # Respect rate limiting; do not try more paths immediately.
        print(f"{key}: Wikimedia API error ({exc}), trying direct Commons paths")
    except Exception as exc:
        print(f"{key}: Wikimedia API unavailable ({exc}), trying direct Commons paths")
    candidates += [f"{thumb_base}/{width}px-{quoted}" for width in (1280, 960, 500)]
    candidates.append(original)
    errors = []
    for photo_url in dict.fromkeys(candidates):
        try:
            photo = get_bytes(photo_url, limit=20_000_000)
            if not photo.startswith(b"\xff\xd8") or len(photo) < 8000:
                raise RuntimeError("non-JPEG/empty response")
            dst.write_bytes(photo)
            print(f"{key}: {len(photo) // 1024} KiB / {filename}")
            return
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                raise  # Retry later without probing more Wikimedia endpoints.
            errors.append(str(exc)[:100])
        except Exception as exc:
            errors.append(str(exc)[:100])
    raise RuntimeError(f"All Wikimedia image URLs failed for {title}: {errors}")


def validate_place_photos(data):
    """Keep the curated step thumbnails aligned with real travel places and build assets."""
    index = json.loads((WEB / "src/place-photos.json").read_text(encoding="utf-8"))
    places = {str(p["properties"]["sort"]): p["properties"] for p in data["places"]}
    for place_id, entry in index.items():
        place = places.get(place_id)
        if place is None:
            raise SystemExit(f"Photo registry references unknown place ID: {place_id}")
        if place.get("group") == "lodging":
            raise SystemExit(f"Photo registry must not attach a tourist photo to lodging: {place_id}")
        if entry.get("file") not in PHOTOS:
            raise SystemExit(f"Photo registry references missing local photo: {entry}")
        if not isinstance(entry.get("alt"), str) or not entry["alt"].strip():
            raise SystemExit(f"Photo registry missing alt text for place: {place_id}")
        visits = [step for day in data["days"] for step in day["steps"]
                  if int(place_id) in step["places"]]
        if not visits:
            raise SystemExit(f"Photo registry place ID is not part of any itinerary step: {place_id}")
    files = [entry["file"] for entry in index.values()]
    duplicates = sorted({f for f in files if files.count(f) > 1})
    if duplicates:
        raise SystemExit(f"Photo registry reuses one photograph for several places: {duplicates}")
    print(f"Validated {len(index)} itinerary photo mappings")


def validate_day_photos(data):
    """Verify date-specific overview photos match the actual day and local assets."""
    index = json.loads((WEB / "src/day-photos.json").read_text(encoding="utf-8"))
    days = {day["date"]: day for day in data["days"]}
    for date, entry in index.items():
        day = days.get(date)
        if day is None:
            raise SystemExit(f"Overview photo references unknown itinerary date: {date}")
        if entry.get("file") not in PHOTOS:
            raise SystemExit(f"Overview photo references missing local photo: {date}")
        if not all(isinstance(entry.get(field), str) and entry[field].strip()
                   for field in ("alt", "caption")):
            raise SystemExit(f"Overview photo lacks alt/caption: {date}")
        place_id = entry.get("placeId")
        if place_id is not None and not any(place_id in step["places"] for step in day["steps"]):
            raise SystemExit(f"Overview photo place {place_id} is not visited on {date}")
        # The cover may depict a visited place, but never repeat the very photograph
        # shown for any stop of the same day (step cards, photo strips).
        place_photo_index = json.loads((WEB / "src/place-photos.json").read_text(encoding="utf-8"))
        day_place_ids = {pid for step in day["steps"] for pid in step["places"]}
        repeated = [pid for pid in day_place_ids
                    if place_photo_index.get(str(pid), {}).get("file") == entry["file"]]
        if repeated:
            raise SystemExit(f"Overview photo repeats a stop photograph on {date}: {repeated}")
    print(f"Validated {len(index)} date-specific overview photo mappings")


def validate_meal_photos():
    catalog = MEAL_PHOTO_REGISTRY['photos']
    assignments = MEAL_PHOTO_REGISTRY['restaurants']
    # The catalog keeps restaurants of past days, whose suggestions are no longer shown.
    ids = set(json.loads((ROOT / 'docs/assets/journey/meals.json').read_text(encoding='utf-8'))['restaurants'])
    if not set(assignments) <= ids or set(assignments.values()) != set(catalog):
        raise SystemExit('Meal photo coverage mismatch')
    for key, photo in catalog.items():
        if PHOTOS.get(key) != photo['filename'] or photo['kind'] != 'restaurant':
            raise SystemExit(f'Invalid meal photo: {key}')
        if not all(photo.get(field) for field in ('author', 'license', 'licenseUrl', 'source', 'caption')):
            raise SystemExit(f'Missing meal photo credits: {key}')
        if not photo['source'].startswith('https://commons.wikimedia.org/wiki/File:'):
            raise SystemExit(f'Invalid meal photo source: {key}')
        if photo['kind'] == 'restaurant' and list(assignments.values()).count(key) != 1:
            raise SystemExit(f'Restaurant-specific photo shared across candidates: {key}')
    galleries = MEAL_PHOTO_REGISTRY.get('galleries', {})
    if not set(galleries) <= ids or any(not url.startswith('https://') for url in galleries.values()):
        raise SystemExit('Invalid restaurant gallery reference')
    public_photos = MEAL_PHOTO_REGISTRY.get('publicPhotos', {})
    if not set(public_photos) <= ids or set(public_photos) & set(assignments):
        raise SystemExit('Invalid public restaurant photo IDs')
    for rid, photo in public_photos.items():
        if not all(photo.get(k) for k in ('imageUrl', 'source', 'caption', 'publisher')) or photo.get('rights') != 'unverified':
            raise SystemExit(f'Incomplete public restaurant photo: {rid}')
        if not all(urllib.parse.urlsplit(photo[k]).scheme == 'https' and urllib.parse.urlsplit(photo[k]).hostname for k in ('imageUrl', 'source')):
            raise SystemExit(f'Invalid public photo URL: {rid}')
    if len({p['imageUrl'] for p in public_photos.values()}) != len(public_photos):
        raise SystemExit('Public image assigned to multiple restaurants')
    print(f'Validated {len(assignments)} Commons restaurant photos, {len(public_photos)} public photo sources and {len(galleries)} gallery links')


def render_reservation_markdown(value):
    """Render authoritative, repository-maintained Markdown (not user input)."""
    return markdown.markdown(value.strip(), extensions=["attr_list"]).strip()


def build_reservations():
    """Project the four reservation sections into React without duplicating copy."""
    source = (ROOT / "docs/reservations.md").read_text(encoding="utf-8")
    parts = re.split(r"(?m)^##[ \t]+(.+?)\s*$", source)
    if len(parts) < 3 or (len(parts) - 1) % 2:
        raise SystemExit("Cannot parse reservation sections from docs/reservations.md")
    intro = re.sub(r"^# .+\n", "", parts[0], count=1).strip()
    sections = []
    for index in range(1, len(parts), 2):
        title = parts[index].strip()
        raw_section = parts[index + 1]
        items = []
        notes = []
        current = []
        for line in raw_section.splitlines():
            if line.startswith("- "):
                if current:
                    items.append(render_reservation_markdown(" ".join(current)))
                current = [line[2:].strip()]
            elif not line.strip():
                if current:
                    items.append(render_reservation_markdown(" ".join(current)))
                    current = []
            elif current:
                current.append(line.strip())
            else:
                notes.append(line.strip())
        if current:
            items.append(render_reservation_markdown(" ".join(current)))
        if not items:
            raise SystemExit(f"Reservation section has no items: {title}")
        sections.append({
            "id": f"reservation-section-{len(sections) + 1}",
            "title": title,
            "items": items,
            "notes": [render_reservation_markdown(note) for note in notes if note],
        })
    return {"intro": render_reservation_markdown(intro), "sections": sections}


def normalize_photo(full: Path, small: Path):
    """Keep precached photographs light: cap the full image and derive a thumbnail."""
    with Image.open(full) as im:
        im = im.convert("RGB")
        if im.width > FULL_WIDTH:
            im = im.resize((FULL_WIDTH, round(im.height * FULL_WIDTH / im.width)), Image.LANCZOS)
            im.save(full, "JPEG", quality=80, optimize=True, progressive=True)
        if not small.is_file() or small.stat().st_mtime < full.stat().st_mtime:
            im.thumbnail((SMALL_BOX, SMALL_BOX), Image.LANCZOS)
            im.save(small, "JPEG", quality=76, optimize=True, progressive=True)


def photo_cache_file(cache: Path, kind: str, source: str, variant: str) -> Path:
    """Key processed assets by source and processing version, never only display ID."""
    fingerprint = json.dumps(
        [PHOTO_CACHE_VERSION, kind, source, variant, FULL_WIDTH, SMALL_BOX],
        ensure_ascii=False, separators=(',', ':'),
    )
    return cache / (hashlib.sha256(fingerprint.encode('utf-8')).hexdigest() + '.jpg')


def valid_cached_jpeg(path: Path) -> bool:
    """A missing or damaged cache entry must not silently reach production."""
    try:
        with Image.open(path) as image:
            if image.format != 'JPEG' or min(image.size) <= 0:
                return False
            image.verify()
        return True
    except (OSError, ValueError, SyntaxError):
        return False


def prepare_required_photo(key: str, filename: str, out: Path, cache: Path) -> bool:
    """Download only cache misses, keeping Wikimedia rate-limit behavior intact."""
    full = photo_cache_file(cache, 'commons', filename, 'full')
    small = photo_cache_file(cache, 'commons', filename, 'small')
    cache.mkdir(parents=True, exist_ok=True)
    (out / 'sm').mkdir(parents=True, exist_ok=True)
    hit = valid_cached_jpeg(full)
    if hit:
        if not valid_cached_jpeg(small):
            small.unlink(missing_ok=True)
            normalize_photo(full, small)
        print(f"{key}: cache hit", flush=True)
    else:
        full.unlink(missing_ok=True)
        small.unlink(missing_ok=True)
        error = None
        for attempt in range(3):
            try:
                fetch_photo(key, filename, full)
                error = None
                break
            except urllib.error.HTTPError as exc:
                error = exc
                if exc.code == 429:
                    retry_after = exc.headers.get("Retry-After", "60")
                    delay = int(retry_after) if retry_after.isdigit() else 60
                    print(f"{key}: Wikimedia rate limit; retrying after {delay}s", flush=True)
                    if attempt < 2:
                        time.sleep(max(60, min(delay, 180)))
                elif attempt < 2:
                    time.sleep(attempt + 1)
            except Exception as exc:
                error = exc
                if attempt < 2:
                    time.sleep(attempt + 1)
        if error is not None:
            raise SystemExit(f"Photo preparation failed for {key}: {error}")
        normalize_photo(full, small)
        time.sleep(3)  # Only throttle actual network downloads.
    if not valid_cached_jpeg(full) or not valid_cached_jpeg(small):
        raise SystemExit(f"Invalid processed photo: {key}")
    shutil.copy2(full, out / (key + ".jpg"))
    shutil.copy2(small, out / "sm" / (key + ".jpg"))
    return hit


def prepare_public_meal_photos(out: Path, cache: Path):
    """Reuse successful curated photos by URL; optional failures stay non-blocking."""
    sources = MEAL_PHOTO_REGISTRY.get('publicPhotos', {})
    cache.mkdir(parents=True, exist_ok=True)
    (out / 'sm').mkdir(parents=True, exist_ok=True)
    def prepare(item):
        rid, photo = item
        target = out / 'sm' / ('meal-public-' + rid + '.jpg')
        cached = photo_cache_file(cache, 'public-meal', photo['imageUrl'], 'small')
        try:
            if valid_cached_jpeg(cached):
                shutil.copy2(cached, target)
                return rid, True, True
            cached.unlink(missing_ok=True)
            request = urllib.request.Request(photo['imageUrl'], headers={'User-Agent': USER_AGENT, 'Accept': 'image/*'})
            with urllib.request.urlopen(request, timeout=15) as response:
                if not response.geturl().startswith('https://'):
                    raise ValueError('Unexpected non-HTTPS redirect')
                payload = response.read(10_000_001)
            if len(payload) > 10_000_000:
                raise ValueError('Photo too large')
            with Image.open(io.BytesIO(payload)) as image:
                if image.width < 160 or image.height < 120:
                    raise ValueError('Photo too small')
                image = image.convert('RGB')
                image.thumbnail((SMALL_BOX, SMALL_BOX), Image.Resampling.LANCZOS)
                temp = cached.with_name(cached.stem + '-' + rid + '.tmp')
                image.save(temp, 'JPEG', quality=82, optimize=True, progressive=True)
                temp.replace(cached)
            shutil.copy2(cached, target)
            return rid, True, False
        except Exception as exc:
            # A local output from a previous URL must not be published as the new photo.
            target.unlink(missing_ok=True)
            print(f'Optional restaurant photo unavailable: {rid}: {exc}', flush=True)
            return rid, False, False
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(prepare, sources.items()))
    print(f'Public restaurant photos available: {sum(ok for _, ok, _ in results)}/{len(results)} '
          f'(cache hits: {sum(hit for _, _, hit in results)})')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--photos", action="store_true", help="Download licensed images to web/public/photos")
    args = parser.parse_args()
    data = build_data(ROOT)
    target = WEB / "public/data/trip-data.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (target.parent / "documents.json").write_text(
        json.dumps(build_documents(ROOT), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    assets = WEB / "public/assets"
    (assets / "journey").mkdir(parents=True, exist_ok=True)
    (assets / "map").mkdir(parents=True, exist_ok=True)
    for name in ("icon-192.png", "icon-512.png"):
        shutil.copy2(ROOT / "docs/assets/journey" / name, assets / "journey" / name)
    for name in ("restaurants.html", "restaurants.js", "restaurants.css", "restaurants.json", "places.geojson"):
        shutil.copy2(ROOT / "docs/assets/map" / name, assets / "map" / name)
    if len(data.get("days", [])) != 11:
        raise SystemExit("Unexpected day count in source data")
    print(f"Trip data: {len(data['days'])} days; {len(data.get('places', []))} locations")
    validate_place_photos(data)
    validate_day_photos(data)
    validate_meal_photos()
    reservations = build_reservations()
    reservations_target = WEB / "public/data/reservations.json"
    reservations_target.write_text(
        json.dumps(reservations, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Reservation data: {sum(len(s['items']) for s in reservations['sections'])} items")
    if args.photos:
        out = WEB / "public/photos"
        (out / "sm").mkdir(parents=True, exist_ok=True)
        hits = sum(prepare_required_photo(key, filename, out, PHOTO_CACHE)
                   for key, filename in PHOTOS.items())
        print(f"Required photos: {len(PHOTOS)} (cache hits: {hits}, downloads: {len(PHOTOS) - hits})")
        prepare_public_meal_photos(out, PHOTO_CACHE)


if __name__ == "__main__":
    main()
