# Чётность глав в книге: глава, начинающаяся на чётной странице, верстается с even=true; итерация до устойчивости
import json,subprocess,os
ORDER=['bg1_route','bg1_01','bg1_02','bg1_03','bg1_04','bg1_05','bg1_06','bg1_07','bg1_08','bg1_09','bg1_10','bg1_11','bg1_12','bg1_13','bg1_14','bg1_15','bg1_16','bg1_17','bg1_18','bg1_19','bg1_20','bg1_21','bg1_22']
def pages(n):
    if n=='bg1_route': return 1
    return json.load(open(f'out/{n}/stats.json'))['pages']
for it in range(6):
    p=4; todo=[]
    for n in ORDER:
        if n!='bg1_route':
            want=(p%2==0); c=json.load(open(f'cfg/{n}.json'))
            if bool(c.get('even'))!=want:
                c['even']=want; json.dump(c,open(f'cfg/{n}.json','w'),ensure_ascii=False,indent=1); todo.append(n)
        p+=pages(n) if n=='bg1_route' else 0
        if n!='bg1_route': p+=pages(n)
    print('iter',it,'rerun',todo,flush=True)
    if not todo: break
    for n in todo:
        out=subprocess.run(['./run_bg1.sh',n],capture_output=True,text=True).stdout.strip(); print(out,flush=True)
