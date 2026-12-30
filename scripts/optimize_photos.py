"""Make web-sized WebP copies of the owner's photos: optimize_photos.py [ORIGINALS_FOLDER]

The originals stay outside git and are only read. Output goes to static/images/.
"""

import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SOURCE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "ALMA_Photos"
OUT = ROOT / "static" / "images"
QUALITY = 78
# The Experience photos are promotional close views, so they are compressed less.
EXPERIENCE_QUALITY = 86


def widths(stem):
    # The hero spans the screen; everything else is at most half of a desktop page.
    if stem.startswith("hero"):
        return {"sm": 800, "lg": 1600, "xl": 2880}
    return {"sm": 640, "lg": 1280}


def main():
    originals = sorted(p for p in SOURCE.rglob("*") if p.suffix.lower() in {".png", ".webp"})
    if not originals:
        sys.exit(f"No photos found in {SOURCE}")
    # Where one photo has several originals, the widest is used.
    best = {}
    for path in originals:
        with Image.open(path) as source:
            if source.width > best.get(path.stem, (0, None))[0]:
                best[path.stem] = (source.width, path)
    originals = [path for _, path in sorted(best.values(), key=lambda item: item[1].name)]
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for path in originals:
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            for size, width in widths(path.stem).items():
                copy = image.copy()
                copy.thumbnail((width, width), Image.Resampling.LANCZOS)
                target = OUT / f"{path.stem}-{size}.webp"
                quality = EXPERIENCE_QUALITY if path.stem.startswith("experience") else QUALITY
                copy.save(target, "WEBP", quality=quality, method=6)
                total += target.stat().st_size
                print(f"{target.name:30} {copy.width}x{copy.height}")
    print(f"{len(originals)} photos, {total // 1024} KB written to {OUT}")


if __name__ == "__main__":
    main()
