"""Package existing JSON for direct HTML viewing. Does not calculate rainfall."""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = {
    './data/boundaries/provinces.geojson': 'data/boundaries/provinces.geojson',
    './data/boundaries/subregions.geojson': 'data/boundaries/subregions.geojson',
    './data/boundaries/raw-datav/100000_full.json': 'data/boundaries/raw-datav/100000_full.json',
    './data/processed/status.json': 'data/processed/status.json',
    './data/processed/rainfall_admin.json': 'data/processed/rainfall_admin.json',
    './data/processed/temperature_admin.json': 'data/processed/temperature_admin.json',
    './assets/photos/manifest.json': 'assets/photos/manifest.json',
    './data/processed/supplementary-observations.json': 'data/processed/supplementary-observations.json',
}


def main() -> None:
    bundle = {}
    for url, name in FILES.items():
        path = ROOT / name
        if path.exists():
            bundle[url] = json.loads(path.read_text(encoding='utf-8-sig'))
    bundle.get('./data/processed/rainfall_admin.json', {}).pop('source_directory', None)
    encoded = json.dumps(bundle, ensure_ascii=False, separators=(',', ':'))
    target = ROOT / 'data' / 'web-bundle.js'
    target.write_text('window.ATLAS_DATA=' + encoded + ';\n', encoding='utf-8')
    photos = bundle.get('./assets/photos/manifest.json', [])
    unique = {item['code']: item for item in photos}
    credits = []
    for item in unique.values():
        credits.append('<li>' + escape(item['city'] + ' · ' + item['landmark'] + ' — ' + (item.get('artist') or '原页未署名'))
                       + ' / <a href="' + escape(item.get('license_url') or item['source'], quote=True) + '" target="_blank" rel="noopener noreferrer">'
                       + escape(item['license']) + '</a> / <a href="' + escape(item['source'], quote=True)
                       + '" target="_blank" rel="noopener noreferrer">来源页面</a>；网页按地区形状裁切展示。</li>')
    begin, end = '<!-- PHOTO_CREDITS_START -->', '<!-- PHOTO_CREDITS_END -->'
    content = begin + '<details class="photo-credits"><summary>景点照片来源与署名（' + str(len(unique)) + ' 个地区，点击展开）</summary><ul>' + ''.join(credits) + '</ul></details>' + end
    for page in (ROOT / 'index.html', ROOT / 'temperature.html'):
        if not page.exists():
            continue
        text = page.read_text(encoding='utf-8')
        if begin in text:
            first, rest = text.split(begin, 1)
            text = first + content + rest.split(end, 1)[1]
        else:
            text = text.replace('    <footer>', '    ' + content + '\n    <footer>')
        page.write_text(text, encoding='utf-8')
    print(f'Packaged existing website data: {target}')


if __name__ == '__main__':
    main()
