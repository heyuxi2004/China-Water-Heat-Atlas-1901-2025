"""Download manually selected Commons photos for location review."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from collect_region_photos import ROOT, HEADERS, save_json

SELECTIONS = {
    '222400': 'Heaven Lake - Changbai Mountain (Aerial photograph)',
    '370300': 'Zhoucun dajie',
    '450400': 'Longmu Temple (1).jpg',
    '451000': 'Baise Uprising Memorial Hall (20230403093401)',
    '469006': 'Dongshan Ridge (1).jpg',
    '469007': 'Yulinzhou 05.jpg',
    '530300': 'Jiulong Waterfalls - panoramio.jpg',
    '511000': 'Shengshui Temple Neijiang.JPG',
    '610200': 'Yaowangshan, Tongchuan banner.jpg',
    '611000': 'Niubeiliang, Shangluo banner.jpg',
    '632500': 'Erlangjian Scenic Area, Qinghai Lake 26.jpg',
    '810008': 'Hong Kong China Wong-Tai-Sin-Temple-01.jpg',
    '810010': 'Tsing Ma Bridge, Hong Kong.jpg',
    '810012': 'Hong Kong Wetland Park Overview 2017.jpg',
    '810013': 'Lo Wai, Lung Yeuk Tau 02.JPG',
    '810015': 'High Island Reservoir East Dam 02.jpg',
    '810016': '202511 Che Kung Temple, Sha Tin 01.jpg',
    '820001': 'Macau portas do cerco.jpg',
    '820008': 'Capela de São Francisco Xavier (Macau) 01.JPG',
}


def main() -> None:
    records = json.loads((ROOT / 'reports/photo-english-results.json').read_text(encoding='utf-8'))
    path = ROOT / 'reports/photo-english-selections.json'
    staged = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    for code, keyword in SELECTIONS.items():
        if code in staged and keyword in staged[code]['title']:
            continue
        source = records[code]
        matches = [option for option in source.get('options', []) if keyword in option['title']]
        if len(matches) != 1:
            print(f'{code}: no unique match for {keyword}', flush=True)
            continue
        option = matches[0]
        extension = {'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp'}[option['mime']]
        file = f'assets/photos/english-{code}{extension}'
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
    print(f'{len(staged)} English selections staged', flush=True)


if __name__ == '__main__':
    main()
