"""Make a numbered contact sheet from a directory of candidate images."""
from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image, ImageDraw


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    paths = sorted(args.directory.glob('*.jpg'))
    width, height = 240, 190
    sheet = Image.new('RGB', (width * 4, height * ((len(paths) + 3) // 4)), 'white')
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(paths):
        with Image.open(path) as image:
            image = image.convert('RGB')
            image.thumbnail((width - 10, height - 30))
            x, y = (i % 4) * width, (i // 4) * height
            sheet.paste(image, (x + (width - image.width) // 2, y))
            draw.text((x + 8, y + height - 25), path.stem, fill='black')
    target = args.directory / 'sheet.jpg'
    sheet.save(target, quality=85)
    print(target)


if __name__ == '__main__':
    main()
