from prep import *
import pandas as pd
R=Path('resultado')
a=[read('hallazgos.md')]
data={};dfs=[]
for tag,label in [('DYN','2022 al 28 de diciembre de 2026'),('ANT','2019–2021'),('HIST','Abril 2016–2018')]:
    meta=js(tag+'.id.json')
    link=f"https://www.quantconnect.com/project/{meta['projectId']}/{meta['backtestId']}"
    n=int(js(tag+'.qc.json')['runtimeStatistics']['nObs'])
    f=pd.read_csv(R/tag/'comparacion.csv')
    assert len(f)==36 and not f.pasa.any()
    dfs.append(f.assign(periodo=label,qc=link))
    g=pd.read_csv(R/tag/'picos.csv').groupby('minutos_vs_pico').sum(numeric_only=True)
    msg='H1 apareció en '+', '.join(f"{g.loc[i,'H1']} de {g.loc[i,'n']} {s}" for i,s in [(-5,'cinco minutos antes del mejor bid'),(0,'en el máximo'),(5,'cinco minutos después')])+'. El máximo se identifica al final. Se incluyen avisos posteriores a la salida y solo ventanas con datos comparables para cada instante.'
    data[tag]=dict(link=link,rows=f.to_dict('records'),peak=msg)
    a.append('## '+label)
    a.append(f"[QC {meta['projectId']} · {meta['backtestId']}]({link}) · {n} ventanas. [Comparación]({tag}/comparacion.csv) · [Máximos]({tag}/picos.csv) · [Efecto de añadir cada variable]({tag}/marginal.csv)")
    a.append(msg)
    for entry in [6,1]:
        d=f[f.entry==entry].set_index('mask')
        cap=n-int(d.loc[16,'n'])
        a.append(('### Compra con espera de cinco minutos' if entry==6 else '### Compra original')+f' · {cap} sin compra válida')
        rows=['|Salida|Ops.|Acierto|Neto USD|Δ +60|Peor|DD|Estrés|Antes de +60|Recupera|Sacrifica|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for k in [16,17,9,1,2,4,8,15,0,3,5,6,7,10,11,12,13,14]:
            r=d.loc[k]
            rows.append(f'|{r.modelo}|{r.n}|{r.acierto:.2f} %|{r.net:g}|{r.dif60:+g}|{r.worst:g}|{r.dd:.2f} %|{r.stress:g}|{r.early}|{r.recover}|{r.sacrifice}|'.replace('.',','))
        a.append('\n'.join(rows))
a.append(read('cierre.md'))
pd.concat(dfs).to_csv(R/'resumen.csv',index=False,encoding='utf-8-sig')
(R/'NVDA_V20.html').write_text(read('panel.template').replace('DATASET',json.dumps(data,allow_nan=False)),encoding='utf8')
(R/'INFORME.md').write_text('\n\n'.join(a)+'\n',encoding='utf8')
for link in re.findall(r'\]\(([^)]+)\)',read(R/'INFORME.md')):
    assert link.startswith('https://www.quantconnect.com/project/') or (R/link).is_file(),link
print('Informes',len(dfs),len(pd.concat(dfs)),sha(R/'INFORME.md'))

