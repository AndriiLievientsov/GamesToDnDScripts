import sys
from playwright.sync_api import sync_playwright
n=sys.argv[1]; ks=[int(x) for x in sys.argv[2:]]
with sync_playwright() as p:
  b=p.chromium.launch(); pg=b.new_page()
  pg.goto(f"http://localhost:8765/{n}.html",wait_until="networkidle",timeout=300000)
  for k in ks:
    print(k,pg.evaluate("""k=>{const p=document.getElementById('p'+k);const pr=p.getBoundingClientRect();const f=p.querySelector('.footnote');const ft=f?f.getBoundingClientRect().top-pr.top:pr.height-60;
      const cols=[0,0];p.querySelectorAll('.columnWrapper > *:not(.footnote):not(.pageNumber)').forEach(e=>{const r=e.getBoundingClientRect(); if(r.height>0&&(e.textContent.replace(/[\\s\\u00a0]/g,'')!=''||e.querySelector('img'))){const c=(r.left-pr.left)>pr.width/2?1:0; cols[c]=Math.max(cols[c],r.bottom-pr.top); if(r.width>pr.width*0.6){cols[1]=Math.max(cols[1],r.bottom-pr.top)}}});
      return {foot:Math.round(ft),colL:Math.round(cols[0]),colR:Math.round(cols[1])}}""",k))
