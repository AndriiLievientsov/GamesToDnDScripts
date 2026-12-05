# Чётность глав Части III: глава, начинающаяся на чётной странице книги, верстается с even=true
import json,subprocess,os
os.chdir('/home/claude/s6')
ORDER=['bg3_%02d'%i for i in range(1,32)]
def pages(n): return json.load(open(f'out/{n}/stats.json'))['pages'] if n!='bg3_19' else len(__import__('re').split(r'(?m)^\\page\s*$',open('out/bg3_19/bg3_19.md',encoding='utf-8').read()))
for it in range(6):
    p=5; todo=[]
    for n in ORDER:
        want=(p%2==0); c=json.load(open(f'cfg/{n}.json'))
        if bool(c.get('even'))!=want:
            c['even']=want; json.dump(c,open(f'cfg/{n}.json','w'),ensure_ascii=False,indent=1); todo.append(n)
        p+=pages(n)
    print('iter',it,'rerun',todo,'total',p-1,flush=True)
    if not todo: break
    for n in todo:
        out=subprocess.run(['./run_bg3.sh',n],capture_output=True,text=True,env=dict(os.environ,TMO='300')).stdout.strip(); print(out,flush=True)
        if n=='bg3_19':
            if os.path.exists('out/bg3_19/bg3_19_chapter.md'): os.remove('out/bg3_19/bg3_19_chapter.md')
            r=subprocess.run(['python3','tools/seqpack.py','bg3_19'],capture_output=True,text=True,env=dict(os.environ,HB_CSS='/home/claude/hbr/build/sim_a4.css')).stdout.strip().split('\n')[-1]; print(' seqpack',r,flush=True)
