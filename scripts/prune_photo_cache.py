"""Remove image files that are not used by the published photo manifest."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHOTOS = (ROOT / 'assets' / 'photos').resolve()
IMAGE_SUFFIXES = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true', help='Actually remove unused image files')
    args = parser.parse_args()
    manifest = json.loads((PHOTOS / 'manifest.json').read_text(encoding='utf-8'))
    used = set()
    for record in manifest:
        target = (ROOT / record['file']).resolve()
        if target.parent != PHOTOS or not target.is_file():
            raise ValueError(f'Invalid or missing published image: {record["file"]}')
        used.add(target)
    unused = sorted(path for path in PHOTOS.iterdir()
                    if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
                    and path.resolve() not in used)
    report = {'published_regions': len(manifest), 'used_image_files': len(used),
              'unused_image_files': len(unused),
              'unused_bytes': sum(path.stat().st_size for path in unused),
              'removed': args.apply, 'files': [path.name for path in unused]}
    output = ROOT / 'reports' / 'unused-photo-cleanup.json'
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    if args.apply:
        for path in unused:
            path.unlink()
    print(json.dumps({key: value for key, value in report.items() if key != 'files'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
