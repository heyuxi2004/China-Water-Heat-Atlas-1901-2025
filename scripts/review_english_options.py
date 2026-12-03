"""Create a contact sheet for one region's Commons search results."""
from __future__ import annotations

import argparse
import io
import json
import urllib.request
from PIL import Image, ImageDraw

from collect_region_photos import ROOT, HEADERS


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('code')
    args = parser.parse_args()
    records = json.loads((ROOT / 'reports/photo-english-results.json').read_text(encoding='utf-8-sig'))
    options = records[args.code]['options']
    width, height = 250, 220
    sheet = Image.new('RGB', (width * 3, height * ((len(options) + 2) // 3)), 'white')
    draw = ImageDraw.Draw(sheet)
    for i, option in enumerate(options):
        try:
            request = urllib.request.Request(option['thumbnail'], headers=HEADERS)
            with urllib.request.urlopen(request, timeout=40) as response:
                image = Image.open(io.BytesIO(response.read())).convert('RGB')
            image.thumbnail((width - 10, height - 45))
            x, y = (i % 3) * width, (i // 3) * height
            sheet.paste(image, (x + (width - image.width) // 2, y))
            draw.text((x + 4, y + height - 44), option['title'].removeprefix('File:')[:34], fill='black')
            draw.text((x + 4, y + height - 24), option['title'].removeprefix('File:')[34:68], fill='black')
        except Exception as exc:
            print(f"{option['title']}: {exc}")
    target = ROOT / f'reports/photo-english-review/options-{args.code}.jpg'
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(target, quality=86)
    print(target)


if __name__ == '__main__':
    main()
