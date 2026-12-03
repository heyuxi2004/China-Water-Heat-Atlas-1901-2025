"""Add user-selected official photos with explicit provenance and rights notes."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    manifest_path = ROOT / 'assets/photos/manifest.json'
    manifest = {record['code']: record for record in json.loads(manifest_path.read_text(encoding='utf-8'))}
    curated = json.loads((ROOT / 'reports/photo-user-curated.json').read_text(encoding='utf-8'))
    for record in curated:
        filename = ROOT / record['file'].removeprefix('./')
        if not filename.is_file():
            raise FileNotFoundError(filename)
        if not all(record.get(field) for field in ('code', 'city', 'landmark', 'source', 'title', 'license')):
            raise ValueError(f"Incomplete source record: {record.get('code')}")
        record['bytes'] = filename.stat().st_size
        manifest[record['code']] = record
    manifest_path.write_text(json.dumps(sorted(manifest.values(), key=lambda r: r['code']), ensure_ascii=False, indent=2), encoding='utf-8')
    expected = {feature['properties']['code'] for name in ('provinces', 'subregions') for feature in json.loads((ROOT / f'data/boundaries/{name}.geojson').read_text(encoding='utf-8'))['features']}
    missing = sorted(expected - set(manifest))
    (ROOT / 'reports/photo-coverage.json').write_text(json.dumps({'total': len(expected), 'published': len(manifest), 'missing_codes': missing}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'User selected photos: {len(curated)}; coverage: {len(manifest)}/{len(expected)}; missing: {len(missing)}')


if __name__ == '__main__':
    main()
