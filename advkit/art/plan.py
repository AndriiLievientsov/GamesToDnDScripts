"""План артов: брю → список мест под арты с текстом страницы → plan.json.

  python -m advkit art-plan <брю.txt> --out plan.json [--pages 14-21] [--style style.txt]

Поля subject и prompt заполняет Claude (или позже локальная модель) по page_text;
art-gen берёт prompt + общий стиль книги + композицию места.
Печатает сводку: сколько мест какого вида на каких страницах.
"""
import argparse, json, collections
from pathlib import Path
from .brew import parse

DEFAULT_STYLE = ('fantasy tabletop roleplaying adventure book illustration, hand-painted digital painting, '
                 'visible painterly brushwork, muted earthy palette with warm parchment tones, '
                 'soft dramatic lighting, atmospheric depth, highly detailed, unsigned, no text, no lettering, no signature, no watermark, clean empty corners')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('brew'); ap.add_argument('--out', required=True)
    ap.add_argument('--pages'); ap.add_argument('--style')
    a = ap.parse_args(argv)
    text = Path(a.brew).read_text(encoding='utf-8')
    pages, slots = parse(text)
    if a.pages:
        lo, _, hi = a.pages.partition('-')
        lo, hi = int(lo), int(hi or lo)
        slots = [s for s in slots if lo <= s['page'] <= hi]
    out = Path(a.out)
    old = {}
    if out.exists():                                      # не затирать уже написанные промты
        old = {s['id']: s for s in json.loads(out.read_text(encoding='utf-8'))['slots']}
    for s in slots:
        o = old.get(s['id'])
        if o and o.get('old_url') == s['old_url']:
            s['subject'], s['prompt'] = o.get('subject', ''), o.get('prompt', '')
    style = Path(a.style).read_text(encoding='utf-8').strip() if a.style else DEFAULT_STYLE
    plan = {'brew': str(Path(a.brew).resolve()), 'pages_total': len(pages), 'style': style,
            'negative': 'text, letters, watermark, signature, frame, border, photo, 3d render, blurry, deformed hands',
            'slots': slots}
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding='utf-8')
    c = collections.Counter(s['kind'] for s in slots)
    print(f'art-plan: {len(pages)} страниц, мест под арты: {len(slots)} — ' +
          ', '.join(f'{k} {v}' for k, v in c.most_common()))
    empty = [s['id'] for s in slots if not s['prompt']]
    if empty:
        print(f'Без промта: {len(empty)} ({", ".join(empty[:12])}{"…" if len(empty) > 12 else ""})')
    print(f'План: {out}')


if __name__ == '__main__':
    main()
