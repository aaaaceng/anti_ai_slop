#!/usr/bin/env python3
"""Generate the example designs: one slop, one clean. Needs Pillow."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def slop():
    w, h = 1080, 1350
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img, "RGBA")
    # neon gradient wash
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)],
               fill=(int(255 * t), int(60 + 180 * (1 - t)), int(255 * (1 - t))))
    # glass cards
    for i in range(4):
        x0, y0 = 30 + i * 20, 300 + i * 230
        d.rounded_rectangle([x0, y0, w - 30, y0 + 190], 40,
                            fill=(255, 255, 255, 70), outline=(255, 255, 0), width=6)
    # decorative arrow
    d.line([(120, 1150), (820, 420)], fill=(255, 0, 0), width=42)
    d.polygon([(820, 420), (660, 430), (790, 580)], fill=(255, 0, 0))
    # crammed text, many colors, touching edges
    d.text((8, 10), "RAHASIA AUTO CUAN!!!", font=font(BOLD, 92), fill=(255, 255, 0))
    d.text((8, 120), "100% BERHASIL TANPA MODAL", font=font(BOLD, 64), fill=(0, 255, 255))
    d.text((8, 200), "yang tidak diketahui orang kaya", font=font(REG, 44), fill=(255, 255, 255))
    for i, t in enumerate(["klik sekarang juga", "jangan sampai ketinggalan",
                           "terbukti ampuh sekali", "simak sampai habis ya"]):
        d.text((60, 350 + i * 230), t, font=font(BOLD, 52),
               fill=[(255, 255, 0), (0, 255, 0), (255, 128, 0), (255, 0, 255)][i])
    d.text((8, h - 60), "subscribe like komen share follow sekarang juga jangan lupa",
           font=font(REG, 40), fill=(255, 255, 255))
    img.save(os.path.join(HERE, "design-slop.png"))


def clean():
    w, h = 1080, 1350
    img = Image.new("RGB", (w, h), (250, 248, 244))
    d = ImageDraw.Draw(img)
    d.rectangle([96, 120, 216, 136], fill=(217, 119, 6))  # one accent
    d.text((96, 190), "Gaji habis", font=font(BOLD, 118), fill=(24, 24, 24))
    d.text((96, 325), "dalam 9 hari.", font=font(BOLD, 118), fill=(24, 24, 24))
    d.text((96, 510), "Saya catat 30 hari. Bocornya", font=font(REG, 46), fill=(70, 70, 70))
    d.text((96, 575), "di jajan kecil: Rp612.000.", font=font(REG, 46), fill=(70, 70, 70))
    d.rounded_rectangle([96, 760, w - 96, 1010], 28, fill=(24, 24, 24))
    d.text((150, 820), "Batas jajan Rp20.000/hari", font=font(BOLD, 52), fill=(255, 255, 255))
    d.text((150, 900), "bulan berikutnya turun 44%", font=font(REG, 42), fill=(220, 220, 220))
    d.text((96, h - 150), "Data: catatan pribadi, Nov 2026", font=font(REG, 34), fill=(120, 120, 120))
    img.save(os.path.join(HERE, "design-clean.png"))


if __name__ == "__main__":
    slop()
    clean()
    print("wrote design-slop.png, design-clean.png")
