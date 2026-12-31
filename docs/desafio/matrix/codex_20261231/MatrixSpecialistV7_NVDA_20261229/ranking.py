from prep import *
from collections import Counter
d=Path('resultado')
f,m,t,r=js('V7R.datos');alt=js('V7R.alt')
b=Counter()
rows=[]
for x,y in zip(r,alt):
    ref=x[13][0]//10
    code=x[13]
    valid=[v for v in y if v[3]==0]
    fee=2 if x[2]==4 else 1
    def eligible(j):
        return [v for v in valid if v[1]==0 and v[-3+j]>0]
    def best(lst,j):return min(lst,key=lambda v:(-v[-3+j]/(v[4]+fee),v[2]))
    zero=[v for v in valid if v[1]==0]
    assert best(eligible(0),0)[0]*10==code[4] and best(eligible(1),1)[0]*10==code[21]
    pp=[]
    for g in range(4):
        z=[v for v in valid if v[0]==g and v[-2]>0]
        if z:pp.append(min(z,key=lambda v:(-v[-1],v[1])))
    aa=next(v for v in pp if v[0]==ref)
    assert aa[0]*10+aa[1]==code[1]
    ac=[v for v in pp if v[-3]>0]
    v=best(ac,0) if ac else None
    assert (10*v[0]+v[1] if v else -1)==code[5]
    for j in range(8):
        assert code[j]==code[j+8]
        if j&2:assert code[j]==(-1 if x[4]==0 else code[j-2])
    base=next(v for v in zero if v[0]==ref)
    others=[v for v in zero if v[0]!=ref]
    e=[v for v in others if v[-3]>0]
    r0=base[-3]/(base[4]+fee)
    r1=max([v[-3]/(v[4]+fee) for v in others],default=None)
    rows.append([x[0],x[1],base[2],len(zero),len(e),r0,r1,code[4],x[14][4],x[14][6].get(str(x[15][0]))])
    b['solo_una' if not others else ('alternativas_sin_EV' if not e else 'alternativa_inferior')]+=1
    b['varias_valorables']+=bool(others)
    b['EV_mayor_en_dolares_fuera']+=any(v[-3]>base[-3] for v in others)
    b['entrada_v5_distinta_de_C']+=code[4]!=code[0]
    b['neto59positivo']+=x[14][6].get(str(x[15][0]),-1)>0
    b['persistencia']+=x[14][4]
with (d/'ranking.csv').open('w',newline='') as w:
    z=csv.writer(w);z.writerow(['fecha','min','dte','valorables','otras_positivas','ratio_ref','mejor_ratio_alterno','seleccion_C','persistencia','neto59_V5']);z.writerows(rows)
print(b)

