"""Stage licensed city article thumbnails for manual place and visual review."""
from __future__ import annotations

import json
import re
import time
import urllib.request

from collect_region_photos import ROOT, HEADERS, save_json


def main() -> None:
    path = ROOT / 'reports/photo-city-articles.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    for i, (code, row) in enumerate(data.items()):
        if row.get('status') in ('pending_visual_review', 'rejected', 'approved'):
            continue
        license_name = row.get('license') or ''
        if not row.get('thumbnail') or row.get('mime') not in ('image/jpeg', 'image/png', 'image/webp') or not re.search(r'CC|Public domain|PD-', license_name, re.I):
            row['status'] = 'unusable'
            continue
        title = row.get('title') or ''
        if re.search(r'map|satellite|flag|diagram|locator|地图|地圖|卫星|示意图|\.svg', title, re.I):
            row['status'] = 'unusable'
            continue
        ext = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp'}[row['mime']]
        file = f'assets/photos/city-{code}.{ext}'
        try:
            with urllib.request.urlopen(urllib.request.Request(row['thumbnail'], headers=HEADERS), timeout=45) as response:
                content = response.read()
            if len(content) < 1000:
                raise ValueError('image too small')
            (ROOT / file).write_bytes(content)
            row.update(file='./' + file, bytes=len(content), status='pending_visual_review')
        except Exception as exc:
            row.update(status='download_failed', error=str(exc))
        save_json(path, data)
        if i % 20 == 0:
            print(f'City stage {i + 1}/{len(data)}', flush=True)
        time.sleep(.7)
    save_json(path, data)
    print('City staging complete', flush=True)


if __name__ == '__main__':
    main()
