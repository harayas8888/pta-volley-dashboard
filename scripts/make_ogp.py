#!/usr/bin/env python3
"""LINE共有用のOGP画像(1200x630)を生成する。  python scripts/make_ogp.py
フォント(Noto Sans CJK)が無い環境では、環境に合わせて FONT_PATH を変更してください。"""
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
NAVY, BLUE, ORANGE, WHITE = (15, 37, 71), (37, 99, 235), (249, 115, 22), (255, 255, 255)

img = Image.new("RGB", (1200, 630), NAVY)
d = ImageDraw.Draw(img)
f = lambda s: ImageFont.truetype(FONT_PATH, s, index=0)

d.ellipse((70, 70, 130, 130), fill=ORANGE)
d.ellipse((82, 82, 118, 118), outline=WHITE, width=5)
d.text((150, 78), "PTAバレー", font=f(40), fill=WHITE)
d.text((70, 215), "東陵中", font=f(92), fill=WHITE)
d.text((70, 330), "分析レポート", font=f(92), fill=ORANGE)
d.text((70, 490), "各校の成績・得点コース・ミス傾向を確認して", font=f(34), fill=(200, 212, 235))
d.text((70, 538), "夏の大会に備えよう", font=f(34), fill=(200, 212, 235))

# コート型ヒートマップのイメージ(右側)
x0, y0, W, H, gap = 700, 90, 430, 400, 8
rows = [(0.8, [(1, .25), (3, .9), (1, .2)]), (1, [(1, .5), (1, .3), (1, .6), (1, .15), (1, .7)]), (1, [(2, .35), (1, .1), (2, .45)])]
shades = lambda t: tuple(int(255 + (c - 255) * t) for c in BLUE)
unit = (W - gap * 4) / 5
y = y0
total_h = sum(r[0] for r in rows)
for rh, cells in rows:
    h = (H - gap * 2) * rh / total_h
    x = x0
    for span, t in cells:
        w = unit * span + gap * (span - 1)
        d.rounded_rectangle((x, y, x + w, y + h), radius=14, fill=shades(t))
        x += w + gap
    y += h + gap
d.rectangle((x0 - 6, y0 + H + 6, x0 + W + 6, y0 + H + 44), fill=WHITE)
d.text((x0 + W / 2, y0 + H + 25), "ネット", font=f(26), fill=NAVY, anchor="mm")
img.save("public/ogp.png", optimize=True)
print("public/ogp.png を作成しました")
