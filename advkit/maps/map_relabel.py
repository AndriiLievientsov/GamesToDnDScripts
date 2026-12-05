"""Заменить надписи на картинке карты: стереть английский текст (закрасить по окружению) и написать русский.

    python map_relabel.py <картинка> <спецификация.json> <выход.png> [--preview превью.jpg]

Спецификация: [{"ru": "Холмы|Самбер", "c": [x, y], "w": 185, "h": 110, "a": -12, "style": "big"}, ...]
  ru    — текст, «|» — перенос строки;
  c,w,h — центр и размер повёрнутого прямоугольника, который закрывает английский текст;
  a     — угол наклона текста в градусах (по часовой стрелке, как на картинке: >0 — вниз вправо);
  style — big (крупные области), forest, water, road, town, place (полужирное название места), title, legend (цвет берётся из самого текста,
          если не задан "color": [r,g,b]); "erase_only": true — только стереть;
  erase — "rect": стереть прямоугольник целиком, а не только буквы;
  plate — непрозрачность пергаментной подложки (по умолчанию у big/forest/water/road, см. PLATE_STYLES).
Нужны: pip install opencv-python-headless pillow numpy
"""
import sys, json, math, argparse
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

Image.MAX_IMAGE_PIXELS = None
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
FONTS = {'regular': 'C:/Windows/Fonts/georgia.ttf', 'bold': 'C:/Windows/Fonts/georgiab.ttf',
         'italic': 'C:/Windows/Fonts/georgiai.ttf', 'bolditalic': 'C:/Windows/Fonts/georgiaz.ttf'}
# Подложка (непрозрачность 0–1) у стилей, где надпись лежит на сложном фоне; у одной надписи — "plate": 0.8 / 0
PLATE_STYLES = {'big': 0.72, 'forest': 0.72, 'water': 0.6, 'road': 0.6}
PARCHMENT = (240, 229, 200)
STYLE = {  # шрифт, доля высоты строки, обводка
    'title': ('bold', 0.85, 3), 'big': ('bold', 0.8, 3), 'forest': ('bold', 0.8, 3), 'water': ('italic', 0.85, 2),
    'road': ('italic', 0.85, 2), 'town': ('regular', 0.8, 2), 'legend': ('regular', 0.8, 2),
    'place': ('bold', 0.8, 3)}


def rect(c, w, h, a, pad=0):
    w, h = w + 2 * pad, h + 2 * pad
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [(c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca) for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def text_color(arr, poly):
    """Цвет текста — самые тёмные пиксели внутри прямоугольника; фон для обводки — светлые."""
    m = np.zeros(arr.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.int32(poly)], 1)
    px = arr[m.astype(bool)]
    if len(px) < 10:
        return (40, 30, 20), (245, 235, 210)
    lum = px.mean(1)
    light = px[lum >= np.percentile(lum, 80)].mean(0)
    # Цвет букв: среди тёмной половины — самые насыщенные (красный/синий текст), иначе — самые тёмные (чёрный текст)
    darkish = px[lum <= np.percentile(lum, 45)].astype(float)
    sat = darkish.max(1) - darkish.min(1)
    if len(darkish) and np.percentile(sat, 90) > 45:
        dark = darkish[sat >= np.percentile(sat, 85)].mean(0)
    else:
        dark = px[lum <= np.percentile(lum, 8)].mean(0)
    return tuple(int(v) for v in dark), tuple(int(v) for v in light)


def render(label, color, halo):
    font_kind, frac, stroke = STYLE[label.get('style', 'town')]
    lines = label['ru'].split('|')
    W, H = label['w'], label['h']
    size = max(8, int(H / len(lines) * frac))
    path = FONTS[font_kind]
    while True:
        f = ImageFont.truetype(path, size)
        widths = [f.getbbox(t, stroke_width=stroke)[2] for t in lines]
        if max(widths) <= W * 1.05 or size <= 9:
            break
        size -= 1
    lh = int(size * 1.12)
    tw, th = int(max(widths) + 2 * stroke + 4), lh * len(lines) + 2 * stroke + 4
    plate = label.get('plate', PLATE_STYLES.get(label.get('style', 'town')))
    m = int(size * 0.45) if plate else 0
    # У крупных названий подложка тянется на всю длину стёртой надписи — закрывает её хвосты
    pw = (max(tw, W) if label.get('style') in ('big', 'forest') else tw) + 2 * m if plate else tw
    ph = th + m if plate else th
    img = Image.new('RGBA', (pw + 8, ph + 8), (0, 0, 0, 0))
    if plate:
        # Пергаментная подложка с мягким краем: закрывает след стёртого английского текста
        pl = Image.new('L', img.size, 0)
        ImageDraw.Draw(pl).rounded_rectangle([4, 4, pw + 3, ph + 3], radius=int(min(pw, ph) * 0.35), fill=int(255 * plate))
        pl = pl.filter(ImageFilter.GaussianBlur(max(2, m / 3)))
        col = Image.new('RGBA', img.size, tuple(PARCHMENT) + (0,)); col.putalpha(pl)
        img.alpha_composite(col)
    d = ImageDraw.Draw(img)
    oy = (img.height - th) / 2
    for i, t in enumerate(lines):
        x = (img.width - widths[i]) / 2
        d.text((x, oy + 2 + i * lh), t, font=f, fill=tuple(color) + (255,), stroke_width=stroke, stroke_fill=tuple(halo) + (235,))
    return img.rotate(-label.get('a', 0), expand=True, resample=Image.BICUBIC)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image'); ap.add_argument('spec'); ap.add_argument('out')
    ap.add_argument('--preview')
    ap.add_argument('--pad', type=float, default=4)
    ap.add_argument('--grow', type=int, default=2, help='насколько расширить маску букв (захватить свечение вокруг)')
    ap.add_argument('--kernel', type=int, default=31, help='окно медианы для фона (нечётное)')
    ap.add_argument('--thresh', type=int, default=28, help='насколько пиксель отличается от фона, чтобы считаться текстом')
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding='utf-8'))
    src = np.asarray(Image.open(a.image).convert('RGB'))
    colors = []
    area = np.zeros(src.shape[:2], np.uint8)
    for L in spec:
        poly = rect(L['c'], L['w'], L['h'], L.get('a', 0))
        colors.append(text_color(src, poly))
        cv2.fillPoly(area, [np.int32(rect(L['c'], L['w'], L['h'], L.get('a', 0), a.pad))], 255)
    # Стираем не весь прямоугольник, а только то, что отличается от фона: буквы и их обводку
    bgr = cv2.cvtColor(src, cv2.COLOR_RGB2BGR)
    bg = cv2.medianBlur(bgr, a.kernel)
    diff = np.abs(bgr.astype(np.int16) - bg.astype(np.int16)).max(2)
    mask = ((diff > a.thresh) & (area > 0)).astype(np.uint8) * 255
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=a.grow)
    # "erase": "rect" — стереть прямоугольник целиком (текст того же цвета, что фон, например синий на синей штриховке)
    for L in spec:
        if L.get('erase') == 'rect':
            cv2.fillPoly(mask, [np.int32(rect(L['c'], L['w'], L['h'], L.get('a', 0), a.pad))], 255)
    clean = cv2.inpaint(bgr, mask, 5, cv2.INPAINT_TELEA)
    out = Image.fromarray(cv2.cvtColor(clean, cv2.COLOR_BGR2RGB)).convert('RGBA')
    for L, (dark, light) in zip(spec, colors):
        if L.get('erase_only'):
            continue
        t = render(L, L.get('color', dark), L.get('halo', light))
        out.alpha_composite(t, (int(L['c'][0] - t.width / 2), int(L['c'][1] - t.height / 2)))
    out = out.convert('RGB')
    out.save(a.out)
    if a.preview:
        p = out.copy(); p.thumbnail((1600, 1600)); p.save(a.preview, quality=88)
    print(f'надписей: {len(spec)} → {a.out}')


if __name__ == '__main__':
    main()
