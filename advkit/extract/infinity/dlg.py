import struct,re
from idx import key,ru,en,U,H
import ie
def parse(name):
    d=key.get(name,'DLG')
    if not d or d[:8]!=b'DLG V1.0': return None
    ns,os_,nt,ot,ost,nst,ott,ntt,oa,na=struct.unpack_from('<10I',d,8)
    flags=U(d,0x30) if os_>=0x34 else 0
    def scr(off,n):
        out=[]
        for i in range(n):
            o,l=struct.unpack_from('<II',d,off+i*8)
            out.append(d[o:o+l].decode('latin1').strip())
        return out
    st_tr=scr(ost,nst); tr_tr=scr(ott,ntt); acts=scr(oa,na)
    states=[]
    for i in range(ns):
        s,ft,n,ti=struct.unpack_from('<4I',d,os_+i*16)
        states.append(dict(text=s,first=ft,n=n,trig=st_tr[ti] if ti!=0xffffffff and ti<len(st_tr) else ''))
    trans=[]
    for i in range(nt):
        f,t,j,ti,ai=struct.unpack_from('<5I',d,ot+i*32)
        nd=ie.resref(d,ot+i*32+20); nx=U(d,ot+i*32+28)
        trans.append(dict(flags=f,text=t if f&1 else None,journal=j if f&16 else None,
            trig=tr_tr[ti] if f&2 and ti<len(tr_tr) else '',act=acts[ai] if f&4 and ai<len(acts) else '',
            end=bool(f&8),dlg=nd,state=nx,jtype=('solved' if f&256 else 'unsolved' if f&64 else 'note' if f&16 else '')))
    return dict(name=name,states=states,trans=trans,flags=flags)
STRFN=re.compile(r'(DisplayString\w*|DisplayStringHead\w*|FloatMessage\w*|AddJournalEntry|EraseJournalEntry|SetTokenObject|SetName|DisplayStringNoName\w*|DisplayStringWait\w*|StartCutSceneEx|SetPlayerSound|StringCompare)\(([^)]*)\)')
NUM=re.compile(r'(?<![\w"])(\d{3,6})(?![\w"])')
def resolve_strs(code):
    extra=[]
    for m in STRFN.finditer(code):
        for n in NUM.findall(m.group(2)):
            t=ru(int(n))
            if t: extra.append(f'{n}: «{t}»')
    return extra
def clean(code):
    return re.sub(r'\s*\n\s*','; ',code.strip())
def q(t): return t.replace('\r','').replace('\n','  \n> ') if t else t
def render(dl, title_map, speaker_line=''):
    name=dl['name']; out=[]
    out.append(f'### {name}' + (f' — {speaker_line}' if speaker_line else ''))
    entry=[i for i,s in enumerate(dl['states']) if s['trig']]
    if entry: out.append(f'*Входные состояния (с условием): {", ".join(map(str,entry))}*')
    for i,s in enumerate(dl['states']):
        out.append('')
        hdr=f'**[{name} {i}]**'
        if s['trig']: hdr+=f' `если: {clean(s["trig"])}`'
        out.append(hdr)
        r=ru(s['text']); e=en(s['text'])
        out.append(f'> **NPC:** {q(r)}')
        if e and e!=r: out.append(f'> *EN:* {q(e)}')
        for k in range(s['first'],s['first']+s['n']):
            if k>=len(dl['trans']): break
            t=dl['trans'][k]
            parts=[]
            if t['text'] is not None:
                parts.append(f'«{ru(t["text"])}»'.replace('\n',' '))
                ee=en(t['text']).replace('\n',' ')
                if ee: parts.append(f'(*{ee}*)')
            else: parts.append('*(без ответа)*')
            if t['trig']: parts.append(f'`если: {clean(t["trig"])}`')
            if t['act']:
                parts.append(f'`действие: {clean(t["act"])}`')
                ex=resolve_strs(t['act'])
                if ex: parts.append('[строки: '+' | '.join(ex)+']')
            if t['journal'] is not None:
                parts.append(f'📓 журнал ({t["jtype"]}): «{ru(t["journal"])}»'.replace('\n',' '))
            if t['end']: parts.append('→ конец')
            else:
                tgt=t['dlg'] if t['dlg']!=name else ''
                parts.append(f'→ [{(tgt+" ") if tgt else ""}{t["state"]}]' if tgt else f'→ {t["state"]}')
            out.append('- '+' '.join(parts))
    return '\n'.join(out)
if __name__=='__main__':
    import sys
    dl=parse(sys.argv[1]); print(render(dl,{})[:6000])
