import sys
from playwright.sync_api import sync_playwright
n=sys.argv[1]; pages=[int(x) for x in sys.argv[2:]]
with sync_playwright() as p:
  b=p.chromium.launch(); pg=b.new_page()
  pg.goto(f"http://localhost:8765/{n}.html",wait_until="networkidle",timeout=300000)
  for k in pages:
    print(k, pg.evaluate("""k=>{const p=document.getElementById('p'+k);const c=p.querySelector('.columnWrapper');
      return {ph:p.clientHeight, sh:c.scrollHeight, cols:[...c.children].map(e=>Math.round(e.getBoundingClientRect().bottom-p.getBoundingClientRect().top)).slice(-6)}}""",k))
