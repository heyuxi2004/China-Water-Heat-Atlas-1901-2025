"""Find Commons images by explicit administrative place and landmark; metadata only."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from collect_region_photos import ROOT, clean, get_json, save_json


def main() -> None:
    gaps = json.loads((ROOT / 'reports/photo-coverage.json').read_text(encoding='utf-8'))['missing_codes']
    primary = json.loads((ROOT / 'reports/photo-candidates.json').read_text(encoding='utf-8'))
    prior = json.loads((ROOT / 'reports/photo-search-results.json').read_text(encoding='utf-8'))
    output = ROOT / 'reports/photo-location-results.json'
    records = json.loads(output.read_text(encoding='utf-8')) if output.exists() else {}
    for index, code in enumerate(gaps):
        if code in records:
            continue
        row = primary[code]
        region = row['city'].removesuffix('市').removesuffix('区').removesuffix('县')
        place = row['landmark'].split(' (')[0]
        query = f'{region} {place}' if region not in place else place
        try:
            data = get_json('https://commons.wikimedia.org/w/api.php', {
                'action': 'query', 'generator': 'search', 'gsrsearch': query,
                'gsrnamespace': 6, 'gsrlimit': 15, 'prop': 'imageinfo',
                'iiprop': 'url|mime|size|extmetadata', 'iiurlwidth': 500,
                'iiextmetadatafilter': 'Artist|LicenseShortName|LicenseUrl|ImageDescription|ObjectName',
            })
            options = []
            rejected_title = prior[code].get('title')
            for page in data.get('query', {}).get('pages', {}).values():
                info = page.get('imageinfo', [{}])[0]
                title = page['title']
                license_name = clean(info.get('extmetadata', {}).get('LicenseShortName', {}).get('value'))
                if title == rejected_title or info.get('mime') not in ('image/jpeg', 'image/png', 'image/webp'):
                    continue
                if not re.search(r'CC|Public domain|PD-', license_name, re.I):
                    continue
                if re.search(r'map|satellite|flag|diagram|locator|地图|地圖|卫星|示意图', title, re.I):
                    continue
                if info.get('width', 0) < 400 or info.get('height', 0) < 250:
                    continue
                meta = info.get('extmetadata', {})
                desc = clean(meta.get('ImageDescription', {}).get('value'))
                options.append({
                    'title': title, 'source': info.get('descriptionurl'),
                    'thumbnail': info.get('thumburl') or info.get('url'),
                    'description': desc[:1500], 'artist': clean(meta.get('Artist', {}).get('value')),
                    'license': license_name, 'license_url': meta.get('LicenseUrl', {}).get('value'),
                    'width': info['width'], 'height': info['height'],
                    'mime': info['mime'],
                })
            records[code] = {'code': code, 'city': row['city'], 'landmark': row['landmark'], 'query': query, 'options': options}
        except Exception as exc:
            records[code] = {'code': code, 'city': row['city'], 'landmark': row['landmark'], 'query': query, 'error': str(exc)}
        save_json(output, records)
        if index % 10 == 0:
            print(f'Location search {index + 1}/{len(gaps)}', flush=True)
        time.sleep(1)
    print('Location search complete', flush=True)


if __name__ == '__main__':
    main()
