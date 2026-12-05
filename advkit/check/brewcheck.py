"""brew.txt -> локальный рендер hbr/build/<name>.html + проверка: python3 brewcheck.py brew.txt name"""
import re,sys,subprocess
src,name=sys.argv[1],sys.argv[2]
s=open(src,encoding='utf-8').read()
m=re.match(r'```metadata\n.*?\n```\n\n```css\n(.*?)```\n\n',s,re.S)
md='<style>\n'+m.group(1)+'</style>\n\n'+s[m.end():] if m else s
md=md.replace('https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/','http://localhost:8765/art/')
open(f'/home/claude/hbr/build/{name}.md','w',encoding='utf-8').write(md)
r=subprocess.run(['node','render.mjs',f'build/{name}.md','build/sim_a4.css',f'build/{name}.html'],cwd='/home/claude/hbr',capture_output=True,text=True)
print(r.stdout.strip()[-200:],r.stderr[-300:])
