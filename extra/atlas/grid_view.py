"""Картинка локальной карты с сеткой координат — чтобы снять пиксели мест на глаз.

    python grid_view.py <id карты> <выход.jpg> [--box x0 y0 x1 y1] [--step 100] [--size 1400]
                        [--marks '{"id": [x, y], ...}']

Вырезает область (--box, по умолчанию вся карта), уменьшает до --size по большей стороне и рисует
линии сетки через --step пикселей исходной карты с подписями. --marks — уже размеченные точки
(красные кружки с подписью), для проверки.
"""
import argparse, json
from PIL import Image, ImageDraw, ImageFont
import atlas

Image.MAX_IMAGE_PIXELS = None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('map_id')
    ap.add_argument('out')
    ap.add_argument('--box', nargs=4, type=int)
    ap.add_argument('--step', type=int, default=100)
    ap.add_argument('--size', type=int, default=1400)
    ap.add_argument('--marks', default='{}')
    a = ap.parse_args()
    m = next(x for x in atlas.read_json('data/maps.json') if x['id'] == a.map_id)
    img = Image.open(atlas.p(m['image'])).convert('RGB')
    x0, y0, x1, y1 = a.box or (0, 0, img.width, img.height)
    img = img.crop((x0, y0, x1, y1))
    k = min(1, a.size / max(img.size))
    img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype('arial.ttf', 13)
    except OSError:
        font = ImageFont.load_default()
    for gx in range((x0 // a.step + 1) * a.step, x1, a.step):
        X = (gx - x0) * k
        d.line([(X, 0), (X, img.height)], fill=(0, 120, 255), width=1)
        d.text((X + 2, 2), str(gx), fill=(0, 60, 200), font=font)
    for gy in range((y0 // a.step + 1) * a.step, y1, a.step):
        Y = (gy - y0) * k
        d.line([(0, Y), (img.width, Y)], fill=(0, 120, 255), width=1)
        d.text((2, Y + 2), str(gy), fill=(0, 60, 200), font=font)
    for name, (x, y) in json.loads(a.marks).items():
        X, Y = (x - x0) * k, (y - y0) * k
        d.ellipse([X - 6, Y - 6, X + 6, Y + 6], outline='red', width=3)
        d.text((X + 8, Y - 8), name, fill='red', font=font)
    img.save(a.out, quality=85)
    print(f'{a.out}: {img.width}×{img.height}, масштаб {k:.3f}')


if __name__ == '__main__':
    main()
