"""Stage hand-selected Commons search results for visual review."""
from __future__ import annotations

import json
import time
import urllib.request
import urllib.error

from collect_region_photos import ROOT, HEADERS, save_json

SELECTIONS = {
    '120112': 'Peiyang Campus, Tianjin University',
    '231100': 'Footpath for Science Expedition in Wudalianchi',
    '310105': 'Marble Pavilion of Jessfield Park',
    '310114': 'Formula 1 Circuit (Shanghai)',
    '310151': '崇明东滩湿地公园夕阳',
    '320700': '花果山山门',
    '340200': '赭山公园小赭山东坡林木',
    '340500': '马鞍山采石矶, 2026-10-30 09',
    '350700': '19504-Wuyishan',
    '500106': '磁器口-中国年',
}


def main() -> None:
    records = json.loads((ROOT / 'reports/photo-location-results.json').read_text(encoding='utf-8'))
    path = ROOT / 'reports/photo-location-selections.json'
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
        file = f'assets/photos/location-{code}{extension}'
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
    print(f'{len(staged)} selections staged', flush=True)


if __name__ == '__main__':
    main()
