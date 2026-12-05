import re
from idx import key,base
ids={}
_a=key.get('ACTION','IDS')
for l in (_a.decode('latin1') if _a else '').splitlines():
    m=re.match(r'\s*(\d+)\s+(\w+)\(',l)
    if m: ids.setdefault(int(m.group(1)),m.group(2))
ACT=re.compile(rb'AC\n(\d+)OB\n[^\n]*OB\nOB\n[^\n]*OB\nOB\n[^\n]*OB\n(-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+)"([^"]*)" "([^"]*)" ?AC')
def actions(name):
    d=key.get(name,'BCS')
    if not d: return []
    return [(ids.get(int(m.group(1)),m.group(1).decode()),int(m.group(2)),m.group(7).decode('latin1'),m.group(8).decode('latin1')) for m in ACT.finditer(d)]
if __name__=='__main__':
    import collections
    c=collections.Counter()
    for n in key.names('BCS'):
        for a in actions(n): c[a[0]]+=1
    print(c.most_common(60))
