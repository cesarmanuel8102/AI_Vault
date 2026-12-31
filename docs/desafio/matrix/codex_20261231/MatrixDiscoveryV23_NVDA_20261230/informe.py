from prep import *
import pandas as pd
R=Path('resultado')
frames={};sections=[read('hallazgos.md')]
def tab(head,rows):return '\n'.join(['|'+'|'.join(head)+'|','|---|'+'---:|'*(len(head)-1)]+['|'+'|'.join(str(x) for x in r)+'|' for r in rows])
def fmt(a,p=0):
    if pd.isna(a):return '—'
    return f'{a:.{p}f}'.replace('.',',')
for tag,label in [('DYN','2022 al 28 de diciembre de 2026'),('ANT','2019–2021'),('HIST','Abril de 2016 a 2018')]:
    folder=R/tag
    if not (folder/'pronostico.csv').exists():continue
    meta=js(tag+'.id.json');rt=js(tag+'.qc.json')['runtimeStatistics']
    url=f"https://www.quantconnect.com/project/{meta['projectId']}/{meta['backtestId']}"
    for k in ['libros','azar','pronostico']:
        frames.setdefault(k,[]).append(pd.read_csv(folder/(k+'.csv')).assign(tramo=tag,QC=url))
    f,n,g=[frames[k][-1] for k in frames]
    stats=json.loads(rt['Windows23'])
    sections+=['## '+label,f"[QuantConnect {meta['projectId']} · {meta['backtestId']}]({url}) · "+' · '.join(f'[{k}]({tag}/{k}.csv)' for k in frames),
       f"Señales admitidas {stats['admitted']} de {stats['broad']} candidatas amplias. {stats['choices']} contratos o combinaciones admisibles al origen contando los originales. {stats.get('unresolvedBroad',0)} observaciones amplias sin cierre, todas fuera de la cartera."]
    for i in (0,1):
        a=f[f['mode']==i];b=n[n['mode']==i].iloc[0]
        if i:a=a[a.j<8]
        sections+=['### '+('Último año del tramo' if i else 'Tramo completo')]
        sections+=[tab(['Política','Cierres','Acierto %','Neto USD','Peor','DD %','Estrés','Compras fallidas'],[[z.politica,fmt(z.n),fmt(z.acierto,2),fmt(z.net),fmt(z.worst),fmt(z.dd,2),fmt(z.stress,1),fmt(z.orders-z.n)] for z in a.itertuples()])]
        if not i:
            sections+=[f"El máximo de la malla asciende a {fmt(b.oraculo)} USD. Invirtiendo al azar el signo de los movimientos de valoración por día se obtienen {fmt(b.mediaNula)} USD de media y un intervalo central simulado de {fmt(b.p025)} a {fmt(b.p975)} USD. Proporción igual o superior al observado con corrección de una réplica {fmt(b.pSuperior*100,2)} %."]
            sections+=[tab(['Predicción sobre reglas','Ventanas','Acierto %','RMSE USD','Error absoluto USD','Reducción ECM vs E2 %'],[[z.modelo,fmt(z.ventanas),fmt(z.acierto,2),fmt(z.rmse,2),fmt(z.mae,2),fmt(z.mejoraE2,2)] for z in g[g['mode']==0].itertuples()])]
            sections+=[tab(['Control','Δ E3 neto','Δ E3 estrés','Límite inferior','Δ estrés sin mejor día'],[[z.politica,fmt(a.iloc[6].net-z.net),fmt(a.iloc[6].stress-z.stress,1),fmt(z.lower,1),fmt(z.drop,1)] for z in a[a.j.isin([0,1,2,3,4,5,7])].itertuples()])]
    sections.append('SHA-256 del algoritmo principal `'+meta['sha256']+'`.')
for k,v in frames.items():pd.concat(v).to_csv(R/(k+'.csv'),index=False,encoding='utf-8-sig',float_format='%.10g')
sections.append('[Protocolo](../PROTOCOLO.md) · [Comité adversarial](../COMITE.md) · [Método](../METODO.md) · [Seguimiento V22](../../MatrixSpecialistV22_NVDA_20261230/resultado/INFORME.md)')
(R/'INFORME.md').write_text('\n\n'.join(sections)+'\n',encoding='utf8')
for a in re.findall(r'\]\(([^)]+)\)',read(R/'INFORME.md')):
    assert a.startswith('https://www.quantconnect.com/project/') or (R/a).exists(),a
print({k:len(pd.concat(v)) for k,v in frames.items()})

