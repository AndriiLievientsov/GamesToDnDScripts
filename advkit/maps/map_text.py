"""Найти надписи на картинке карты (в том числе повёрнутые): RapidOCR на исходной и повёрнутых копиях.

    python map_text.py <картинка> <выход.json> [--angles 0 25 -25 45 -45 70 -70 90] [--sheet лист.jpg]

Выход: [{"text", "score", "box": [[x,y]×4] в пикселях исходной картинки, "angle"}], повторы
(одна надпись, найденная под разными углами) склеены по перекрытию. --sheet рисует рамки поверх карты.
Нужны: pip install rapidocr-onnxruntime opencv-python-headless
"""
import sys, json, math, argparse
import numpy as np
from PIL import Image, ImageDraw
from rapidocr_onnxruntime import RapidOCR

Image.MAX_IMAGE_PIXELS = None


def rot_back(pts, angle, w, h, W, H):
    """Точки на повёрнутой (expand) картинке → исходные координаты."""
    a = math.radians(angle)
    cx, cy, CX, CY = w / 2, h / 2, W / 2, H / 2
    out = []
    for x, y in pts:
        dx, dy = x - CX, y - CY
        # PIL rotate(angle) — против часовой; обратный поворот
        ox = cx + dx * math.cos(a) - dy * math.sin(a)
        oy = cy + dx * math.sin(a) + dy * math.cos(a)
        out.append([round(ox, 1), round(oy, 1)])
    return out


def iou(a, b):
    ax0, ay0, ax1, ay1 = min(p[0] for p in a), min(p[1] for p in a), max(p[0] for p in a), max(p[1] for p in a)
    bx0, by0, bx1, by1 = min(p[0] for p in b), min(p[1] for p in b), max(p[0] for p in b), max(p[1] for p in b)
    ix, iy = max(0, min(ax1, bx1) - max(ax0, bx0)), max(0, min(ay1, by1) - max(ay0, by0))
    inter = ix * iy
    return inter / max(1, min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image'); ap.add_argument('out')
    ap.add_argument('--angles', nargs='*', type=float, default=[0, 25, -25, 45, -45, 70, -70, 90])
    ap.add_argument('--min-score', type=float, default=0.6)
    ap.add_argument('--sheet')
    a = ap.parse_args()
    eng = RapidOCR()
    img = Image.open(a.image).convert('RGB'); w, h = img.size
    found = []
    for ang in a.angles:
        r = img.rotate(ang, expand=True, fillcolor=(255, 255, 255)) if ang else img
        W, H = r.size
        res, _ = eng(np.asarray(r))
        for box, text, score in res or []:
            if float(score) < a.min_score or len(text.strip()) < 2:
                continue
            pts = rot_back(box, ang, w, h, W, H) if ang else [[float(x), float(y)] for x, y in box]
            dup = next((f for f in found if iou(f['box'], pts) > 0.5), None)
            if dup:
                if float(score) > dup['score']:
                    dup.update(text=text, score=float(score), box=pts, angle=ang)
                continue
            found.append({'text': text, 'score': round(float(score), 3), 'box': pts, 'angle': ang})
        print(f'угол {ang:>4}: всего {len(found)}')
    json.dump(found, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    if a.sheet:
        d = ImageDraw.Draw(img)
        for i, f in enumerate(found):
            d.polygon([tuple(p) for p in f['box']], outline='red', width=3)
            d.text(tuple(f['box'][0]), str(i), fill='blue')
        img.save(a.sheet, quality=85)


if __name__ == '__main__':
    main()
