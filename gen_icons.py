# -*- coding: utf-8 -*-
"""產生 PWA 所需的所有圖示到 icons/ 資料夾（霓虹地平線：夕陽 + 透視賽道）。

用法：
    pip install Pillow
    python gen_icons.py            # 輸出到 ./icons
    python gen_icons.py out_dir    # 輸出到指定資料夾

輸出：
    icon-72/96/128/144/152/192/384/512.png   一般圖示（圓角、透明邊角）
    icon-maskable-192/512.png                可遮罩圖示（滿版背景，主體縮在安全區內）
    apple-touch-icon.png (180)               iOS 主畫面圖示（不透明方形，iOS 會自行裁角）
    favicon-32.png                           瀏覽器分頁圖示
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

MASTER = 1024
BG_TOP, BG_BOT, GROUND = (5, 5, 16), (30, 10, 64), (8, 4, 28)
CYAN, PINK = (0, 243, 255), (255, 0, 170)
SUN_TOP, SUN_BOT = (255, 60, 170), (255, 205, 70)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_scene(S=MASTER, k=1.0):
    """k 為主體縮放：1.0 = 一般圖示；約 0.72 = 可遮罩圖示（保留 80% 安全區）。"""
    cx, hor = S // 2, int(S * (0.5 + 0.08 * k))

    # 1) 夜空漸層 + 地面
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):
        d.line([(0, y), (S, y)], fill=lerp(BG_TOP, BG_BOT, y / hor) if y < hor else GROUND)

    # 2) 夕陽：垂直漸層 + 圓形遮罩 + 地平線裁切 + 復古橫條
    r = int(S * 0.27 * k)
    cy = hor - int(r * 0.12)
    sun = Image.new("RGB", (S, S))
    sd = ImageDraw.Draw(sun)
    for y in range(S):
        sd.line([(0, y), (S, y)], fill=lerp(SUN_TOP, SUN_BOT, (y - (cy - r)) / (2 * r)))
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    md.rectangle([0, hor, S, S], fill=0)
    for i in range(5):
        y0 = cy + int(r * (0.12 + 0.17 * i))
        md.rectangle([0, y0, S, y0 + int(r * (0.03 + 0.025 * i))], fill=0)
    sun_glow = mask.filter(ImageFilter.GaussianBlur(S * 0.03)).point(lambda v: int(v * 0.55))
    img.paste(Image.new("RGB", (S, S), SUN_TOP), (0, 0), sun_glow)
    img.paste(sun, (0, 0), mask)

    # 3) 透視賽道網格（先畫在獨立圖層，模糊後疊加成霓虹發光）
    grid = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    g = ImageDraw.Draw(grid)
    w = max(2, int(S * 0.006))
    for i in range(-9, 10):
        g.line([(cx, hor), (cx + i * S * 0.16 * k, S)], fill=CYAN + (255,), width=w)
    for j in range(1, 9):
        t = (j / 8) ** 2.0
        y = hor + (S - hor) * t
        g.line([(0, y), (S, y)], fill=PINK + (255,), width=max(2, int(w * (0.6 + t))))
    g.line([(0, hor), (S, hor)], fill=CYAN + (255,), width=w * 2)
    # 地平線以上不顯示網格
    grid.paste((0, 0, 0, 0), (0, 0, S, hor - w))
    glow = grid.filter(ImageFilter.GaussianBlur(S * 0.012))
    base = img.convert("RGBA")
    base = Image.alpha_composite(base, glow)
    base = Image.alpha_composite(base, glow)
    return Image.alpha_composite(base, grid)


def rounded(img, radius_ratio=0.22):
    S = img.size[0]
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, S - 1, S - 1], int(S * radius_ratio), fill=255)
    out = img.copy()
    out.putalpha(m)
    return out


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
    os.makedirs(out, exist_ok=True)

    any_master = rounded(draw_scene(MASTER, 1.0))
    maskable_master = draw_scene(MASTER, 0.72).convert("RGB")
    opaque_master = draw_scene(MASTER, 1.0).convert("RGB")

    jobs = [(f"icon-{s}.png", any_master, s) for s in (72, 96, 128, 144, 152, 192, 384, 512)]
    jobs += [(f"icon-maskable-{s}.png", maskable_master, s) for s in (192, 512)]
    jobs += [("apple-touch-icon.png", opaque_master, 180), ("favicon-32.png", any_master, 32)]

    for name, master, size in jobs:
        master.resize((size, size), Image.LANCZOS).save(os.path.join(out, name), optimize=True)
        print(f"✔ {name} ({size}x{size})")
    print(f"完成，共 {len(jobs)} 張，輸出於：{out}")


if __name__ == "__main__":
    main()
