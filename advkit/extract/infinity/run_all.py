# Полная выгрузка игры: python run_all.py   (профиль — IE_PROFILE, по умолчанию BG2EE)
# Windows (PowerShell):  $env:PYTHONUTF8=1; $env:IE_OUT="...\_данные_игры_BG2EE"; python run_all.py
# Linux:                 PYTHONUTF8=1 IE_OUT=... python3 run_all.py
import subprocess,sys,os,time
HERE=os.path.dirname(os.path.abspath(__file__))
STEPS=['labels.py','build.py','propagate.py','render_dlg.py','quests.py','render_loc.py','render_txt.py','items_creatures.py']
only=sys.argv[1:]
env=dict(os.environ,PYTHONUTF8='1')
for s in STEPS:
    if only and s not in only: continue
    t=time.time(); print('==',s,flush=True)
    r=subprocess.run([sys.executable,os.path.join(HERE,s)],cwd=HERE,env=env)
    print('   ',round(time.time()-t,1),'с',flush=True)
    if r.returncode: sys.exit(f'Ошибка на шаге {s}')
print('Готово')
