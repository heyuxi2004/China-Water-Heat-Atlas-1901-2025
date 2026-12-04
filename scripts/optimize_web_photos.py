"""Build smaller web display copies while preserving original photo assets.

Only the manifest's display paths change. Source, author and licence metadata
remain untouched. The script can be rerun after photo additions.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "assets" / "photos" / "manifest.json"
OUTPUT = ROOT / "assets" / "photos" / "web"
MAX_SIDE = 800


def main() -> None:
    photos = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    before = after = 0
    updated = 0
    for photo in photos:
        original = photo.get("original_file") or photo["file"]
        source = ROOT / original.removeprefix("./")
        if not source.is_file():
            raise FileNotFoundError(f"照片原件不存在：{source}")
        target = OUTPUT / f"{photo['code']}.webp"
        with Image.open(source) as opened:
            image = ImageOps.exif_transpose(opened)
            image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
            image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
            image.save(target, "WEBP", quality=72, method=6)
        before += source.stat().st_size
        after += target.stat().st_size
        photo["original_file"] = original
        photo["file"] = f"./assets/photos/web/{target.name}"
        updated += 1
    temporary = MANIFEST.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(photos, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(MANIFEST)
    print(f"已优化 {updated} 张：{before / 1024**2:.1f} MiB → {after / 1024**2:.1f} MiB")


if __name__ == "__main__":
    main()
