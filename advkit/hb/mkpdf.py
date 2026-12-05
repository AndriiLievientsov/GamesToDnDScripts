"""PDF из отрендеренной книги: python3 tools/mkpdf.py <name> <out.pdf>
Берёт http://localhost:8765/<name>.html (после toc.py/render), Letter, фон включён, поля 0.
Ждёт загрузки всех картинок и шрифтов."""
import sys, asyncio
from playwright.async_api import async_playwright


async def main(name, out):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page()
        await pg.goto(f'http://localhost:8765/{name}.html', wait_until='networkidle', timeout=300000)
        await pg.evaluate("document.querySelectorAll('img').forEach(i=>i.loading='eager')")
        h = await pg.evaluate("document.body.scrollHeight")
        for y in range(0, h, 900):
            await pg.evaluate(f"window.scrollTo(0,{y})"); await pg.wait_for_timeout(40)
        await pg.wait_for_timeout(2000)
        await pg.evaluate("""async()=>{await document.fonts.ready;
          await Promise.all([...document.images].map(i=>i.complete?0:new Promise(r=>{i.onload=i.onerror=r})));}""")
        bad = await pg.evaluate("[...document.images].filter(i=>!i.naturalWidth||!i.getBoundingClientRect().height).map(i=>i.src)")
        if bad:
            print('НЕ ЗАГРУЖЕНЫ:', bad)
        await pg.emulate_media(media='screen')
        await pg.add_style_tag(content=('@page{size:210mm 297mm;margin:0}' if len(sys.argv)>3 and sys.argv[3]=='A4' else '')+'body{background:none!important}.pages{padding:0!important}'
                               '.pages>.page{margin:0!important;box-shadow:none!important;break-after:page}')
        await pg.pdf(path=out, format=(sys.argv[3] if len(sys.argv)>3 else 'Letter'), print_background=True, prefer_css_page_size=True,
                     margin={'top': '0', 'bottom': '0', 'left': '0', 'right': '0'})
        n = await pg.evaluate("document.querySelectorAll('.pages>.page').length")
        print('страниц в рендере:', n)
        await b.close()

asyncio.run(main(sys.argv[1], sys.argv[2]))
