"""Разбор брю Homebrewery: страницы, места под арты (маски imageMask*, свободные картинки) и текст страницы.

Вид места определяет пропорции и композицию будущего арта:
  banner_top    — imageMaskEdge с поворотом ~180° сверху страницы (шапка главы)
  banner_bottom — imageMaskEdge с поворотом ~0° снизу
  strip         — imageMaskEdge с поворотом ±90° (вертикальная полоса у края: портреты)
  corner        — imageMaskCorner (персонаж/предмет в углу)
  cutout        — предмет без фона (removebg / маленькая высота)
  cover         — imageMaskCenter (обложка)
  free          — картинка с position:absolute (карта, декор)
"""
import re

IMG_MASK = re.compile(
    r'\{\{(imageMask(?:Edge|Corner|Center))(\d*),([^\n]*)\n\s*!\[([^\]]*)\]\(([^)\s]+)\)\s*\{([^}]*)\}\s*\n\s*\}\}')
IMG_FREE = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)\)\s*\{([^}]*(?:position:absolute|wrap)[^}]*)\}')
HEAD = re.compile(r'^(#{1,4})\s+(.+)$', re.M)

SIZES = {   # ширина × высота для генерации (~1 Мп, кратно 64)
    'banner_top': (1536, 896), 'banner_bottom': (1536, 896), 'strip': (832, 1216),
    'corner': (1024, 1024), 'cutout': (1024, 1024), 'cover': (896, 1216), 'free': (1024, 1024),
}
COMPOSITION = {
    'banner_top': 'wide panoramic composition, main subject in the lower half of the frame, '
                  'upper part dissolves into soft empty mist so it can fade into the page',
    'banner_bottom': 'wide panoramic composition, main subject in the upper half of the frame, '
                     'lower part dissolves into soft empty ground so it can fade into the page',
    'strip': 'tall vertical composition, figures or subject toward the {side} edge, '
             'the opposite side is calm empty background that fades out',
    'corner': 'compact single subject placed off-center, generous calm empty background around it '
              'so the edges can fade into the page',
    'cutout': 'single isolated object, centered, full object visible, on a plain flat light grey background, '
              'no scene, no shadow clutter',
    'cover': 'tall heroic cover composition, strong central focal point, space at the top for a title',
    'free': 'balanced composition',
}


def _rot(params):
    m = re.search(r'rotation:\s*(-?\d+)', params)
    return int(m.group(1)) if m else 0


def classify(kind, params, alt, url, style):
    r = _rot(params) % 360
    if 'removebg' in url.lower():
        return 'cutout', ''
    if kind == 'imageMaskCenter':
        return 'cover', ''
    if kind == 'imageMaskCorner':
        h = re.search(r'height:\s*(\d+)%', style)
        if h and int(h.group(1)) <= 25:
            return 'cutout', ''
        return 'corner', ''
    # Edge
    if 45 <= r <= 135 or 225 <= r <= 315:
        side = 'left' if 45 <= r <= 135 else 'right'
        return 'strip', side
    if 135 < r < 225 or 'top' in style:
        return 'banner_top', ''
    return 'banner_bottom', ''


def clean(text):
    t = re.sub(r'<!--.*?-->', ' ', text, flags=re.S)
    t = re.sub(r'\{\{imageMask.*?\n\s*\}\}', ' ', t, flags=re.S)
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)\s*(\{[^}]*\})?', ' ', t)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'\{\{[\w,#:\-\s.%]*\n?|\}\}', ' ', t)
    t = re.sub(r'&nbsp;', ' ', t)
    t = re.sub(r'[*_>|`]+', ' ', t)
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r'\n\s*\n+', '\n', t)
    return t.strip()


def parse(text):
    pages = re.split(r'^\\page\s*$', text, flags=re.M)
    slots, chapter = [], ''
    for pno, page in enumerate(pages, 1):
        heads = [(m.start(), len(m.group(1)), m.group(2).strip()) for m in HEAD.finditer(page)]
        for _, lvl, h in heads:
            if lvl == 1:
                chapter = h
        found = [(m.start(), 'mask', m) for m in IMG_MASK.finditer(page)]
        found += [(m.start(), 'free', m) for m in IMG_FREE.finditer(page)
                  if not any(m.start() >= f[2].start() and m.end() <= f[2].end() for f in found)]
        for pos, typ, m in sorted(found, key=lambda x: x[0]):
            if typ == 'mask':
                kind, num, params, alt, url, style = m.groups()
                sk, side = classify(kind, params, alt, url, style)
                params = (kind + num + ',' + params).strip()
            else:
                alt, url, style = m.groups(); sk, side, params = 'free', '', ''
            if sk == 'free' and re.search(r'карт|map', alt + url, re.I):
                continue                                   # карты не генерируем
            near = [h for p, l, h in heads if p <= pos]
            after = [h for p, l, h in heads if p > pos]
            slots.append({
                'id': f'p{pno:02d}_{len([s for s in slots if s["page"] == pno]) + 1}',
                'page': pno, 'chapter': chapter, 'kind': sk, 'side': side,
                'size': SIZES[sk], 'alt': alt, 'old_url': url, 'mask': params, 'style': style,
                'heading_before': near[-1] if near else '', 'heading_after': after[0] if after else '',
                'page_text': clean(page)[:4000],
                'composition': COMPOSITION[sk].format(side=side or 'one'),
                'subject': '', 'prompt': '',
            })
    return pages, slots
