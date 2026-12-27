"""Mengubah hasil render menjadi WebP. Sampul versi ponsel disusun dari dua baris huruf."""

import sys
from pathlib import Path

from PIL import Image

hasil, tujuan = Path(sys.argv[1]), Path(__file__).resolve().parent.parent / "assets/art"
atas, bawah = hasil / "hero-atas.png", hasil / "hero-bawah.png"
if atas.exists():
    a, b = Image.open(atas), Image.open(bawah)
    kanvas = Image.new("RGB", (a.width, a.height + b.height))
    kanvas.paste(a, (0, 0))
    kanvas.paste(b, (0, a.height))
    kanvas.save(hasil / "hero-narrow.png")
    atas.unlink()
    bawah.unlink()
for file in sorted(hasil.glob("*.png")):
    out = tujuan / f"{file.stem}.webp"
    Image.open(file).convert("RGB").save(out, quality=88, method=6)
    print(f"{out.name}: {out.stat().st_size // 1024} KB")
