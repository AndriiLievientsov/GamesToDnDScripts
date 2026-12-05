#!/bin/bash
cd /home/claude/s6; export HB_CSS=/home/claude/hbr/build/sim_a4.css
for n in "$@"; do
  r=$(timeout ${TMO:-2400} python3 chapter.py cfg/$n.json 2>&1 | grep -v DBG | tail -1)
  echo "$n $(echo "$r" | python3 -c "import sys,json
try:
  s=json.loads(sys.stdin.read()); print('pages',s['pages'],'lost',s['lost'],'added',s['added'],'read',s['read'],'notes',s['notes'],'tables',s['tables'],'mon',s['monsters'],'over',s['overflow'])
except Exception as e: print('FAIL')") $( [ -z "$r" ] || echo "$r" | grep -q '^{' || echo "$r" | cut -c1-300)"
done
