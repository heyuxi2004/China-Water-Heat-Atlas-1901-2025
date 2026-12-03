"""Download manually selected Commons photos for location review."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from collect_region_photos import ROOT, HEADERS, save_json

SELECTIONS = {
    '210400': 'Views from Xingjing Bridge, Xinbin 1.jpg',
    '230300': 'KHANKA LAKE.jpg',
    '469030': 'Baihualing Falls 01.jpg',
    '500116': '中山古镇 - panoramio.jpg',
    '500104': '马桑溪大桥.jpg',
    '511900': '光雾山 (142253111).jpeg',
    '530800': '澜沧 日落时分的景迈山芒洪寨 01.jpg',
    '620800': '崆峒山.jpg',
    '632700': 'Gyegu-new-Gompa.jpg',
    '653000': 'Karakul Lake - Muztag Ata, China.jpg',
    '469029': 'Yanoda.jpg',
    '460300': '永兴岛 - panoramio.jpg',
}


def main() -> None:
    records = json.loads((ROOT / 'reports/photo-broad-results.json').read_text(encoding='utf-8'))
    path = ROOT / 'reports/photo-broad-selections.json'
    staged = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    for code, keyword in SELECTIONS.items():
        if code in staged and keyword in staged[code]['title']:
            continue
        source = records[code]
        matches = [option for option in source.get('options', []) if option['title'] == 'File:' + keyword]
        if len(matches) != 1:
            print(f'{code}: no unique match for {keyword}', flush=True)
            continue
        option = matches[0]
        extension = {'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp'}[option['mime']]
        file = f'assets/photos/broad-{code}{extension}'
        for attempt in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(option['thumbnail'], headers=HEADERS), timeout=45) as response:
                    content = response.read()
                break
            except (urllib.error.URLError, OSError):
                if attempt == 4:
                    raise
                time.sleep(3 * (attempt + 1))
        (ROOT / file).write_bytes(content)
        staged[code] = dict(option, code=code, city=source['city'], landmark=source['landmark'],
                            file='./' + file, bytes=len(content), status='pending_visual_review')
        save_json(path, staged)
        time.sleep(.7)
    print(f'{len(staged)} broad selections staged', flush=True)


if __name__ == '__main__':
    main()
