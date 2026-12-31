from prep import *
import pandas as pd,numpy as np
R=Path('resultado')
data={}
parts=[read('hallazgos.md')]
out=[]
vars=[]
for tag,label in [('DYN','2022 al 28 de diciembre de 2026'),('ANT','2019–2021'),('HIST','Abril de 2016 a 2018')]:
    sub=R/tag
    if not (sub/'variables.csv').exists():continue
    meta=js(tag+'.id.json')
    rt=js(tag+'.qc.json')['runtimeStatistics']
    link=f"https://www.quantconnect.com/project/{meta['projectId']}/{meta['backtestId']}"
    f=pd.read_csv(sub/'comparacion.csv')
    g=pd.read_csv(sub/'variables.csv')
    assert len(f)==40 and len(g)==193 and len(g[g.tipo=='dinamico'])==175
    if (R/'consistencia.csv').exists():
        consist=pd.read_csv(R/'consistencia.csv').set_index('indicador')
        g['marca']=[' '.join(s for c,s in [('tres_ancla','A'),('tres_retroceso','R'),('residuo_positivo','$')] if consist.loc[x,c]) for x in g.indicador]
    data[tag]=dict(qc=link,book=json.loads(f.to_json(orient='records')),vars=json.loads(g.to_json(orient='records')))
    out.append(f.assign(periodo=tag,enlace=link))
    vars.append(g.assign(periodo=tag))
    c=list(map(int,rt['Coverage'].split(',')))
    parts.append('## '+label)
    parts.append(f"[QC {meta['projectId']} · {meta['backtestId']}]({link}) · [Carteras]({tag}/comparacion.csv) · [Variables]({tag}/variables.csv) · [Por año]({tag}/anual.csv) · [Aportes]({tag}/aportes.csv) · [Ajustes trimestrales]({tag}/ajustes.csv)")
    parts.append(f"{c[0]} candidatas amplias, {c[1]} con al menos una compra admisible y {c[3]} retrocesos con instantánea para aprendizaje. El selector admitió {rt['nObs']} señales. De ellas, {c[4]} tuvieron una instantánea de retroceso y {c[5]} pudieron evaluarse con H4 en al menos una compra. Hubo {c[6]} retrasos de salida contando los distintos libros, {c[8]} casos amplios descartados sin cierre resuelto por este evaluador y {rt['BlockedSlots']} ventanas bloqueadas en el control histórico heredado.")
    for entry in [6,1]:
        a=f[f.entry==entry]
        parts.append('### '+('Entrada con espera de cinco minutos' if entry==6 else 'Entrada original'))
        lines=['|Política|Ops.|Acierto %|Neto|Δ +60|Peor|DD %|Coste ×2|Ventas tempranas|N pred.|Precisión %|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for z in a.itertuples():
            s=f'{z.precision:.2f}' if z.evaluables else '—'
            lines.append(f'|{z.modelo}|{z.n}|{z.acierto:.2f}|{z.net:g}|{z.vs_60:+g}|{z.worst:g}|{z.dd:.2f}|{z.stress:g}|{z.early}|{z.evaluables}|{s}|'.replace('.',','))
        parts.append('\n'.join(lines))
    parts.append('SHA-256 del algoritmo principal en este periodo `'+meta['sha256']+'`.')
parts.append(read('cierre.md'))
(R/'INFORME.md').write_text('\n\n'.join(parts)+'\n',encoding='utf8')
(R/'NVDA_V21.html').write_text(read('panel.template').replace('DATASET',json.dumps(data,allow_nan=False)),encoding='utf8')
pd.concat(out).to_csv(R/'resumen.csv',index=False,encoding='utf-8-sig')
pd.concat(vars).to_csv(R/'auditoria_variables.csv',index=False,encoding='utf-8-sig')
for link in re.findall(r'\]\(([^)]+)\)',read(R/'INFORME.md')):
    assert link.startswith('https://www.quantconnect.com/project/') or (R/link).is_file(),link
print(list(data),len(pd.concat(out)),len(pd.concat(vars)),sha(R/'INFORME.md'))
