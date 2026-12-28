"""Audita resultados derivados. No usa red, precios crudos ni credenciales."""
import csv
from pathlib import Path
from decimal import Decimal as D
root=Path(__file__).resolve().parent
def read(name):
    with (root/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def main():
    z=read('sesiones.csv')
    assert len(z)==len(set(v['dia'] for v in z))==63
    scores={v['metodo']:v for v in read('economia.csv')}
    groups={}
    for k in ['E','V3','EXP','VAL','BOTH','V3_EXP','V3_VAL','V3_BOTH']:
        b=[r for r in z if all(r[x]=='True' for x in k.split('_'))]
        days=groups[k]={r['dia'] for r in b}
        t=scores[k]
        assert len(days)==int(t['n'])
        for col in ['neto','tension','neto60']:
            assert abs(sum(D(r[col]) for r in b)-D(t[col]))<D('0.0001')
        assert min(D(r['neto']) for r in b)==D(t['peor'])
        if k!='E':
            assert len(days-groups['V3'])==int(t['nuevas'])
            assert len(groups['V3']-days)==int(t['omitidas'])
        print(k,len(b),t['neto'],t['peor'])
    assert groups['BOTH']==groups['EXP']&groups['VAL']
    assert groups['EXP']<=groups['E'] and groups['VAL']<=groups['E']
    assert groups['V3_VAL']==groups['V3_BOTH']
if __name__=='__main__':main()
