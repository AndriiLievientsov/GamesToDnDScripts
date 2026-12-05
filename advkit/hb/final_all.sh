#!/bin/bash
# Этап 7: полная финальная сборка книги: оглавление → проверка → превью → PDF
# bash tools/final_all.sh doip slw sdw dc
cd /home/claude/s6
for k in "$@"; do
  python3 tools/toc.py $k | tail -1
  rm -rf out/final/$k && mkdir -p out/final/$k/preview
  python3 /home/claude/pilot/check.py http://localhost:8765/${k}_final.html out/final/$k/p > out/final/$k/check.txt
  python3 tools/mkpdf.py ${k}_final out/final/$k/$k.pdf
  pdfinfo out/final/$k/$k.pdf | grep Pages
  python3 - "$k" <<'E'
import ast, glob, sys
from PIL import Image
k = sys.argv[1]
r = [ast.literal_eval(l) for l in open(f'out/final/{k}/check.txt') if l.startswith('{')]
print(k, 'страниц', len(r), 'переполнения:', [(x['id'], x['over']) for x in r if x['over']],
      'висячие:', [(x['id'], x['widows']) for x in r if x['widows']])
import subprocess, os
os.makedirs(f'/tmp/pd/{k}', exist_ok=True)
for f in glob.glob(f'/tmp/pd/{k}/*'): os.remove(f)
subprocess.run(['pdftoppm', '-q', '-r', '50', '-jpeg', f'out/final/{k}/{k}.pdf', f'/tmp/pd/{k}/q'], check=True)
fs = sorted(glob.glob(f'/tmp/pd/{k}/q-*.jpg'))
for s in range(0, len(fs), 12):
    ims = [Image.open(f) for f in fs[s:s + 12]]; W, H = ims[0].size
    O = Image.new('RGB', (W * 4, H * 3), 'white')
    for i, im in enumerate(ims): O.paste(im, ((i % 4) * W, (i // 4) * H))
    O.thumbnail((2400, 2400)); O.save(f'out/final/{k}/preview/{k}_{s+1:03d}-{min(s+12,len(fs)):03d}.jpg', quality=80)
E
  echo "fonts not embedded: $(pdffonts out/final/$k/$k.pdf | awk 'NR>2 && $(NF-4)!="yes"' | wc -l)"
  pdfimages -list out/final/$k/$k.pdf | awk 'NR>2{n++; if($4<=1||$5<=1)z++} END{print "images "n", empty "z+0}'
  ls -la out/final/$k/$k.pdf | awk '{printf "size %.1f MB\n", $5/1048576}'
done
