import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
  b=p.chromium.launch(); pg=b.new_page()
  for n in sys.argv[1:]:
    pg.goto(f"http://localhost:8765/{n}.html",wait_until="networkidle",timeout=300000)
    r=pg.evaluate("""()=>[...document.querySelectorAll('.page')].map(p=>{const pr=p.getBoundingClientRect();
      const f=p.querySelector('.footnote'); const ft=f?f.getBoundingClientRect().top-pr.top:pr.height-60;
      let mb=0; p.querySelectorAll('.columnWrapper > *:not(.footnote):not(.pageNumber)').forEach(e=>{const r=e.getBoundingClientRect(); if(r.height>0 && r.width>0 && getComputedStyle(e).position!='absolute' && (e.textContent.replace(/\\s|\u00a0/g,'')!='' || e.querySelector('img'))) mb=Math.max(mb,r.bottom-pr.top)});
      return [p.id, Math.round(mb-ft)]}).filter(x=>x[1]>0)""")
    print(n,r)
