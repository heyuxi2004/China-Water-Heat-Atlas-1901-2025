"""Search Commons with the landmark alone for still-unfilled regions."""
from __future__ import annotations

import json
import re
import time

from collect_region_photos import ROOT, clean, get_json, save_json


def main() -> None:
    missing = json.loads((ROOT / 'reports/photo-coverage.json').read_text(encoding='utf-8'))['missing_codes']
    primary = json.loads((ROOT / 'reports/photo-candidates.json').read_text(encoding='utf-8'))
    path = ROOT / 'reports/photo-broad-results.json'
    found = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    for index, code in enumerate(missing):
        if code in found:
            continue
        row = primary[code]
        query = re.sub(r'\s*\(.*', '', row['landmark']).strip()
        try:
            result = get_json('https://commons.wikimedia.org/w/api.php', {
                'action': 'query', 'generator': 'search', 'gsrsearch': query,
                'gsrnamespace': 6, 'gsrlimit': 20, 'prop': 'imageinfo',
                'iiprop': 'url|mime|size|extmetadata', 'iiurlwidth': 500,
                'iiextmetadatafilter': 'Artist|LicenseShortName|LicenseUrl|ImageDescription',
            })
            options = []
            for page in result.get('query', {}).get('pages', {}).values():
                info = page.get('imageinfo', [{}])[0]
                meta = info.get('extmetadata', {})
                license_name = clean(meta.get('LicenseShortName', {}).get('value'))
                if info.get('mime') not in ('image/jpeg', 'image/png', 'image/webp') or not re.search(r'CC|Public domain|PD-', license_name, re.I):
                    continue
                if re.search(r'map|satellite|flag|diagram|locator|地图|地圖|卫星|示意图', page['title'], re.I):
                    continue
                options.append({'title': page['title'], 'source': info.get('descriptionurl'),
                    'thumbnail': info.get('thumburl') or info.get('url'),
                    'description': clean(meta.get('ImageDescription', {}).get('value'))[:1500],
                    'artist': clean(meta.get('Artist', {}).get('value')),
                    'license': license_name, 'license_url': meta.get('LicenseUrl', {}).get('value'),
                    'width': info.get('width'), 'height': info.get('height'), 'mime': info['mime']})
            found[code] = {'city': row['city'], 'landmark': row['landmark'],
                           'query': query, 'options': options}
        except Exception as exc:
            found[code] = {'city': row['city'], 'landmark': row['landmark'],
                           'query': query, 'error': str(exc)}
        save_json(path, found)
        if index % 10 == 0:
            print(f'Broad search {index + 1}/{len(missing)}', flush=True)
        time.sleep(1)
    print('Broad search complete', flush=True)


if __name__ == '__main__':
    main()
