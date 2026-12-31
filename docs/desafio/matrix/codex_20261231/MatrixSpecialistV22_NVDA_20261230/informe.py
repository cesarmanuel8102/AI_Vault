from prep import *
import pandas as pd
import mf_signals_joint as J
R=Path('resultado')
full={}
texts=[read('hallazgos.md')]
frames={}
for tag,label in [('DYN','2022 – 28 dic 2026'),('ANT','2019–2021'),('HIST','Abr 2016 – 2018')]:
    p=R/tag
    if not (p/'efectos.csv').exists():continue
    meta=js(tag+'.id.json');rt=js(tag+'.qc.json')['runtimeStatistics']
    link=f"https://www.quantconnect.com/project/{meta['projectId']}/{meta['backtestId']}"
    d=dict(label=label,link=link,total=rt['nObs'])
    full[tag]=d
    for key in ['carteras','prediccion','desglose','pesos','efectos']:
        f=pd.read_csv(p/(key+'.csv'))
        d[key]=json.loads(f.to_json(orient='records'))
        frames.setdefault(key,[]).append(f.assign(tramo=tag,QC=link))
    stats=json.loads(rt['Windows22'])
    texts.append('## '+label)
    texts.append(f"[QC {meta['projectId']} · {meta['backtestId']}]({link}) · "+' · '.join(f'[{k}]({tag}/{k}.csv)' for k in frames))
    texts.append(f"{stats['broad']} ventanas amplias, {stats['admitted']} admitidas, {stats['choices']} alternativas al origen contando los contratos originales. {stats.get('unresolvedBroad',0)} ventanas amplias sin conciliación, ninguna admitida sin resolver. Ventanas bloqueadas por el control anterior {rt['BlockedSlots']}. Semiancho simultáneo al 95 % para neto estresado de {float(rt['Width22']):.2f} USD.")
    lines=['|Política|Ops.|Acierto %|Neto USD|Δ vs espera|Peor|DD %|Estrés|Prima media|Cambios I|Anticipos E|Cierres S|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for row in d['carteras']:
        z=dict(row)
        lines.append(('|{modelo}|{n:.0f}|{acierto:.2f}|{net:.0f}|{vs6:+.0f}|{worst:.0f}|{dd:.2f}|{stress:.1f}|{promPrima:.1f}|{switch:.0f}|{one:.0f}|{early:.0f}|').format(**z).replace('.',','))
    texts.append('\n'.join(lines))
    texts.append('### Pronóstico de R en señales admitidas')
    lines=['|Objetivo|Ventanas|Acierto %|Δ pp vs A|Mejora ECM vs A %|Banda simultánea %|Mejora ECM vs X %|','|---|---:|---:|---:|---:|---:|---:|']
    for x in d['prediccion']:
        if x['modelo']!='R' or x['muestra']!='admitida':continue
        lines.append(('|{tarea}|{ventanas:.0f}|{acierto:.2f}|{deltaPP:+.2f}|{mejoraVsA:+.2f}|[{infA:.2f}, {supA:.2f}]|{mejoraVsX:+.2f}|').format(**x).replace(', ',' a ').replace('.',','))
    texts.append('\n'.join(lines))
    r=next(x for x in d['carteras'] if x['modelo']=='R-IES')
    texts.append('Frente a +6, R-IES varió el neto en {matched:+.0f} USD entre las {common:.0f} compras comunes y en {coverage:+.0f} USD por diferencias de ejecución. Frente al aditivo completo, varió {deltaA:+.0f} USD en neto y {estresA:+.1f} USD en estrés. Límite inferior simultáneo {limInfA:+.1f} USD. Sin el mejor día relativo, el cambio estresado fue de {sinDiaA:+.1f} USD.'.format(**r))
    texts.append('SHA-256 del archivo principal `'+meta['sha256']+'`.')
for key,v in frames.items():pd.concat(v).to_csv(R/(key+'.csv'),index=False,encoding='utf-8-sig',float_format='%.9g')
texts.append('## Auditoría\n\n[Protocolo previo](../PROTOCOLO.md) · [Método y ecuaciones](../METODO.md) · [Comité](../COMITE.md) · [Revisión técnica](../REVISION.md). Los CSV de cada tramo contienen los cambios de cobertura, los resultados por régimen, los coeficientes y los contrastes marginales. La comparación con la ventana antigua está sujeta al calentamiento y al escaso tamaño de muestra.')
(R/'INFORME.md').write_text('\n\n'.join(texts)+'\n',encoding='utf8')
(R/'NVDA_V22.html').write_text(read('panel.template').replace('DATAHERE',json.dumps(full,allow_nan=False)),encoding='utf8')
for a in re.findall(r'\]\(([^)]+)\)',read(R/'INFORME.md')):
    assert a.startswith('https://www.quantconnect.com/project/') or (R/a).exists(),a
print(list(full),{k:len(pd.concat(v)) for k,v in frames.items()})
