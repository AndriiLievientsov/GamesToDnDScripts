"""Перевести точки с картинки (книжной карты, карты региона) в координаты карты мира атласа.

    python georef.py <задание.json> [--local 3] [--drop id ...]

Задание:
    {
      "anchors": {"neverwinter": [612, 330], "thundertree": [1010, 640], "x": {"px": [5, 6], "lonlat": [-30.1, 50.2]}},
      "targets": {"new-place": [800, 900], "другое": [100, 200]}
    }
anchors — опорные точки: id места атласа (берутся его координаты) → пиксели на картинке,
          или {"px": [...], "lonlat": [...]} для точки не из атласа; нужно не меньше трёх.
targets — что перевести: имя → пиксели.

Строится аффинное преобразование по опорам (наименьшие квадраты), печатается невязка каждой
опоры в км — опору с большой невязкой стоит исключить (--drop). С --local K к каждой цели
добавляется средняя (с весом 1/расстояние) поправка K ближайших опор — когда карта искажена
неравномерно (так ставились места Чульта). Результат печатается и пишется в <задание>.out.json:
{имя: [lon, lat]}.
"""
import sys, json, math, argparse
import numpy as np
import atlas

KM_LON, KM_LAT = 85, 111   # км на градус у широт Фаэруна (как в проверках атласа)


def km(a, b):
    return math.hypot((a[0] - b[0]) * KM_LON, (a[1] - b[1]) * KM_LAT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('task')
    ap.add_argument('--local', type=int, default=0)
    ap.add_argument('--drop', nargs='*', default=[])
    a = ap.parse_args()
    task = json.load(open(a.task, encoding='utf-8'))
    known = atlas.places()
    px, geo, names = [], [], []
    for k, v in task['anchors'].items():
        if k in a.drop:
            continue
        if isinstance(v, dict):
            px.append(v['px']); geo.append(v['lonlat'])
        else:
            c = (known.get(k) or {}).get('_coords')
            if not c:
                sys.exit(f'опора {k}: нет такого места или у него нет координат')
            px.append(v); geo.append(c)
        names.append(k)
    if len(px) < 3:
        sys.exit('нужно не меньше трёх опор')
    P = np.c_[np.array(px, float), np.ones(len(px))]
    G = np.array(geo, float)
    M, *_ = np.linalg.lstsq(P, G, rcond=None)
    fit = P @ M
    resid = G - fit
    print('Опоры (невязка, км):')
    for n, f, g in zip(names, fit, G):
        print(f'  {n:30} {km(f, g):6.1f}')
    print(f'  средняя {np.mean([km(f, g) for f, g in zip(fit, G)]):.1f} км')

    out = {}
    for name, xy in task.get('targets', {}).items():
        lonlat = np.array([*xy, 1.0]) @ M
        if a.local:
            d = np.hypot(*(np.array(px, float) - xy).T)
            idx = np.argsort(d)[:a.local]
            w = 1 / np.maximum(d[idx], 1)
            lonlat = lonlat + (resid[idx] * w[:, None]).sum(0) / w.sum()
        out[name] = [round(float(lonlat[0]), 4), round(float(lonlat[1]), 4)]
        near = min(names, key=lambda n: km(out[name], G[names.index(n)]))
        print(f'{name}: {out[name]}  (ближайшая опора {near}, {km(out[name], G[names.index(near)]):.0f} км)')
    if out:
        json.dump(out, open(a.task + '.out.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
