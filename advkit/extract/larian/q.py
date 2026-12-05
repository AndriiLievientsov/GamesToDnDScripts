"""q.py 'файл_подстрока' 'говорящий_подстрока' [слово...] — реплики из tsv диалогов"""
import csv,glob,os,sys,re
DD=os.path.expanduser('~/mnt/TTRPG novelization/01 Балдур Адаптация/_данные_игры_BG3/Диалоги')
f,s=sys.argv[1],sys.argv[2]; ws=[w.lower() for w in sys.argv[3:]]; n=0
for p in sorted(glob.glob(DD+'/_*.tsv')):
    for r in csv.reader(open(p,encoding='utf-8'),delimiter='\t',quoting=csv.QUOTE_NONE):
        if len(r)<6 or f not in r[0] or s.lower() not in r[2].lower(): continue
        if ws and not all(w in r[4].lower() for w in ws): continue
        print('[%s %s] %s: %s'%(r[0][:-4],r[1],r[2][:18],r[4][:200])); n+=1
        if n>=int(os.environ.get('N','8')): sys.exit()
