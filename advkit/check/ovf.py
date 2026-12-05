import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
  b=p.chromium.launch(); pg=b.new_page()
  for n in sys.argv[1:]:
    pg.goto(f"http://localhost:8765/{n}.html",wait_until="networkidle",timeout=300000)
    print(n, pg.evaluate("document.querySelectorAll('.page').length"), pg.evaluate("[...document.querySelectorAll('.page')].filter(p=>{const c=p.querySelector('.columnWrapper')||p;return c.scrollHeight>p.clientHeight+2}).map(p=>p.id)"), 'bad img', pg.evaluate("[...document.images].filter(i=>i.complete&&!i.naturalWidth).length"))
