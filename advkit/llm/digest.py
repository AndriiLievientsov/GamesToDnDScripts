"""Выжимки глав из выгрузки: диалоги → куски под контекст модели → выжимка куска → выжимка главы.

  python -m advkit llm-digest <глава | папка выгрузки> --out <папка> [--backend ollama|openrouter]
         [--model ИМЯ] [--config advkit.toml] [--only 00_Пролог,01_Глава_1] [--max-requests N] [--dry]

Глава — папка с «диалоги.md» (и «журнал.md»); в папке выгрузки берутся все такие папки.
Повторный запуск продолжает с места обрыва: готовые ответы берутся из кэша.
--dry — только сжать текст и посчитать куски и запросы, модель не вызывается.
Печатает короткую сводку; подробности — в <out>/summary.md.
"""
import argparse, sys, time
from datetime import datetime
from pathlib import Path
from . import config as C, compact, prompts as P
from .client import Client, DailyLimit, LLMError

CH_PER_TOK = 2.6   # грубая оценка: символов на токен для смешанного русского текста


def tok(s):
    return int(len(s) / CH_PER_TOK) + 1


def chapters(src, only):
    src = Path(src)
    found = [src] if (src / 'диалоги.md').exists() else sorted(p.parent for p in src.rglob('диалоги.md'))
    if only:
        keys = [k.strip() for k in only.split(',') if k.strip()]
        found = [p for p in found if any(k in str(p) for k in keys)]
    return src, found


def pack(units, budget):
    """Сложить диалоги подряд в куски не больше budget токенов; слишком большой диалог — порезать по строкам."""
    chunks, cur, cur_t, areas = [], [], 0, []

    def flush():
        nonlocal cur, cur_t, areas
        if cur:
            chunks.append(('; '.join(dict.fromkeys(areas)), '\n\n'.join(cur)))
        cur, cur_t, areas = [], 0, []
    for area, text in units:
        t = tok(text)
        if t > budget:
            flush()
            lines, part = text.splitlines(), []
            head = lines[0]
            for ln in lines:
                if part and tok('\n'.join(part + [ln])) > budget:
                    chunks.append((area, '\n'.join(part))); part = [head + ' (продолжение)']
                part.append(ln)
            if part:
                chunks.append((area, '\n'.join(part)))
            continue
        if cur_t + t > budget:
            flush()
        if not areas or areas[-1] != area:
            cur.append(f'## {area}')
        cur.append(text); cur_t += t; areas.append(area)
    flush()
    return chunks


def reduce_all(cl, name, parts, budget, log):
    """Если выжимки кусков не помещаются в один запрос — сводить их группами, пока не поместятся."""
    level = 0
    while tok('\n\n'.join(parts)) > budget * 0.7 and len(parts) > 1:
        level += 1; groups, cur = [], []
        for p in parts:
            if cur and tok('\n\n'.join(cur + [p])) > budget * 0.7:
                groups.append(cur); cur = []
            cur.append(p)
        groups.append(cur)
        log(f'  сведение уровня {level}: {len(parts)} → {len(groups)}')
        parts = [cl.chat(P.SYSTEM, P.REDUCE_PARTIAL.format(chapter=name, max_lines=80, text='\n\n'.join(g)),
                         max_tokens=3000) for g in groups]
    return parts


def run(args):
    cfg = C.load(args.config)
    backend = args.backend or cfg['backend']
    src, chs = chapters(args.src, args.only)
    if not chs:
        sys.exit(f'В {src} нет папок с диалоги.md')
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    budget = int(cfg[backend]['chunk_tokens'])
    cache = Path(cfg['cache_dir'] or out / '_llm_cache')
    log = print
    cl = None if args.dry else Client(cfg, backend, args.model, cache, log)
    label = f'{backend}:{args.model or cfg["ollama"]["model"]}' if args.dry else cl.label
    print(f'llm-digest: {len(chs)} глав, исполнитель {label}, кусок до {budget} токенов')
    rows, stop, done_req, t0 = [], None, 0, time.time()
    for ch in chs:
        rel = ch.relative_to(src) if ch != src else Path(ch.name)
        name = str(rel).replace('\\', '/')
        od = out / rel; od.mkdir(parents=True, exist_ok=True)
        dl = compact.dialogs((ch / 'диалоги.md').read_text(encoding='utf-8'))
        jr = compact.journal((ch / 'журнал.md').read_text(encoding='utf-8')) if (ch / 'журнал.md').exists() else ''
        (od / '_сжато_диалоги.md').write_text(dl, encoding='utf-8')
        raw = (ch / 'диалоги.md').stat().st_size
        chunks = pack(compact.split_units(dl), budget)
        row = {'глава': name, 'сырьё_КБ': raw // 1024, 'сжато_ток': tok(dl), 'журнал_ток': tok(jr),
               'кусков': len(chunks), 'статус': 'dry' if args.dry else ''}
        rows.append(row)
        if args.dry:
            continue
        try:
            digs = []
            for i, (areas, text) in enumerate(chunks, 1):
                if args.max_requests and cl.stats['requests'] >= args.max_requests:
                    raise DailyLimit(f'достигнут --max-requests {args.max_requests}')
                d = cl.chat(P.SYSTEM, P.MAP.format(chapter=name, part=i, parts=len(chunks), areas=areas,
                                                   max_lines=60, text=text), max_tokens=2500)
                (od / 'куски').mkdir(exist_ok=True)
                (od / 'куски' / f'{i:03d}.md').write_text(f'<!-- области: {areas} -->\n{d}\n', encoding='utf-8')
                digs.append(d)
                log(f'  {name}: кусок {i}/{len(chunks)}')
            digs = reduce_all(cl, name, digs, budget, log)
            jbud = int(budget * 0.25)
            jtxt = jr if tok(jr) <= jbud else jr[:int(jbud * CH_PER_TOK)] + '\n…(журнал обрезан)'
            body = '\n\n'.join(digs) + (f'\n\n# Журнал квестов\n{jtxt}' if jtxt else '')
            final = cl.chat(P.SYSTEM, P.REDUCE.format(chapter=name, max_lines=120, text=body,
                                                      journal_note=' и журнал квестов' if jtxt else ''),
                            max_tokens=4000)
            stamp = datetime.now().strftime('%d.%m.%Y')
            (od / 'глава.md').write_text(
                f'# {name} — выжимка\n\n_Источник: {cl.label}, {stamp}. Черновик модели: '
                f'сверять с выгрузкой, в книгу не цитировать._\n\n{final}\n', encoding='utf-8')
            row['статус'] = 'готово'
        except DailyLimit as e:
            row['статус'] = 'остановлено'; stop = str(e); break
        except LLMError as e:
            row['статус'] = 'ошибка'; stop = str(e); break
    # сводка
    lines = [f'# Выжимки — сводка ({datetime.now():%d.%m.%Y %H:%M})', '',
             f'Исполнитель: {label}. Кусок до {budget} токенов.', '',
             '| Глава | Сырьё, КБ | Сжато, ток. | Журнал, ток. | Кусков | Статус |', '|---|---|---|---|---|---|']
    lines += [f"| {r['глава']} | {r['сырьё_КБ']} | {r['сжато_ток']} | {r['журнал_ток']} | {r['кусков']} | {r['статус']} |"
              for r in rows]
    if cl:
        s = cl.stats
        lines += ['', f"Запросов: {s['requests']}, из кэша: {s['cached']}, ошибок: {s['errors']}; "
                      f"токенов вход/выход: {s['in_tokens']}/{s['out_tokens']}; время модели: {s['seconds']/60:.1f} мин."]
    if stop:
        lines += ['', f'**Остановлено:** {stop}. Запустите ту же команду ещё раз — готовое возьмётся из кэша.']
    (out / 'summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    tot = sum(r['кусков'] for r in rows)
    print(f'Глав: {len(rows)}, кусков: {tot}, запросов ≈ {tot + len(rows)} (+ сведение), '
          f'сжато ≈ {sum(r["сжато_ток"] for r in rows)} ток.; время: {(time.time()-t0)/60:.1f} мин.')
    if cl:
        print(f"Запросов: {cl.stats['requests']}, из кэша: {cl.stats['cached']}, ошибок: {cl.stats['errors']}")
    if stop:
        print(f'ОСТАНОВЛЕНО: {stop}')
    print(f'Сводка: {out / "summary.md"}')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src'); ap.add_argument('--out', required=True)
    ap.add_argument('--backend', choices=['ollama', 'openrouter'])
    ap.add_argument('--model'); ap.add_argument('--config'); ap.add_argument('--only')
    ap.add_argument('--max-requests', type=int, default=0)
    ap.add_argument('--dry', action='store_true')
    run(ap.parse_args(argv))


if __name__ == '__main__':
    main()
