from prep import *
import pandas as pd, numpy as np
R=Path('resultado')
def fmt(v,k=0):
    return f"{v:,.{k}f}".replace(',',' ').replace('.',',').replace('-','−')
def usd(v):return fmt(v,int(v!=int(v)))
parts=[read('hallazgos.md')]
def add(s):parts.append(s)
add('## Resultados en QuantConnect por periodo')
add('Las tablas presentan importes netos de los libros simulados con cotizaciones dentro de LEAN. Estrés significa duplicar las comisiones y las semihorquillas. DD es la profundidad porcentual máxima de cierre a cierre. Capital inicial independiente de 10.000 USD, una unidad por pata. Efectivo sin remunerar equivale a cero en cada periodo.')
for tag,label in [('V18','2022 al 28 de diciembre de 2026'),('ANT','2019–2021'),('HIST','Abril de 2016–2018')]:
    r=R/tag
    meta=js(tag+'.id.json')
    qc=js(tag+'.qc.json');raw=js(tag+'.datos')
    d=pd.read_csv(r/'comparacion.csv')
    nm=raw[3]
    add(f"## {label}")
    add(f"[QC {meta['projectId']} · {meta['backtestId']}](https://www.quantconnect.com/project/{meta['projectId']}/{meta['backtestId']}) · {nm[0]} ventanas admitidas y {nm[1]} restantes. [Operaciones]({tag}/operaciones.csv) · [Comparación]({tag}/comparacion.csv) · [Atribución]({tag}/atribucion.csv) · [Predicción]({tag}/prediccion.csv) · [Entrenamiento]({tag}/entrenamiento.csv)")
    assert len(d)==55
    for mode,caption,ref in [('Compra1','Entrada original','V13-A'),('Compra6','Espera de cinco minutos','Espera5'),('Compra16','Entrada V16, verificación auxiliar','Compra16_60')]:
        a=d[(d.compra==mode)|(d.modelo==ref)|((mode=='Compra16')&(d.modelo=='V16'))]
        if mode=='Compra16':a=a[a.modelo.isin(['V16',ref,'H1','H2','H1+H2','H2+H4','H1+H2+H3+H4'])]
        add('### '+caption)
        lines=['|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas <60|','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for _,z in a.iterrows():
            lines.append('|'+z.modelo+'|'+'|'.join([fmt(z.n),fmt(z.acierto,2),usd(z.neto),usd(z['vs_'+ref]),usd(z.peor),fmt(z.dd,2),usd(z.estres),fmt(z.ventas)])+'|')
        add('\n'.join(lines))
    add(f"[Cambios por factor]({tag}/marginal.csv) · [Ganancias y sacrificios por grupo]({tag}/desglose.csv) · [Casos de H1+H2]({tag}/operaciones12.csv) · [Intervalos]({tag}/intervalos.csv)")
    add('SHA256 de la cinta `'+sha(tag+'.datos')+'`.')
add(read('cierre.md'))
(R/'INFORME.md').write_text('\n\n'.join(parts)+'\n',encoding='utf8')
for link in re.findall(r'\]\(([^)]+)\)',read(R/'INFORME.md')):
    assert link.startswith('https://www.quantconnect.com/project/') or (R/link).is_file(),link
print('report',sha(R/'INFORME.md'))

