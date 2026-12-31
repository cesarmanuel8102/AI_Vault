from prep import *
import numpy as np,pandas as pd
R=Path('resultado')
out=[read('hallazgos.md')]
def table(head,rows):
    return '\n'.join(['|'+'|'.join(head)+'|','|---|'+'---:|'*(len(head)-1)] + ['|'+'|'.join(a)+'|' for a in rows])
def fmt(x,p=0):
    return '—' if pd.isna(x) else f'{x:.{p}f}'.replace('.',',')
frames={};acc=[];loss=[]
cls=['Rango','Subida sostenida','Subida revertida','Bajada sostenida','Bajada revertida']
for t,title in [('DYN','2022 al 28 de diciembre de 2026'),('ANT','2019–2021'),('HIST','Abril 2016–2018')]:
    p=R/t
    if not (p/'pares.csv').exists():continue
    a=js(t+'.id.json');rt=js(t+'.qc.json')['runtimeStatistics'];v=json.loads(rt['Windows24'])
    url=f"https://www.quantconnect.com/project/{a['projectId']}/{a['backtestId']}"
    for key in ['carteras','prediccion','trayectoria','pares']:
        frames.setdefault(key,[]).append(pd.read_csv(p/(key+'.csv')).assign(periodo=t,QC=url))
    f,g,z,c=[h[-1] for h in frames.values()]
    out.extend(['## '+title,f"[QC {a['projectId']} · {a['backtestId']}]({url}) · "+' · '.join(f'[{k}]({t}/{k}.csv)' for k in frames),
       f"{v['broad']} ventanas amplias, {v['admitted']} admitidas, {v['choices']} alternativas de contrato incluida la original. Sin cierre en el conjunto amplio fuera de cartera, {v.get('unresolvedBroad',0)}. Etiquetas de trayectoria ausentes [amplias, admitidas] = {rt['Bad24']}."])
    out.append(table(['Política','Cierres','Acierto %','Neto','Peor cierre*','DD %','Estrés','Sin mejor día','Intentos'],[[r.modelo,fmt(r.n),fmt(r.acierto,2),fmt(r.net),fmt(r.worst if r.n and (r.worst!=0 or r.n>r.wins) else np.nan),fmt(r.dd,2),fmt(r.stress,1),fmt(r.noBest),fmt(r.orders)] for r in f.itertuples()]))
    out.append('* Si todas las compras ganaron y existen ventanas sin compra, el mínimo de la serie es cero por el efectivo. En ese caso se deja sin informar la peor compra.')
    out.append('### Atribución de V24')
    out.append(table(['Control','Compras comunes','Δ común','Δ cobertura','Δ estrés','Límite inferior','Estrés sin mejor día','Ganadoras perdidas','Recuperadas'],[[f.iloc[int(r.i)].modelo,fmt(r.coinciden),fmt(r.netoComun),fmt(r.cobertura),fmt(f.iloc[int(r.i)].deltaEstres,1),fmt(f.iloc[int(r.i)]['lower'],2),fmt(f.iloc[int(r.i)]['drop'],1),fmt(r.sacrifica),fmt(r.recupera)] for r in c.itertuples()]))
    for b in [1,0]:
        h=g[g.adm==b];q=z[z.admitida==b];cm=q.iloc[:,6:11].to_numpy();u=cm.sum(1)
        assert np.allclose(u,q.n)
        rec=np.diag(cm)/np.maximum(1,u)
        n=u.sum();r=h.iloc[-1]
        assert np.isclose(100*cm.trace()/n,r.accuracy)
        acc.append([t,b,n,u[0],100*u[0]/n,100*rec[u>0].mean(),len(u[u>0]),cm[1:,1:].sum(),u[1:].sum(),cm[:,1:].sum(),cm.trace()-cm[0,0]])
        out.append('### '+('Admitidas' if b else 'Muestra amplia, incluye admitidas'))
        out.append(f"{int(n)} predicciones, {int(r.known)} con datos completos, {int(r.specialists)} con soporte de régimen. Acierto medio por clase presente {fmt(100*rec[u>0].mean(),2)} %. Predecir rango siempre alcanzaría {fmt(100*u[0]/n,2)} %.")
        out.append(table(['Clase real','N','Cruce min','Pico abs. pb','Final pb','Acierto clase %','Rango','↑','↑ rev.','↓','↓ rev.'],[[cls[i],fmt(v.n),fmt(v.minutos if i else np.nan,1),fmt(v.pico_pb,2),fmt(v.final_pb,2),fmt(100*rec[i] if u[i] else np.nan,1),*[fmt(x) for x in cm[i]]] for i,v in enumerate(q.itertuples())]))
        out.append(table(['Predictores','Brier ↓','Acierto %','Elegido por mínimo','Δ Brier a favor de V24','Límite inferior'],[[v.bloques,fmt(v.brier,5),fmt(v.accuracy,2),fmt(v.selected),fmt(v.improvement,5),fmt(v.lower,5)] for v in h.itertuples()]))
        for j in [1,2,4,8]:
            loss.append([t,b,h.iloc[j].bloques,h.iloc[0].brier-h.iloc[j].brier,h.iloc[15-j].brier-h.iloc[15].brier])
    out.append('SHA-256 de main.py `'+a['sha256']+'`')
for k,v in frames.items():pd.concat(v).to_csv(R/(k+'.csv'),index=False,encoding='utf-8-sig')
f=pd.concat(frames['carteras'])
s=f.groupby('modelo',sort=False).agg(ops=('n','sum'),wins=('wins','sum'),neto=('net','sum'),peor=('worst','min'),DD=('dd','max'),stress=('stress','sum'),matched=('matched','sum'),coverage=('coverage','sum'))
s['acierto']=100*s.wins/s.ops.replace(0,np.nan)
s.to_csv(R/'resumen.csv',encoding='utf-8-sig')
print(s.round(2).to_string())
a=pd.DataFrame(acc,columns=['periodo','admitida','n','rango','aciertoSiempreRango','macro','clases','detectados','cruces','predCruces','exactosCruces'])
print(a.round(2).to_string(index=False))
a.to_csv(R/'diagnostico.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(loss,columns=['periodo','admitida','grupo','mejoraSolo','mejoraAlAgregarUltimo']).to_csv(R/'ablacion.csv',index=False,encoding='utf-8-sig')
out.append('[Protocolo](../PROTOCOLO.md) · [Comité previo](../COMITE.md) · [Revisión durante la ejecución](../REVISION.md) · [Método y límites](../METODO.md) · [V23](../../MatrixDiscoveryV23_NVDA_20261230/resultado/INFORME.md)')
(R/'INFORME.md').write_text('\n\n'.join(out)+'\n',encoding='utf8')
for link in re.findall(r'\]\(([^)]+)\)',read(R/'INFORME.md')):assert link.startswith('https://www.quantconnect.com/project/') or (R/link).is_file(),link
