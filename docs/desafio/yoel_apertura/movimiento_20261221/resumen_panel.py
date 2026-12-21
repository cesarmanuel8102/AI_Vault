"""Reúne estadísticas de las corridas, expresadas en sus distintas unidades."""
from pathlib import Path
import csv,json
r=Path(__file__).resolve().parent
def compact(folder):return json.loads((r/folder/'result.json').read_text())['runtimeStatistics']
def write(name,rows):
    with (r/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
q=compact('cruce_qc');c=compact('cartera');s=compact('evaluacion')
assert int(q['Evaluated'])==int(c['Closed'])==85
rows=[];ops=[];after=[]
for group,open_group in [('ETF','ETF'),('TOP50','ACC')]:
    for a in ('pre','graf','conf'):
        n,x,lo,hi,y25,y26=json.loads(q['Timing '+group+a])
        rows.append(dict(grupo=group,metodo=a,dias_comparables=n,sorpresa_diferencial_pb=x,IC95_lo=lo,IC95_hi=hi,ano2025=y25,ano2026=y26))
    for a in ('todas','pre','graf','conf','pre_lado','graf_lado','conf_lado'):
        n,days,w,net,worst,ex=json.loads(q['Opciones '+group+a])
        ops.append(dict(grupo=group,metodo=a,operaciones=n,dias=days,ganadoras=w,neto_USD=net,peor_USD=worst,sin_mejor_dia_USD=ex))
    for y in ('full','2025','2026'):
        a,b,days,paired=json.loads(s[open_group+y])
        for sel,row in [('resto',a),('expansion',b)]:
            n,move,pos,ret,np,mean,net=row
            after.append(dict(grupo=group,periodo=y,lista=sel,casos_completos=n,expansion_pct=move,favorable_primero_pct=pos,ret_direccional_pb=ret,n_con_profundidad=np,pnl_medio_sombra_USD=mean,pnl_suma_sombra_USD=net))
assert abs(sum(x['neto_USD'] for x in ops if x['metodo']=='todas')-float(c['Net Profit'].replace('$','').replace(',','')))<.02
write('preapertura_timing.csv',rows);write('preapertura_opciones.csv',ops);write('postapertura_expansion.csv',after)
print('Verificado: 85 operaciones y 6 comparaciones temporales.')

