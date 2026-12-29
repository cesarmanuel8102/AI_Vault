from prep import *
import pandas as pd
D=Path('resultado')
def data(k):return pd.read_csv(D/(k+'.csv'))
r=data('resumen')
p=data('pareadas')
c=data('placebos')
y=data('anual')
h=data('aprendizaje')
u=data('decisiones')
m={'P':'Persistencia','R':'Fortaleza relativa','A':'Amplitud','PRA':'Las tres','V9C':'V9 cobertura común'}
def f(x):
    return f'{x:+,.2f}'.removesuffix('.00').replace(',','_').replace('.',',').replace('_','.').replace('-','−') if x else '0'
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers.split('/'))+' |','|---'+'|---:'*headers.count('/')+'|']+['| '+' | '.join(map(str,t))+' |' for t in rows])+'\n'
def report(veredicto):
    out=['# Matrix V10 · ¿cuándo merece la pena esperar?','**29/12/2026 · Investigación histórica sobre opciones 0DTE**',veredicto]
    out+=['## Qué se midió','Cuenta inicial de 10.000 USD por variante. Resultados acumulados del 2 de enero de 2024 al 24 de diciembre de 2026, 749 sesiones. Las compras son las mismas de V4, una opción por operación a las 10:32 ET. Se compra al ask y se vende al bid con un dólar adicional por lado. Peor significa la peor operación cerrada. El efectivo sin interés deja cero. Las barras de minuto no garantizan que se obtengan esos precios en mercado.',
    'De las 163 compras, a las 10:47 ya habían cerrado 12 y otras 3 tenían una salida prioritaria. De las 148 restantes, 75 no habían avanzado en la dirección favorable y V7 las vendería desde las 10:48. Esperar la salida de V4 habría hecho ganadoras 16 de ellas. Sin NVDA se revisan 48 y las recuperables son 7. Las demás entradas permanecen iguales.',
    'V4 mantiene hasta su umbral de movimiento favorable y sale al siguiente bid admisible, o sale desde las 11:32. V8 solo revierte el corte de V7 si se recuperan el subyacente y el precio ejecutable de la opción en los últimos cinco minutos. V9 estima la diferencia en dólares entre esperar y vender antes. Sus cinco variables son los movimientos firmados de 15 y 5 minutos, la recuperación de la prima, la horquilla y la distancia al strike. V10 añade por separado y juntas las tres variables siguientes.',
    '1. **Persistencia.** Dos tramos favorables consecutivos de cinco minutos desde las 10:37.\n2. **Fortaleza relativa.** Retorno de cinco minutos frente al SPY, o frente al QQQ para SPY, orientado según call o put.\n3. **Amplitud.** Promedio con signo de los movimientos de los once ETF sectoriales de EE. UU. en cinco minutos, excluyendo el propio sector si corresponde.',
    'Se estiman primero las variantes individuales y después la combinación en cada fecha, sin seleccionar por los resultados. Regresión ridge con penalización 20, un peso total por sesión, solo días previos cerrados, mínimo 20. Predicción estrictamente positiva implica mantener V4. Las variantes sin NVDA eliminan también su historial directo del ajuste de salida y la normalización. Las señales previas siguen fijas y los índices pueden contener NVDA. No se sustituyen entradas.']
    out.append(f'Conjunto de aprendizaje ampliado con {len(h)} registros únicos por día y símbolo en {h.day.nunique()} fechas, incluidos los tres ETF de calentamiento de 2022 y 2023, las candidatas alternativas y las operaciones evaluadas a medida que cierran. De ellos, {h.completo.sum()} tienen contexto completo y {sum(h.completo & (h.fuente=="O"))} de los 75 casos operados lo tienen. Si falta contexto se conserva V9. V9 de cobertura común usa exactamente las filas aptas para entrenar V10.')
    for lab,label in [('all','Con NVDA'),('ex','Sin NVDA')]:
        a=r[r.muestra==lab]
        b=p[p.muestra==lab]
        z=c[c.muestra==lab]
        def par(k,v):return b[(b.metodo==k)&(b.vs==v)].iloc[0]
        def pair(k,v):
            d=par(k,v)
            return f'{d.recupera} / {d.pierde}'
        out+=['## '+label,'Rescates cuenta las ganadoras originales que V7 cerraba sin beneficio. Las columnas frente a V8 y V9 cuentan ganadoras nuevas / ganadoras que se pierden en todas las operaciones. Espera cuenta las que siguen con V4 entre los cortes propuestos.',
        table('Método/Espera/Ganan/Rescates/Frente a V8/Frente a V9/Neto USD/Peor USD/Peor caso',[[m.get(d.metodo,d.metodo),d.espera,d.ganan,d.rescates,pair(d.metodo,'V8'),pair(d.metodo,'V9'),f(d.neto),f(d.peor),d.activo+' '+d.dia] for d in a.itertuples()]),
        'Estrés añade otro dólar y media horquilla en cada extremo. Demora espera otra barra válida para cerrar. Sin activo vuelve a entrenar la regla de salida excluyendo el propio símbolo de cada decisión. Los años son componentes del neto acumulado.',
        table('Método/2024/2025/2026/Estrés/Demora/Ambos/Sin activo',[[m.get(d.metodo,d.metodo),*[f(j) for j in y[(y.muestra==lab)&(y.metodo==d.metodo)].neto],f(d.estres),f(d.demora),f(d.doble),f(d.sin_entrenar_activo)] for d in a.itertuples()]),
        'Diferenciales netos pareados. IC 95 % mediante 10.000 remuestreos de 36 meses con reemplazo, incluyendo meses sin operaciones. Sin mejor día quita la mayor mejora diaria respecto de V9. Error absoluto medio en dólares al estimar cuánto aporta esperar. Aciertos cuenta decisiones de mayor neto, excluye empates.',
        table('Método/Δ V4/Δ V8/Δ V9/IC Δ V9/Sin mejor día/Error/Aciertos',[[m.get(d.metodo,d.metodo),*[f(par(d.metodo,v).neto) for v in ['V4','V8','V9']],f(par(d.metodo,'V9').inf)+' a '+f(par(d.metodo,'V9').sup),f(d.sin_mejor_dia_vs9),f'{d.MAE:.2f}',str(d.aciertos_salidas)+' de '+str(d.observados-d.empates)] for d in a.itertuples() if pd.notna(d.MAE)]),
        'Azar conserva el mismo número por año y NVDA/resto en 10.000 sorteos. El segundo placebo permuta solo las nuevas variables en sesiones anteriores del mismo tamaño, 200 repeticiones por ajuste. Se muestran las frecuencias con que el placebo igualó o superó el neto. Son controles históricos condicionados.',
        table('Método/Neto azar/Rescates azar/Azar igual o mejor/Permutación igual o mejor',[[m.get(d.metodo,d.metodo),f(d.media_azar),f'{d.rescates_azar:.2f}',f'{100*d.azar_iguala_supera:.2f} %',f'{100*d.permutada_iguala_supera:.1f} %' if pd.notna(d.permutada_iguala_supera) else '—'] for d in z.itertuples()])]
    links=[]
    for k,pre in [('V4','ref/TRES'),('V7','ref/V7'),('V8','ref/V8'),('V9','ref/V9'),('V10','V10')]:
        q=js(pre+'.id.json')
        links.append('['+k+'](https://www.quantconnect.com/project/'+str(q['projectId'])+'/'+q['backtestId']+')')
    out+=['## Trazabilidad',' · '.join(links),
    'Un backtest nuevo en QuantConnect, con órdenes nativas para la combinación con NVDA. Las variantes individuales y las exclusiones corrieron dentro de LEAN como carteras paralelas valoradas con cotizaciones de salida. Se contrastaron con los dos desenlaces de las órdenes originales de V4 y V7. Se conciliaron 1.630 ejecuciones simuladas de cinco versiones, sin órdenes inválidas ni posiciones abiertas al final. El contador de universo desactualizado no figura en los datos de V9. Se contrastó el selector con V8 y las compras con las otras versiones.',
    'La evaluación separada recalculó los 738 pronósticos con mínimos cuadrados aumentados. Se verificaron las compras y sus comisiones, horas de entrada y salida, las etiquetas anteriores, los saldos y las huellas de los archivos. Los mismos años se han usado repetidamente. Los intervalos no corrigen esa selección ni constituyen prueba prospectiva.',
    '[Protocolo](../PROTOCOLO.md) · SHA256 '+sha('PROTOCOLO.md'),
    '[Resumen](resumen.csv) · [Comparaciones](pareadas.csv) · [Decisiones](decisiones.csv) · [Operaciones](detalle.csv) · [Placebos](placebos.csv) · [Aprendizaje](aprendizaje.csv) · [Por mes](mensual.csv)',
    'Desde la carpeta superior con Python, NumPy y pandas, verificar primero con `python -B verificar.py`. Para regenerar las tablas sin conexión usar `python -B test10.py`, `python -B evaluacion.py` y `python -B pruebas.py`. En LEAN, usar V10.py como main y los módulos mf_signals_*.py de la raíz.']
    (D/'INFORME.md').write_text('\n\n'.join(out)+'\n',encoding='utf8')
if __name__=='__main__':report(read('veredicto.md').strip())
