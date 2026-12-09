"""Генерация артов по plan.json через ComfyUI (локально, Flux.1 dev fp8 + апскейлер).

  python -m advkit art-gen plan.json --out <папка> [--variants 4] [--only p14_1,p16_2]
         [--host http://127.0.0.1:8188] [--ckpt flux1-dev-fp8.safetensors] [--steps 24]
         [--upscale 4x-UltraSharp.safetensors] [--no-upscale] [--seed 1000]

Для каждого места — N вариантов: <out>/<id>/v1.png … и <out>/index.html (лист-превью по страницам).
Повторный запуск пропускает готовые файлы (продолжение после обрыва).
Перед стартом выгружает модели Ollama из видеопамяти (16 ГБ на двоих не хватает).
"""
import argparse, json, time, urllib.request, urllib.parse, urllib.error, html, random
from pathlib import Path


def http(url, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'} if data else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        return json.loads(raw) if r.headers.get('Content-Type', '').startswith('application/json') else raw


def free_ollama(host='http://localhost:11434'):
    try:
        for m in http(host + '/api/ps', timeout=5).get('models', []):
            http(host + '/api/generate', {'model': m['name'], 'keep_alive': 0}, timeout=30)
            print(f'  Ollama: выгружена {m["name"]}')
    except Exception:
        pass


def workflow(prompt, negative, w, h, seed, a):
    wf = {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': a.ckpt}},
        '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['1', 1]}},
        '3': {'class_type': 'FluxGuidance', 'inputs': {'conditioning': ['2', 0], 'guidance': a.guidance}},
        '4': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['2', 0]}},
        '5': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': w, 'height': h, 'batch_size': 1}},
        '6': {'class_type': 'KSampler', 'inputs': {
            'model': ['1', 0], 'positive': ['3', 0], 'negative': ['4', 0], 'latent_image': ['5', 0],
            'seed': seed, 'steps': a.steps, 'cfg': 1.0, 'sampler_name': 'euler', 'scheduler': 'simple',
            'denoise': 1.0}},
        '7': {'class_type': 'VAEDecode', 'inputs': {'samples': ['6', 0], 'vae': ['1', 2]}},
    }
    last = '7'
    if a.trim > 0:                          # срезать поля: Flux любит рисовать «подписи» в углах
        cw, ch = int(w * (1 - 2 * a.trim)) // 8 * 8, int(h * (1 - 2 * a.trim)) // 8 * 8
        wf['12'] = {'class_type': 'ImageCrop', 'inputs': {'image': ['7', 0], 'width': cw, 'height': ch,
                                                          'x': (w - cw) // 2, 'y': (h - ch) // 2}}
        last = '12'
    if not a.no_upscale:
        wf['8'] = {'class_type': 'UpscaleModelLoader', 'inputs': {'model_name': a.upscale}}
        wf['9'] = {'class_type': 'ImageUpscaleWithModel', 'inputs': {'upscale_model': ['8', 0], 'image': [last, 0]}}
        wf['10'] = {'class_type': 'ImageScaleBy', 'inputs': {'image': ['9', 0], 'upscale_method': 'lanczos',
                                                             'scale_by': 0.5}}   # 4x → итог 2x
        last = '10'
    wf['11'] = {'class_type': 'SaveImage', 'inputs': {'images': [last, 0], 'filename_prefix': 'advkit_art'}}
    return wf


def run_one(a, wf):
    cid = 'advkit-' + str(random.randint(0, 1 << 30))
    pid = http(a.host + '/prompt', {'prompt': wf, 'client_id': cid})['prompt_id']
    t0 = time.time()
    while True:
        time.sleep(2)
        hist = http(a.host + f'/history/{pid}')
        if pid in hist:
            st = hist[pid].get('status', {})
            if st.get('status_str') == 'error':
                msgs = [m for m in st.get('messages', []) if m[0] == 'execution_error']
                raise RuntimeError(str(msgs[-1][1].get('exception_message', msgs))[:300] if msgs else 'ошибка ComfyUI')
            for node in hist[pid]['outputs'].values():
                for im in node.get('images', []):
                    q = urllib.parse.urlencode({'filename': im['filename'], 'subfolder': im['subfolder'],
                                                'type': im['type']})
                    return http(a.host + '/view?' + q, timeout=120), time.time() - t0
        if time.time() - t0 > 900:
            raise RuntimeError('нет ответа ComfyUI 15 минут')


def sheet(plan, out):
    rows = []
    for s in plan['slots']:
        d = out / s['id']
        imgs = sorted(d.glob('v*.png')) if d.exists() else []
        if not imgs:
            continue
        cells = ''.join(f'<figure><a href="{s["id"]}/{p.name}"><img src="{s["id"]}/{p.name}"></a>'
                        f'<figcaption>{p.stem}</figcaption></figure>' for p in imgs)
        rows.append(f'<section><h2>{html.escape(s["id"])} · стр. {s["page"]} · {s["kind"]} · '
                    f'{html.escape(s["subject"] or s["alt"])}</h2><p>{html.escape(s["heading_before"])}</p>'
                    f'<div class="row">{cells}</div></section>')
    (out / 'index.html').write_text(
        '<!doctype html><meta charset="utf-8"><title>Арты — варианты</title><style>body{font:14px sans-serif;'
        'background:#222;color:#eee;margin:20px}.row{display:flex;gap:10px;flex-wrap:wrap}figure{margin:0}'
        'img{height:260px;border:1px solid #555}h2{font-size:16px;margin:24px 0 4px}</style>'
        + ''.join(rows), encoding='utf-8')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('plan'); ap.add_argument('--out', required=True)
    ap.add_argument('--variants', type=int, default=4); ap.add_argument('--only')
    ap.add_argument('--host', default='http://127.0.0.1:8188')
    ap.add_argument('--ckpt', default='flux1-dev-fp8.safetensors')
    ap.add_argument('--upscale', default='4x-UltraSharp.safetensors'); ap.add_argument('--no-upscale', action='store_true')
    ap.add_argument('--steps', type=int, default=24); ap.add_argument('--guidance', type=float, default=3.5)
    ap.add_argument('--seed', type=int, default=1000)
    ap.add_argument('--trim', type=float, default=0.04, help='доля полей, срезаемых с каждой стороны')
    ap.add_argument('--first', type=int, default=1, help='с какого номера варианта начинать (новые сиды)')
    ap.add_argument('--wait', type=int, default=0, help='сколько секунд ждать запуска ComfyUI')
    a = ap.parse_args(argv)
    plan = json.loads(Path(a.plan).read_text(encoding='utf-8'))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    while True:
        try:
            http(a.host + '/system_stats', timeout=5); break
        except Exception:
            if time.time() - t0 < a.wait:
                time.sleep(5); continue
            raise SystemExit(f'ComfyUI не отвечает на {a.host}: запустите run_nvidia_gpu.bat и дождитесь «To see the GUI go to…»')
    only = set(a.only.split(',')) if a.only else None
    todo = [s for s in plan['slots'] if s.get('prompt') and (not only or s['id'] in only)]
    skipped = [s['id'] for s in plan['slots'] if not s.get('prompt') and (not only or s['id'] in only)]
    print(f'art-gen: мест {len(todo)} × {a.variants} вариантов; без промта пропущено: {len(skipped)}')
    free_ollama()
    made = errs = 0; t_all = time.time()
    for s in todo:
        d = out / s['id']; d.mkdir(exist_ok=True)
        full = f"{s['prompt']}. {s['composition']}. {plan['style']}"
        (d / 'prompt.txt').write_text(full + f"\n\n# негатив (Flux dev его не использует): {plan['negative']}\n",
                                      encoding='utf-8')
        w, h = s['size']
        for v in range(a.first, a.first + a.variants):
            f = d / f'v{v}.png'
            if f.exists():
                continue
            seed = a.seed + int(s['page']) * 100 + v
            try:
                png, dt = run_one(a, workflow(full, plan['negative'], w, h, seed, a))
                f.write_bytes(png); made += 1
                print(f'  {s["id"]} v{v}: {dt:.0f} с')
            except (RuntimeError, urllib.error.URLError) as e:
                errs += 1; print(f'  ! {s["id"]} v{v}: {e}')
                if errs >= 3 and made == 0:
                    raise SystemExit('Три ошибки подряд без единой картинки — проверьте модели в ComfyUI')
        sheet(plan, out)
    sheet(plan, out)
    print(f'Готово: новых картинок {made}, ошибок {errs}, время {(time.time()-t_all)/60:.1f} мин. Превью: {out / "index.html"}')


if __name__ == '__main__':
    main()
