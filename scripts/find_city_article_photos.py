"""Inspect Wikipedia article lead images for unfilled administrative regions."""
from __future__ import annotations

import json
import time

from collect_region_photos import ROOT, clean, get_json, save_json


def main() -> None:
    missing = json.loads((ROOT / 'reports/photo-coverage.json').read_text(encoding='utf-8'))['missing_codes']
    primary = json.loads((ROOT / 'reports/photo-candidates.json').read_text(encoding='utf-8'))
    path = ROOT / 'reports/photo-city-articles.json'
    found = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    pending = [code for code in missing if code not in found]
    for start in range(0, len(pending), 20):
        codes = pending[start:start + 20]
        titles = [primary[code]['city'] for code in codes]
        query = get_json('https://zh.wikipedia.org/w/api.php', {
            'action': 'query', 'prop': 'pageimages', 'piprop': 'name',
            'redirects': 1, 'converttitles': 1, 'titles': '|'.join(titles),
        }).get('query', {})
        aliases = {r['from']: r['to'] for k in ('normalized', 'converted', 'redirects') for r in query.get(k, [])}
        pages = {p['title']: p for p in query.get('pages', {}).values()}
        for code, title in zip(codes, titles):
            for _ in range(5):
                if title not in aliases:
                    break
                title = aliases[title]
            image = pages.get(title, {}).get('pageimage')
            found[code] = {'city': primary[code]['city'], 'article': title, 'image': image}
        save_json(path, found)
        print(f'City article {min(start + 20, len(pending))}/{len(pending)}', flush=True)
        time.sleep(2)
    with_images = [r for r in found.values() if r['image'] and not r['image'].lower().endswith(('.svg', '.gif'))]
    for start in range(0, len(with_images), 25):
        batch = with_images[start:start + 25]
        data = get_json('https://commons.wikimedia.org/w/api.php', {
            'action': 'query', 'prop': 'imageinfo', 'iiprop': 'url|mime|size|extmetadata',
            'iiurlwidth': 500, 'iiextmetadatafilter': 'Artist|LicenseShortName|LicenseUrl|ImageDescription',
            'titles': '|'.join('File:' + r['image'] for r in batch),
        })
        pages = {p['title'].replace('_', ' '): p for p in data.get('query', {}).get('pages', {}).values()}
        for row in batch:
            p = pages.get(('File:' + row['image']).replace('_', ' '), {})
            info = p.get('imageinfo', [{}])[0]
            meta = info.get('extmetadata', {})
            row.update(title=p.get('title'), thumbnail=info.get('thumburl') or info.get('url'),
                       source=info.get('descriptionurl'), license=clean(meta.get('LicenseShortName', {}).get('value')),
                       license_url=meta.get('LicenseUrl', {}).get('value'),
                       artist=clean(meta.get('Artist', {}).get('value')),
                       description=clean(meta.get('ImageDescription', {}).get('value')),
                       mime=info.get('mime'))
        save_json(path, found)
        time.sleep(2)
    print('City article inspection complete', flush=True)


if __name__ == '__main__':
    main()
