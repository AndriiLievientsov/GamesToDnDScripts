"""Оглавление по готовой книге: python3 tools/toc.py <книга> [--cover A|B] [--levels 2]
Рендерит финальную сборку, собирает заголовки # и ## с реальными номерами страниц (учтены обложка, титры
и само оглавление), пишет out/final/<книга>_toc.md и пересобирает книгу; повторяет, пока номера не сойдутся.
Формат — как у генератора оглавления Homebrewery: - ### [{{ Глава}}{{ N}}](#pN).
"""
import sys, os, subprocess, json, asyncio
sys.path.insert(0, '/home/claude/s6'); sys.path.insert(0, '/home/claude/s6/tools')
import final
from brewkit import HB, CDN, LOCAL
from playwright.async_api import async_playwright

JS = r"""(EXTRA)=>{const out=[];const seen={};document.querySelectorAll('.pages>.page').forEach((p,i)=>{
 if(p.querySelector('.toc,.frontCover,.titlePage,.backCover')) return;
 p.querySelectorAll('h1,h2').forEach(h=>{ if(h.closest('.monster,.toc,.note,.descriptive')) return;
  if(getComputedStyle(h).getPropertyValue('--TOC').trim()==='exclude') return;
  const t=h.textContent.trim(); if(t) out.push([i+1,h.tagName,t]);});
 for(const [alt,title] of EXTRA){ if(seen[alt]) continue; if([...p.querySelectorAll('img')].some(m=>m.alt===alt)){seen[alt]=1; out.push([i+1,'H1',title]);} }});
 return {n:document.querySelectorAll('.pages>.page').length, h:out};}"""


# главы без заголовка: (alt первой картинки, строка оглавления)
EXTRA = {'doip': [['Карта для игроков', 'Карты для игроков']]}
K = None


def render_html(md, name):
    open(f'{HB}/build/{name}.md', 'w', encoding='utf-8').write(md.replace(CDN, LOCAL))
    subprocess.run(['node', 'render.mjs', f'build/{name}.md', '/home/claude/pilot/sim.css', f'build/{name}.html'],
                   cwd=HB, capture_output=True, check=True)


async def heads(name):
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto(f'http://localhost:8765/{name}.html'); await pg.wait_for_timeout(1500)
        r = await pg.evaluate(JS, EXTRA.get(K, [])); await b.close(); return r


def toc_md(hs, levels):
    L = ['{{toc,wide', '# Оглавление', '']
    for pg, tag, t in hs:
        if tag == 'H1':
            L.append(f'- ### [{{{{ {t}}}}}{{{{ {pg}}}}}](#p{pg})')
        elif levels >= 2:
            L.append(f'  - #### [{{{{ {t}}}}}{{{{ {pg}}}}}](#p{pg})')
    L.append('}}')
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    k = sys.argv[1]; K = k
    v = sys.argv[sys.argv.index('--cover') + 1] if '--cover' in sys.argv else 'A'
    lv = int(sys.argv[sys.argv.index('--levels') + 1]) if '--levels' in sys.argv else 2
    os.makedirs(final.FINAL, exist_ok=True)
    tm = None; prev = None
    for it in range(5):
        md = final.build(k, v, tm)
        name = f'{k}_final'
        render_html(md, name)
        r = asyncio.run(heads(name))
        sig = json.dumps(r['h'], ensure_ascii=False)
        print(f'итерация {it}: страниц {r["n"]}, заголовков {len(r["h"])}')
        if sig == prev:
            break
        prev = sig; tm = toc_md(r['h'], lv)
    open(f'{final.FINAL}/{k}_toc.md', 'w', encoding='utf-8').write(tm)
    open(f'{final.FINAL}/{k}_final.md', 'w', encoding='utf-8').write(md)
    json.dump(r, open(f'{final.FINAL}/{k}_heads.json', 'w'), ensure_ascii=False, indent=0)
    print('готово:', f'{final.FINAL}/{k}_final.md', r['n'], 'стр.')
