import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../package/usr/lib/macmint-desktop'))
import keymap as k
def run(seq,mode='app',codes=dict(q=30,h=35,m=39,f=33,i=23,u=22,period=51)):
    o=[];e=k.Engine(lambda c,v:o.append((c,v)),lambda n:o.append(n)); e.mode=mode;e.codes=codes
    for c,v in seq:e.key(c,v)
    assert not e.out and not e.keys, (seq,e.out,e.keys)
    down=set()
    for x in o:
        if isinstance(x,tuple) and x[1]==1: assert x[0] not in down; down.add(x[0])
        elif isinstance(x,tuple) and x[1]==0: down.remove(x[0])
    assert not down
    r=[];h=[]
    for x in o:
        if isinstance(x,str): r.append(x);continue
        c,v=x
        if c in k.MODIFIERS: (h.append if v else h.remove)(c)
        elif v: r.append((tuple(sorted(h)),c))
    return r
M,C,S,A=125,29,42,56
def chord(*c): return [(x,1) for x in c]+[(x,0) for x in reversed(c)]
T=[('copy',chord(M,46),'app',[((C,),46)]),('term copy',chord(M,46),'terminal',[((C,S),46)]),('term ^C',chord(C,46),'terminal',[((C,),46)]),
('quit az',chord(M,30),'app',['quit']),('min',chord(M,39),'app',['minimize']),('spot',chord(M,57),'app',['spotlight']),
('left',chord(M,105),'app',[((),102)]),('sel left',chord(M,S,105),'app',[((S,),102)]),('up',chord(M,103),'app',[((C,),102)]),
('files up',chord(M,103),'files',[((A,),103)]),('trash',chord(M,14),'files',[((),111)]),('del line',chord(M,14),'app',[((S,),102),((),14)]),
('word',chord(A,105),'app',[((C,),105)]),('space',chord(C,106),'app',['space-right']),('shot',chord(M,S,5),'app',['shot-area']),
('lock',chord(C,M,30),'app',['lock']),('grave',chord(M,41),'app',[((A,),41)]),('raw',chord(M,46),'raw',[((),46)] ),
('tab',[(M,1),(15,1),(15,0),(15,1),(15,0),(M,0)],'app',[((A,),15),((A,),15)]),('repeat',[(M,1),(105,1),(105,2),(105,0),(M,0)],'app',[((),102)]*2),
('early release',[(M,1),(46,1),(M,0),(46,0)],'app',[((C,),46)]),('devtools',chord(M,A,23),'browser',[((C,S),23)]),('altgr',chord(100,3),'app',[((),100),((),3)])]
for n,s,m,x in T:
    g=run(s,m)
    if n=='raw': g=[g[-1]]; x=[((125,),46)]
    assert g==x,(n,g,x)
import random
random.seed(1)
for _ in range(20000):
    held=set();seq=[]
    for _ in range(12):
        c=random.choice([M,C,S,A,126,15,46,57,105,103,14,30,41])
        if c in held: held.discard(c);seq.append((c,0))
        else: held.add(c);seq.append((c,1))
    seq+=[(c,0) for c in held]; run(seq,random.choice(list(k.MODES)))
print('ok',len(T))
