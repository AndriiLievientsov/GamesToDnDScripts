"""Итоговая книга Части III: python3 tools/bg3_final.py
обложка · титул с титрами · оглавление (по рендеру) · карта · главы · концовка; локальный рендер, проверка, файл для загрузки."""
# ссылки на картинки — raw.githubusercontent.com: jsDelivr не отдаёт файлы репозитория больше 50 МБ (05.12.2026)
_RAW = lambda t: t.replace('https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/', 'https://raw.githubusercontent.com/AndriiLievientsov/DnDPicture/master/')
import sys, os, re, json, glob
sys.path.insert(0, '/home/claude/s6'); os.environ.setdefault('HB_CSS', '/home/claude/hbr/build/sim_a4.css')
import brewkit
OUT = '/home/claude/s6/out'; C = 'https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/bg3/'
ORDER = ['bg3_%02d' % i for i in range(1, 32)]
CSS = r"""/* Формат A4 */
.page{width:210mm;height:296.8mm;}
.page .wide table{width:100%;}
/* Обложка, титул, оглавление, концовка — по образцу «Ледяных драконов» */
.page:has(.frontCover) .banner{font-size:0.9cm;width:11.4cm;background-size:100% 100%;}
.page:has(.frontCover) .footnote{font-size:0.5cm;line-height:1.25;width:80%;}
.page:has(.frontCover) h1{margin-top:1.4cm;font-size:1.9cm;line-height:1.8cm;text-shadow:0 0 0.35cm #000;}
.page:has(.frontCover) h2{font-size:0.75cm;letter-spacing:0.04cm;margin-top:0.35cm;text-shadow:0 0 0.25cm #000;}
.page .coverShade{position:absolute;inset:0;z-index:-1;background:linear-gradient(to bottom,rgba(10,6,4,0.85) 0,rgba(10,6,4,0.45) 30%,rgba(0,0,0,0) 46%,rgba(0,0,0,0) 70%,rgba(0,0,0,0.6) 100%);}
.page:has(.titlePage){columns:1;padding-top:1.1cm;}
.page:has(.titlePage)::after{display:none;}
.page:has(.titlePage) h1{text-align:center;font-size:0.95cm;line-height:1.1;margin:0;column-span:none;}
.page:has(.titlePage) .tsub{text-align:center;font-style:italic;margin:0.1cm 0 0;}
.page:has(.titlePage) hr{visibility:visible;width:9cm;height:0.35cm;margin:0.15cm auto 0.2cm;border:none;background-image:url('/assets/horizontalRule.svg');background-size:100% 100%;}
.page .tart{text-align:center;margin:0 0 0.3cm;}
.page .tart img{mix-blend-mode:multiply;}
.page .tart.soft img{-webkit-mask-image:radial-gradient(ellipse at center,#000 55%,transparent 72%);mask-image:radial-gradient(ellipse at center,#000 55%,transparent 72%);}
.page .credits{columns:2;column-gap:0.8cm;font-size:0.34cm;line-height:1.35;}
.page .credits p{margin:0 0 0.08cm;text-indent:0;}
.page .credits p + p{text-indent:0;}
.page .credits h5{font-size:0.37cm;margin:0.2cm 0 0.06cm;break-after:avoid;}
.page .credits h5:first-child{margin-top:0;}
.page .credits .fcp{font-size:0.26cm;font-style:italic;margin-top:0.14cm;}
.page:has(.toc){padding-top:1.2cm;}
.page .toc h3{font-size:0.42cm;margin-bottom:0.04cm;}
.page .toc ul li{line-height:1.3em;}
.page:has(.backCover) h4{color:#fff;font-size:0.5cm;margin:0.5cm 0 0.15cm;}
.page:has(.backCover) p{font-size:0.37cm;line-height:0.47cm;}
.page:has(.backCover) .lvl{font-style:italic;margin-top:0.3cm;}
"""
COVER = f"""{{{{frontCover}}}}

# Врата Балдура
## Кровь и Личинка

{{{{banner Приключение}}}}

{{{{footnote Часть III · Уровни 3–12}}}}

{{{{coverShade}}}}

![Арт: обложка, партия]({C}001_cover_party.jpg){{position:absolute,top:0,left:0,width:100%,height:100%,object-fit:cover,z-index:-2}}
"""
TITLE = f"""{{{{titlePage}}}}

# Врата Балдура
{{{{tsub
«Кровь и Личинка» · Часть III · Уровни 3–12 · 4–6 игроков
}}}}
___

{{{{tart,soft
![Арт: титул]({C}002_art_title_valley.jpg){{width:12.5cm}}
}}}}

{{{{credits
##### Приключение
По мотивам Baldur’s Gate 3.

**Адаптация для D&D 5e:** Андрей

**Вёрстка и редактура при участии** Claude (Anthropic)

##### Иллюстрации
**Обложка, титул, концовка и арты глав:** экраны загрузки, арты и кадры *Baldur’s Gate 3*, © Larian Studios, Wizards of the Coast. Концепт-арты художников Larian Studios: Мартейн Петерсен (Пролог), Дан Иоргулеску (главы 2 и 3), Герт-Ян ван де Пут (глава 10), Тим Вилмсен (глава 13) — по материалам bg3.wiki.

**Портреты приложения Р:** Эдвард Вандергот (Larian Studios) и рендеры персонажей *Baldur’s Gate 3*, © Larian Studios, — по материалам bg3.wiki.

**Карты:** рисованная карта региона и карты областей из *Baldur’s Gate 3*, © Larian Studios (карты областей — по bg3.wiki, fextralife.com и game-maps.com). Русские подписи и ключи на картах, схема Царства Теней — для этого издания.

##### Правила
Термины, заклинания, существа и предметы — по русским изданиям *Книги игрока*, *Бестиария* и *Руководства Мастера* D&D 5e.

##### Шрифты
Подписи на картах: Alegreya SC, Cormorant SC, Alegreya (SIL Open Font License 1.1).

{{{{fcp
Это неофициальный фанатский материал, разрешённый Политикой фанатского контента (Fan Content Policy). Не одобрен и не поддерживается Wizards of the Coast. Часть использованных материалов принадлежит Wizards of the Coast. ©Wizards of the Coast LLC.
}}}}

{{{{fcp
Baldur’s Gate III: Blood and Tadpole (RU) is unofficial Fan Content permitted under the Fan Content Policy. Not approved/endorsed by Wizards. Portions of the materials used are property of Wizards of the Coast. ©Wizards of the Coast LLC.
}}}}
}}}}
"""
ROUTE = f"""![Карта: приключение]({C}009_map_adventure.jpg){{position:absolute,width:296.8mm,height:210mm,left:-43.4mm,top:43.4mm,transform:rotate(90deg),object-fit:contain}}
"""
BACK = f"""{{{{backCover}}}}

# Конец трилогии
___

Больше века назад дети Баала, выросшие за стенами Кендлкипа, остановили Саревока у Врат Балдура, прошли Амн и поднялись к Трону Баала. Их потомки вернулись туда, где всё началось, — и снова решали, кем им стать: тем, во что их хотят превратить, или тем, кого они выбрали сами.

#### Врата Балдура
I. Наследие Баала · II. Тени Амна и Трон Баала · III. Кровь и Личинка

![Арт: концовка]({C}003_end_city-view.jpg){{position:absolute,top:0,left:0,width:100%,height:100%,object-fit:cover,z-index:-1,opacity:0.55}}
"""

def toc_md(entries):
    L = ['{{toc,wide', '# Оглавление', '']
    for n, t in entries: L.append(f'- ### [{{{{ {t}}}}}{{{{ {n}}}}}](#p{n})')
    return '\n'.join(L) + '\n}}\n'

def body():
    parts = [ROUTE] + [open(f'{OUT}/{n}/{n}.md', encoding='utf-8').read().strip() for n in ORDER]
    return '\n\n\\page\n\n'.join(parts)

def assemble(toc):
    return '\n\n\\page\n\n'.join([COVER, TITLE, toc, body(), BACK]) + '\n'

def heads(name):
    import asyncio
    from playwright.async_api import async_playwright
    JS = r"""()=>{const out=[];document.querySelectorAll('.pages>.page').forEach((p,i)=>{if(p.querySelector('.toc,.frontCover,.titlePage,.backCover'))return;
      p.querySelectorAll('h1').forEach(h=>{if(h.closest('.monster,.note,.descriptive'))return;out.push([i+1,h.textContent.trim()])});
      if(p.querySelector('img[alt="Карта: приключение"]')) out.push([i+1,'Карта приключения']);});return out;}"""
    async def go():
        async with async_playwright() as p:
            b = await p.chromium.launch(); pg = await b.new_page()
            await pg.goto(f'http://localhost:8765/{name}.html'); await pg.wait_for_timeout(1500)
            r = await pg.evaluate(JS); await b.close(); return r
    return asyncio.run(go())

def local(md):
    return '<style>\n' + CSS + '</style>\n\n' + md

if __name__ == '__main__':
    toc = toc_md([(0, 'x')])
    for it in range(4):
        md = assemble(toc); name = 'bg3_final'
        open(f'{brewkit.HB}/build/{name}.md', 'w', encoding='utf-8').write(local(md).replace(brewkit.CDN, brewkit.LOCAL))
        import subprocess
        subprocess.run(['node', 'render.mjs', f'build/{name}.md', os.environ['HB_CSS'], f'build/{name}.html'], cwd=brewkit.HB, check=True, capture_output=True)
        hs = heads(name)
        hs = sorted(hs, key=lambda x: x[0])
        new = toc_md([(n, t) for n, t in hs])
        print('iter', it, len(hs), 'entries')
        if new == toc: break
        toc = new
    open(f'{OUT}/final/bg3_final_local.md', 'w', encoding='utf-8').write(local(md))
    META = '```metadata\ntitle: Врата Балдура — Кровь и Личинка (Часть III) v4.6\ndescription: Приключение D&D 5e по мотивам Baldur’s Gate 3. Часть III трилогии, уровни 3–12, 4–6 игроков.\nrenderer: V3\ntheme: 5ePHB\nlang: ru\n```\n\n'
    open(f'{OUT}/final/Врата_Балдура_III_Кровь_и_Личинка_v4.6_Homebrewery.txt', 'w', encoding='utf-8').write(_RAW(META + '```css\n' + CSS + '```\n\n' + md))
    print(toc)
