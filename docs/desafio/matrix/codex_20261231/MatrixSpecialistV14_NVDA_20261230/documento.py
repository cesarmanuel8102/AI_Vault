from prep import *
R=Path('resultado')
def rows(tag,table):
    return list(csv.DictReader(read(R/tag/(table+'.csv')).splitlines()))
def fmt(x,d=0):
    if x=='':return '—'
    return f'{float(x):,.{d}f}'.replace(',','_').replace('.',',').replace('_','.').replace('-','−')
def section(t):
    h=js(t+'.id.json')
    label='2022–28 de diciembre de 2026' if t=='V14' else '2019–2021'
    r=rows(t,'comparacion')
    q=rows(t,'embudo')[0]
    s=f"""
## {label}

[Backtest QC {h['backtestId']}](https://www.quantconnect.com/project/{h['projectId']}/{h['backtestId']}) · [Datos de la simulación](../{t}.datos) · [Operaciones]({t}/operaciones.csv) · [Comparación e intervalos]({t}/comparacion.csv) · [Predicción]({t}/prediccion.csv) · [Atribución]({t}/atribucion.csv)

{q['origen']} observaciones originales, {q['etiquetas']} etiquetas del subyacente, {q['precio']} candidatas cotizadas, {q['elegible']} ventanas admitidas por V13-A, {q['comparables']} pronósticos comunes. Neto, diferencia, peor resultado individual y estrés en USD. Los resultados de D son escenarios en sombra. El porcentaje ganador se calcula solo con compras ejecutadas.

| Política | Ops. | Ganadoras | % ganador | Neto | Δ V13-A | Peor | DD % | Estrés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
"""
    for j,z in enumerate(r):
        if j==16:s+="\n### Controles aritméticos sobre la misma cinta\n\n| Política | Ops. | Ganadoras | % ganador | Neto | Δ V13-A | Peor | DD % | Estrés |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|\n"
        s+='| '+' | '.join([z['modelo']]+[fmt(z[k],d) for k,d in zip(['n','ganadoras','acierto','neto','vs13','peor','dd','estres'],[0,0,2,0,0,0,2,2])])+' |\n'
    return s
txt=read('analisis.md')+section('V14')+section('ANT')+read('cierre.md')
(R/'INFORME.md').write_text(txt,encoding='utf8')

