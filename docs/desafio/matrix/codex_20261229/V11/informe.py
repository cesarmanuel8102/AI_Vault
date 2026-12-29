from prep import *
import pandas as pd
D=Path('resultado')
def data(k):return pd.read_csv(D/(k+'.csv'))
r=data('resumen')
p=data('comparaciones')
cf=data('control_familias')
c=data('azar')
y=data('anual')
names={'V4':'V4','V8':'V8','V10':'V10 conjunta','V10R':'V10 relativa','B':'Base común','R':'Fortaleza','F':'Familia','O':'Potencial','RFO':'Las tres','FIX':'IV constante','PERM':'IV permutada'}
def f(x):
    if pd.isna(x):return '—'
    return f'{x:+,.2f}'.removesuffix('.00').replace(',','_').replace('.',',').replace('_','.').replace('-','−') if x else '0'
def num(x,d=2):return (f'{x:.{d}f}'.replace('.',',')) if pd.notna(x) else '—'
def pct(x):return num(100*x,1)+' %' if pd.notna(x) else '—'
def table(header,rows):return '\n'.join(['| '+' | '.join(header.split('/'))+' |','|---'+'|---:'*header.count('/')+'|']+['| '+' | '.join(map(str,t))+' |' for t in rows])+'\n'
def report():
    out=['# Matrix V11 · Selección de entradas antes de comprar','**29/12/2026 · QuantConnect LEAN · Cuenta inicial de 10.000 USD**',read('veredicto.md').strip(),
    '## Diseño adversarial',
    'El comité dio prioridad a tres objeciones. Averroes exigió congelar cada oportunidad antes de comprar y seguir también las rechazadas. Faraday impugnó comparar el acierto de entrada con el acierto de gestión a las 10:47. Harvey objetó la aproximación lineal del precio de opciones 0DTE. En la réplica se cuestionaron la concentración de NVDA y la dependencia entre volatilidad y recorrido del subyacente. El juez Locke exigió controles de azar, estrés y exclusión de símbolos antes de aceptar complejidad adicional.',
    'Se mantuvo el selector de V4 TRES. Desde las 10:26 hasta las 10:31 ET se recogen las últimas variables. A las 10:31 se congela la decisión. A las 10:32 se revalida sin sustituir el contrato. Se prueba comprar un contrato 0DTE y salir como V4, al siguiente bid admisible después del desplazamiento favorable de una desviación horaria, o desde las 11:32. Cada compra paga el ask, cada venta recibe el bid y se descuenta un dólar por lado. Todas las ganancias son acumuladas del 02/01/2024 al 24/12/2026, 749 sesiones. Peor es el neto de una sola operación. El efectivo sin remunerar deja cero.',
    'El modelo común B estima el beneficio H3 neto en dólares. Usa datos de precio, volatilidad y coste. Se añaden por separado la fortaleza direccional frente a SPY o QQQ, una corrección de residuos regularizada por familia y la revaloración de la opción en escenarios históricos. La combinación usa las tres. Solo se compra con pronóstico positivo después del calentamiento. [Especificación previa y criterios de rechazo](../PROTOCOLO.md).',
    'La IV se infiere a partir del centro bid/ask mediante un modelo europeo sin tipos ni dividendos. La revaloración aplica a la opción actual los movimientos históricos firmados y normalizados, el tiempo de cada salida H3 y los cambios de IV emparejados. Incorpora curvatura y paso del tiempo. Se registran delta y gamma como diagnósticos. El filtro O incorpora el valor estimado como predictor, no como orden directa. La horquilla de salida prevista se aproxima con la actual. El resultado económico se calcula después con los precios del backtest.',
    '## Cómo leer las medidas',
    '**Exactitud de entrada** cuenta compras ganadoras y rechazos correctos de operaciones que habrían terminado sin ganancia con V4. **Acierto de compras** divide las operaciones ganadoras por las compras realizadas, cada una con su propia salida. V4, V8 y ambas V10 compran las mismas candidatas. Para la primera medida se usa su decisión implícita de aceptar todo. No se les atribuye un pronóstico de entrada. AUC mide si el pronóstico ordena mejor una ganadora que una no ganadora. El 0,50 corresponde a un orden sin discriminación. La columna de error mide en dólares el error absoluto medio respecto del neto de V4.']
    for lab,title in [('all','Con NVDA'),('ex','Sin NVDA')]:
        a=r[r.muestra==lab]
        b=p[p.muestra==lab]
        z=c[c.muestra==lab]
        h=js('control/AUD.datos')[lab]['meta']
        q=data('predicciones_'+lab)
        row=a[a.metodo=='V4'].iloc[0]
        def pair(t,base):return b[(b.metodo==t)&(b.vs==base)].iloc[0]
        eq=cf[cf.muestra==lab].iloc[0]
        out+=['## '+title,
        f'{int(row.n)} oportunidades. Acertaría {pct(row.exactitud)} aceptando todas y {pct(1-row.exactitud)} rechazando todas. Esta última regla gana cero. Se incluyeron {h["records"]} observaciones con desenlace, de ellas {h["W"]} de calentamiento y {h["A"]+h["B"]} alternativas. El primer pronóstico se entrenó sobre {int(q.filas.iloc[0])} observaciones y el último sobre {int(q.filas.iloc[-1])}.',
        table('Método/Compras/Ganan/Acierto compras/Exactitud entrada/AUC/Error USD/Neto USD/Peor USD/Peor caso',[[names[d.metodo],d.compras,d.ganan,pct(d.acierto_compras),pct(d.exactitud),num(d.auc,3),num(d.mae),f(d.neto),f(d.peor),str(d.activo)+' '+str(d.dia)] for d in a.itertuples()]),
        'Las pérdidas que se evitan y las ganancias a las que se renuncia se miden sobre la misma oportunidad de V4. Los diferenciales de la derecha son en dólares.',
        table('Filtro/Pérdidas evitadas/Ahorra USD/Ganadoras excluidas/Renuncia USD/Δ V4/Δ V8/Δ V10 relativa/Δ V10 conjunta/Δ B',[[names[d.metodo],d.evitadas,f(d.ahorro),d.sacrificadas,f(d.renuncia),*[f(pair(d.metodo,k).delta) for k in ['V4','V8','V10R','V10']],f(pair(d.metodo,'B').delta) if d.metodo!='B' else '0'] for d in a.itertuples() if d.metodo in ('B','R','F','O','RFO')]),
        'Estrés añade otra media horquilla y un dólar por lado. Demora añade una barra válida a la salida. Se muestra la aportación de NVDA dentro de la cartera de cada método.',
        table('Método/2024/2025/2026/Estrés/Demora/Sin mejor día/NVDA',[[names[d.metodo],*[f(j) for j in y[(y.muestra==lab)&(y.metodo==d.metodo)].neto],f(d.estres),f(d.demora),f(d.sin_mejor_dia),f(d.nvda)] for d in a.itertuples()]),
        'Se usaron 20.000 remuestreos pareados de meses y sesiones, con ceros por inactividad. Los límites inferiores simultáneos bajo estrés se calculan contra V4 al 95 % unilateral, Bonferroni para cuatro variantes y dos universos. El intervalo ordinario es mensual bilateral y sin corrección. El azar conserva tantas compras por año y grupo NVDA/resto como cada variante en 10.000 sorteos.',
        table('Método/IC 95 % Δ V4/Δ estrés/Límite meses/Límite sesiones/Neto medio azar/Azar igual o mejor',[[names[d.metodo],f(pair(d.metodo,'V4').inf95)+' a '+f(pair(d.metodo,'V4').sup95),f(pair(d.metodo,'V4').delta_estres),f(pair(d.metodo,'V4').inf_simult_mes_estres),f(pair(d.metodo,'V4').inf_simult_dia_estres),f(d.media_azar),pct(d.iguala_supera)] for d in z.itertuples() if d.metodo in ('R','F','O','RFO')]),
        f'Al retirar del entrenamiento el propio ticker, el modelo base dejó {f(eq.base_sin_activo)} USD y el familiar {f(eq.familia_sin_activo)} USD. El percentil 95 de 1.000 asignaciones de familias al azar conservando tamaño por número de símbolos fue {f(eq.p95)} USD. El {pct(eq.igual_o_mejor)} igualó o superó el modelo familiar. Las etiquetas aleatorias se usan solo para este diagnóstico.',
        f'En la última predicción, {int(q.faltanIV.iloc[-1])} de {int(q.escenarios.iloc[-1])} escenarios precisaron IV constante por faltar una de las dos estimaciones. En las entradas oficiales faltó la señal económica en {h["missingEV"]} casos y la relativa en {h["missingRel"]}. La permutación de IV usa una realización fija por ajuste, dentro de familia y grupo de duración.']
    links=[]
    for k,pre in [('Control QC','control/AUD'),('V4','ref/TRES'),('V8','ref/V8'),('V10','ref/V10'),('V11','V11')]:
        q=js(pre+'.id.json')
        links.append('['+k+'](https://www.quantconnect.com/project/'+str(q['projectId'])+'/'+q['backtestId']+')')
    out+=['## Trazabilidad y límites',' · '.join(links),
    'V11 se ejecutó en un backtest nuevo. Solo la combinación con NVDA envió órdenes simuladas. Las demás variantes se calcularon en paralelo en LEAN con las mismas oportunidades. Se verificaron los precios de las aceptadas y las rechazadas contra las órdenes originales de V4 y los 1.869 pronósticos contra una segunda implementación de la regresión por mínimos cuadrados aumentados. Las cuentas sin NVDA retiran su participación directa del entrenamiento de entrada, escenarios y evaluación. El universo y selector originales se mantienen y las referencias de índices pueden contener exposición indirecta.',
    'QC truncó el registro a 122 de 199 fragmentos. El control separado en LEAN, sin órdenes, leyó los datos completos en Object Store y verificó la huella de V11. Allí se ejecutaron el segundo cálculo de predicciones y las permutaciones por familia. Localmente se verificó la huella de los 163 contratos, compras y desenlaces frente a V4 y se calcularon remuestreos y comparaciones. El histórico ya había sido explorado. Los intervalos no cubren toda la selección acumulada de versiones, ni sustituyen un periodo futuro intacto. Los precios de minuto y las comisiones fijas no garantizan ejecución real. El primer envío de código fue rechazado por una dependencia de compresión. Se retiró y se exportaron los resultados en texto plano antes de crear el backtest. No hubo una corrida anterior de V11 con resultados.',
    'SHA256 del protocolo '+sha('PROTOCOLO.md'),
    '[Resumen](resumen.csv) · [Comparaciones](comparaciones.csv) · [Por año](anual.csv) · [Por familia](familias.csv) · [Cada operación](detalle.csv) · [Control familiar](control_familias.csv) · [Predicciones](predicciones_all.csv) · [Sin NVDA](predicciones_ex.csv)',
    'Verificación local desde la raíz con Python, NumPy y pandas. Ejecutar primero `python -B verificar.py`. Para regenerar las tablas a partir de predicciones derivadas sin red usar en orden `python -B test11.py`, `python -B analisis.py` y `python -B informe.py`. Para repetir en LEAN, V11.py como archivo principal y mf_signals_*.py de la raíz como módulos. El archivo de observaciones permanece en QC y no se incluye por licencia. El registro de QC usa el identificador del proyecto original en la clave de texto. Para un proyecto nuevo usar su propio identificador.']
    (D/'INFORME.md').write_text('\n\n'.join(out)+'\n',encoding='utf8')
if __name__=='__main__':report()
