"""Publish only location-reviewed, licensed photo candidates to the website."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path: str):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))


def main() -> None:
    manifest_path = ROOT / 'assets/photos/manifest.json'
    manifest = {r['code']: r for r in load('assets/photos/manifest.json')}
    primary = load('reports/photo-candidates.json')
    search = load('reports/photo-search-results.json')
    city = load('reports/photo-city-articles.json')
    location = load('reports/photo-location-selections.json')
    english = load('reports/photo-english-selections.json')
    broad = load('reports/photo-broad-selections.json')
    city_approved = load('reports/photo-city-approvals.json')
    location_approved = load('reports/photo-location-approvals.json')
    english_approved = load('reports/photo-english-approvals.json')
    broad_approved = load('reports/photo-broad-approvals.json')
    review = load('reports/photo-review-decisions.json')
    added = 0
    # Explicit search approval takes precedence over a primary candidate.
    choices = [(code, primary[code]) for code in review['approved'] if code not in review['search_approved']]
    choices += [(code, search[code]) for code in review['search_approved']]
    choices += [(code, dict(city[code], code=code, landmark=landmark)) for code, landmark in city_approved.items() if code not in location_approved]
    choices += [(code, location[code]) for code in location_approved]
    choices += [(code, dict(english[code], landmark=landmark)) for code, landmark in english_approved.items()]
    choices += [(code, dict(broad[code], landmark=landmark)) for code, landmark in broad_approved.items()]
    for code, candidate in choices:
        if code in manifest:
            if manifest[code].get('file') == candidate.get('file'):
                manifest[code]['landmark'] = candidate['landmark']
            continue
        filename = candidate.get('file', '').removeprefix('./')
        if not filename or not (ROOT / filename).is_file():
            raise ValueError(f'{code}: approved image file missing')
        if not candidate.get('source') or not candidate.get('license') or not candidate.get('title'):
            raise ValueError(f'{code}: source, license or title missing')
        manifest[code] = {k: candidate[k] for k in ('code', 'city', 'landmark', 'file', 'title', 'source', 'artist', 'license', 'license_url', 'bytes') if k in candidate}
        added += 1
    manifest_path.write_text(json.dumps(sorted(manifest.values(), key=lambda r: r['code']), ensure_ascii=False, indent=2), encoding='utf-8')
    expected = {f['properties']['code'] for f in load('data/boundaries/provinces.geojson')['features']}
    expected |= {f['properties']['code'] for f in load('data/boundaries/subregions.geojson')['features']}
    missing = sorted(expected - set(manifest))
    (ROOT / 'reports/photo-coverage.json').write_text(json.dumps({'total': len(expected), 'published': len(manifest), 'missing_codes': missing}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Published {added} newly reviewed photos; {len(manifest)}/{len(expected)} regions covered; {len(missing)} remain')


if __name__ == '__main__':
    main()
