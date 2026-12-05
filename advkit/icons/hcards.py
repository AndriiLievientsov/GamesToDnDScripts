import json,re
c=json.load(open('cards.json',encoding='utf-8'))
C='https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/'
OV={'1':{'«Бич Эльфов», пояс непрокалывания':('«Бич Эльфов», пояс непрокалывания','+1 к КД против колющего урона'),
         '«Предатель»':(None,'Копьё, необычное. +1 к броскам атаки и урона.'),
         'Меч Хаоса':(None,'Длинный меч, редкий (требуется настройка). +1 к броскам атаки и урона; раз в ход при попадании по живому существу владелец восстанавливает 2 хита.'),
         'Плащ Балдурана':(None,'Чудесный предмет, необычный (требуется настройка). Как плащ защиты (Руководство Мастера): +1 к КД и спасброскам.')},
    '2':{'Ботинки «Усталые Шорохи»':(None,'Как эльфийские сапоги (Руководство Мастера), необычные.'),
         'Посох грома и молнии':(None,'Как одноимённый посох (Руководство Мастера), очень редкий, требуется настройка.'),
         'Карсомир':(None,'Двуручный меч, легендарный (требуется настройка паладином). Как святой мститель (Руководство Мастера); в руках не паладина это двуручный меч +1.'),
         'Посох леса':(None,'Как одноимённый посох (Руководство Мастера), редкий, требуется настройка друидом.'),
         'Чёрный клинок':(None,'Длинный меч, очень редкий (требуется настройка). +2 к броскам атаки и урона; убив им существо, владелец получает 10 временных хитов; пока меч в руке, владелец не может быть очарован или испуган.'),
         'Риннский светильник, чёрное сердце Бодхи':('SKIP',None)}}
res={}
for p in '12':
    out=[];seen=set()
    for row,rr,kind,nm,tx in c[p]:
        o=OV[p].get(row)
        if o and o[0]=='SKIP': continue
        if kind=='skip' and not o: continue
        name=(o[0] if o and o[0] else (nm or row)); text=o[1] if o else tx
        name=re.sub(r'\s*\([^)]*\)','',name).strip()
        if rr in seen: continue
        seen.add(rr)
        text=text[0].upper()+text[1:]
        out.append(f"{{{{card\n##### {name}\n![]({C}bg{p}/icons/{rr}.png){{width:32mm,display:block,margin-left:auto,margin-right:auto,margin-bottom:2mm}}\n{text}\n}}}}")
    pages=['{{cards\n'+'\n'.join(out[i:i+9])+'\n}}\n' for i in range(0,len(out),9)]
    res[p]=pages; print(p,len(out),'cards',len(pages),'pages')
    for o in out: print('   ',o.split('\n')[1][6:],'|',o.split('\n')[3][:90])
json.dump(res,open('hcards.json','w',encoding='utf-8'),ensure_ascii=False)
