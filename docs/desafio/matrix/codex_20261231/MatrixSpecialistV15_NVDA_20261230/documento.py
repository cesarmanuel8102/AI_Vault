from prep import *
R=Path('resultado')
def rows(t,name):return list(csv.DictReader(read(R/t/(name+'.csv')).splitlines()))
def fmt(v,n=0):
    if not v:return '—'
    return f'{float(v):,.{n}f}'.replace(',','_').replace('.',',').replace('_','.').replace('-','−')
def section(tag):
    h=js(tag+'.id.json')
    label='2022 al 28 de diciembre de 2026' if tag=='V15' else '2019 a 2021'
    csvs=['comparacion','operaciones','anual','reglas','timing','clasificacion','extremos','marginales','pareadas','atribucion']
    s=f"""
## Periodo {label}

[QuantConnect {h['projectId']} · {h['backtestId']}](https://www.quantconnect.com/project/{h['projectId']}/{h['backtestId']}) · [Registro QC](../{tag}.datos)

"""+' · '.join(f'[{k}]({tag}/{k}.csv)' for k in csvs)+'\n'
    for j,z in enumerate(rows(tag,'comparacion')):
        if j in [0,17]:
            s+=('\n### Controles\n' if j==17 else '')+'\n| Política | Ops. | Acierto | Neto USD | Δ V13-A | Δ V14 | Peor USD | DD | Neto estrés |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|\n'
        s+='| '+' | '.join([z['modelo']]+[fmt(z[k],d)+('%' if z[k] and k in ('acierto','dd') else '') for k,d in zip(['n','acierto','neto','vs13','vs14','peor','dd','estres'],[0,2,0,0,0,0,2,2])])+' |\n'
    return s
txt=read('analisis.md')+section('V15')+section('ANT')+read('cierre.md')
(R/'INFORME.md').write_text(txt,encoding='utf8')
