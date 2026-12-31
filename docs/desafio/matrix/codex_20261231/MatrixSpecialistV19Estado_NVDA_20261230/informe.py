from prep import *
import pandas as pd
R=Path('resultado')
def fmt(v,k=0):
    return f"{v:,.{k}f}".replace(',',' ').replace('.',',').replace('-','−')
def usd(v):return fmt(v,int(v!=int(v)))
parts=[read('hallazgos.md')]
def add(s):parts.append(s)
dyn=Path('DYN.py').is_file()
add('## Tablas de QuantConnect por periodo')
add('Las carteras son libros de investigación dentro de LEAN. Todas empiezan con 10.000 USD. El drawdown (DD) mide profundidad en porcentaje de cierre a cierre. Estrés duplica semihorquillas y comisiones. Las dos entradas intentan comprar un contrato por pata. Fija60 equivale a V13-A en la compra original y a la espera de cinco minutos en la demorada. Δ +60 compara la venta manteniendo fija la compra. Efectivo sin interés equivale a cero.')
for tag,label in [('DYN' if dyn else 'V19','2022 al 28 de diciembre de 2026'),('ANT','2019–2021'),('HIST','Abril de 2016–2018')]:
    r=R/tag
    meta=js(tag+'.id.json')
    qc=js(tag+'.qc.json');raw=js(tag+'.datos')
    d=pd.read_csv(r/'comparacion.csv')
    nm=raw[3]
    add(f"## {label}")
    add(f"[QC {meta['projectId']} · {meta['backtestId']}](https://www.quantconnect.com/project/{meta['projectId']}/{meta['backtestId']}) · {nm[0]} ventanas admitidas y {nm[1]} restantes en NVDA. [Operaciones]({tag}/operaciones.csv) · [Comparación]({tag}/comparacion.csv) · [Atribución]({tag}/atribucion.csv) · [Predicción]({tag}/prediccion.csv) · [Entrenamiento]({tag}/entrenamiento.csv)")
    assert len(d)==(36 if dyn else 42)
    for mode,caption in [('Compra6','Espera de cinco minutos'),('Compra1','Entrada original')]:
        a=d[d.compra==mode]
        add('### '+caption)
        lines=['|Modelo|Ops.|Acierto %|Neto USD|Δ +60|Peor USD|DD %|Estrés USD|Ventas >60|'+('Ventas <60|' if dyn else 'Ganancia devuelta completa¹|'),'|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for _,z in a.iterrows():
            lines.append('|'+z.modelo+'|'+'|'.join([fmt(z.n),fmt(z.acierto,2),usd(z.neto),usd(z.vs_Fija60),usd(z.peor),fmt(z.dd,2),usd(z.estres),fmt(z.extendidas),fmt(z.anticipadas if dyn else z.devueltas)])+'|')
        add('\n'.join(lines))
    add(f"[Aporte de los componentes]({tag}/marginal.csv) · [Intervalos]({tag}/intervalos.csv) · [Por año]({tag}/anual.csv) · [Cobertura]({tag}/cobertura.csv)")
    if dyn:add(f"[Brecha frente al mejor bid observado]({tag}/picos.csv) · [Estado al decidir en H1+H3]({tag}/estado13.csv) · [Diferencia por operación]({tag}/efecto.csv)")
    else:add('¹ Número de extensiones de posiciones ganadoras a +59 que terminaron con neto cero o negativo.')
    add('SHA256 de la cinta `'+sha(tag+'.datos')+'`.')
add(read('cierre.md'))
(R/'INFORME.md').write_text('\n\n'.join(parts)+'\n',encoding='utf8')
for link in re.findall(r'\]\(([^)]+)\)',read(R/'INFORME.md')):
    assert link.startswith('https://www.quantconnect.com/project/') or (R/link).is_file(),link
print('report',sha(R/'INFORME.md'))

