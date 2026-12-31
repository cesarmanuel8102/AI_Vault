from prep import *
R=Path('resultado')
def rows(t,name):return list(csv.DictReader(read(R/t/(name+'.csv')).splitlines()))
def fmt(v,n=0):
    if v=='':return '—'
    return f'{float(v):,.{n}f}'.replace(',','_').replace('.',',').replace('_','.').replace('-','−')
def section(tag):
    h=js(tag+'.id.json')
    label={'V16':'2022 al 28 de diciembre de 2026','ANT':'2019 a 2021','HIST3':'histórico hasta 2018 (trimestres con cobertura)'}[tag]
    csvs=['comparacion','operaciones','anual','prediccion','cobertura','factores','vecinos','atribucion','entrenamiento','descartadas']
    s=f"""
## Periodo {label}

[QuantConnect {h['projectId']} · {h['backtestId']}](https://www.quantconnect.com/project/{h['projectId']}/{h['backtestId']}) · [Registro QC](../{tag}.datos)

"""+' · '.join(f'[{k}]({tag}/{k}.csv)' for k in csvs if (R/tag/(k+'.csv')).exists())+'\n'
    x=rows(tag,'embudo')[0]
    s+=f"""
De {x['origin']} observaciones de origen se obtuvieron {x['etiquetas']} etiquetas del subyacente, {x['priced']} candidatas con precio y {x['admitidas']} ventanas de V13-A. El resto cotizado comprende {x['resto']} oportunidades distintas.

| Política | Ops. | Ganadoras | % ganadoras | Neto USD | Δ V13-A | Δ espera | Peor USD | DD % | Estrés USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
"""
    for j,z in enumerate(rows(tag,'comparacion')):
        if j==18:s+='\n### Sensibilidad de variables\n\n| Política | Ops. | Ganadoras | % ganadoras | Neto USD | Δ V13-A | Δ espera | Peor USD | DD % | Estrés USD |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n'
        s+='| '+' | '.join([z['modelo']]+[fmt(z[k],d) for k,d in zip(['n','ganadoras','acierto','neto','vs13','vs5','peor','dd','estres'],[0,0,2,0,0,0,0,2,2])])+' |\n'
    s+='\n### Acierto sobre preguntas de tiempo con cobertura común\n\n| Cohorte | Política | Preguntas | % correcto | % equilibrado | Brier |\n|---|---|---:|---:|---:|---:|\n'
    for x in rows(tag,'prediccion'):
        if x['pregunta']!='TOTAL' or x['modelo'] not in ['Comun','A','B','AB','ABC','ABCD','V13-A','Espera5','Contexto','AB_Contexto']:continue
        bs=fmt(x['brier'],4) if x['modelo'] not in ['V13-A','Espera5'] else '—'
        s+='| '+' | '.join([x['cohorte'],x['modelo'],fmt(x['n']),fmt(x['acierto'],2),fmt(x['equilibrado'],2),bs])+' |\n'
    return s
txt=read('analisis.md')+''.join(section(t) for t in ['V16','ANT','HIST3'])+read('cierre.md')
(R/'INFORME.md').write_text(txt,encoding='utf8')
