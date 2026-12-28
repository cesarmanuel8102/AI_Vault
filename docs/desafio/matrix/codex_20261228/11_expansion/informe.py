from prep import *
import pandas as pd
D=Path('resultado')
def csvfile(name):return pd.read_csv(D/(name+'.csv'))
econ=csvfile('economia').set_index('brazo')
runs=csvfile('corridas').set_index('brazo')
ci=csvfile('intervalos')
m=csvfile('predicciones')
y=csvfile('anual')
r=js('AMP.qc.json')['runtimeStatistics']
lines=[]
def p(x):lines.append(x)
def show(x):
    if pd.isna(x):return '—'
    return f'{x:+.2f}'.rstrip('0').rstrip('.') if abs(x)>.00001 else '0'
def tab(head,rows):
    p('| '+' | '.join(head.split('/'))+' |')
    p('|'+'---|'*len(head.split('/')))
    for row in rows:p('| '+' | '.join(map(str,row))+' |')
    p('')
def qc(k):
    z=runs.loc[k]
    return f'[{k}](https://www.quantconnect.com/project/{z.proyecto}/{z.backtestId})'
p('# Matrix 0DTE · Ampliación, magnitud y ejecución\n')
p('Resultados simulados de QuantConnect LEAN del 2 de enero de 2024 al 24 de diciembre de 2026. Cuenta inicial de 10.000 USD por variante, efectivo al cero, máximo una compra diaria de un contrato. Rendimientos acumulados en USD. El calentamiento y aprendizaje comienzan antes del periodo.\n')
p('## Comparación sobre 749 sesiones\n')
tab('QC/Cierres/Añade/Omite/Gana/Neto/Δ vs LIQ/Peor/Estrés/Sin la mejor/Pasa',[[qc(k),t.n,t.nuevas,t.omitidas,t.ganan,*[show(x) for x in [t.neto,t.delta,t.peor,t.estres,t.sin_mejor]],('referencia' if k=='LIQ' else 'sí' if t.pasa else 'no')] for k,t in econ.iterrows()]+[['Efectivo',0,0,55,0,0,-470,'—',0,0,'control']])
p('LIQ es el filtro de liquidez anterior. AMP amplía la búsqueda, MAG exige confirmación de magnitud y HIB compra limitada y vende a mercado. Son experimentos separados. Cada variante conserva el horizonte H3 y la exposición de la referencia. La peor pérdida corresponde a una posición cerrada. El estrés añade otro dólar más media horquilla de la barra de ejecución por cada extremo.\n')
tab('Método/2024/2025/2026 parcial/Día peor/Contrato',[[k,*[show(t.neto)+' ('+str(t.n)+')' for t in y[y.brazo==k].itertuples()],z.dia_peor,z.contrato_peor] for k,z in econ.iterrows()])
p('## Ampliación\n')
p('Se preservaron las 55 compras, cierres y precios de LIQ. Al quedar libre una sesión a las 10:31 ET se examinó la alternativa mejor clasificada que pasaba el filtro. Las fechas añadidas no modifican el aprendizaje. La preselección por volumen monetario previo se limita a cinco acciones adicionales de las 50 mayores por capitalización y cinco ETF de una lista de 15. Este diseño no evalúa cada cadena de opciones de las 50 acciones cada mañana.\n')
tab('Etapa por activo y sesión/Acciones/ETF',[[name,r[key+'A'],r[key+'F']] for key,name in [('short','Preselecciones'),('no0','Sin opción 0DTE en la dirección'),('scanned','Con contrato para examinar'),('gate','Admisibles en sesiones libres')]])
p(f"Sesiones libres {r['vacant']}. Selecciones previas a revalidación {r['recheck']}. Casos sin historia completa {r['no_history']}, sin barras de apertura o de 10:30 {r['no_open']}. Fechas con universo de fecha distinta {r['stale_universe']}. Consultar universo.csv.\n")
tab('Procedencia/N/Neto/Peor/Estrés',[[{'P':'Principales','S':'Screener previo','A':'Acciones nuevas','F':'ETF nuevos'}[x.origen],x.n,show(x.neto),show(x.peor),show(x.estres)] for x in csvfile('origen').itertuples()])
from diagnostico import coverage
coverage()
p('Las 749 sesiones tienen una lista con fecha efectiva comprobada. Coinciden las 748 listas disponibles de la corrida anterior. La preselección rotó por 54 símbolos adicionales. En las 686 sesiones sin elección de LIQ se evaluaron 2.217 candidatos con contrato ATM. Cuando hay dos alternativas se registra el primer motivo del candidato, sin contar dos veces la sesión por activo.\n')
tab('Resultado a las 10:31/Activos por sesión acumulados',[[u.motivo,u.n] for u in csvfile('ampliacion_motivos').itertuples()])
p('A las 10:32, AVGO (13 diciembre 2024) y GLD (30 octubre 2026) proyectaban 8,06 y 10,73 USD, por debajo de los 11 USD exigidos en ambos casos. TSLA (8 abril 2026) abrió la horquilla a 0,15 USD, superior a 0,10. No se midió aquí el resultado económico posterior de los candidatos descartados. Se identificó el filtro que los excluye, sin establecer si los excluyó correctamente.\n')
p('## Magnitud\n')
p(f"Se pudieron puntuar {len(m)} de las 55 propuestas de LIQ, incluidas las rechazadas con desenlace conocido. Error absoluto medio en unidades de volatilidad diaria {m.mae.mean():.4f} frente a {m.mae_media.mean():.4f} de la media previa por familia. Signo correcto {m.signo.mean():.1%} frente a {m.signo_media.mean():.1%}. La etiqueta mide el movimiento direccional a la salida H3. Es una predicción condicionada por esa regla de salida. Los datos de evaluación no se usan antes del fin de la operación.\n")
from incertidumbre import score
score()
p('Como diagnóstico secundario, se remuestrearon los mismos meses para medir el cambio del error y del signo. La reducción relativa del error fue 4,36 % (intervalo descriptivo 0,93 % a 7,99 %). El signo mejoró 10,91 puntos porcentuales (−9,23 a +32,69). La referencia es la media de entrenamiento por familia, no la previsión original de alcanzar H3, que predice otra variable. La magnitud como veto eliminó 51 operaciones que sumaban +293 USD.\n')
p('## Ejecución híbrida\n')
p(f"Se contrastaron las compras contra {qc('BOTH')} y las ventas contra {qc('LIQ')}. Las 25 órdenes de compra sin ejecución habrían dejado +164 USD. Para las otras 30 posiciones la compra pasiva añade 48 USD a la compra a mercado. Se recuperan 290 USD al eliminar la espera para vender respecto a BOTH. El cruce estricto en una barra posterior solo aproxima la ejecución pasiva. El libro de órdenes real y el turno en cola son desconocidos.\n")
p('## Incertidumbre\n')
tab('Método/Referencia/Δ/Inferior 95 %/Superior 95 %',[[z.brazo,z.referencia,show(z.delta),show(z.inf),show(z.sup)] for z in ci.itertuples()])
p('Se remuestrearon 36 meses emparejados 10.000 veces, incluidos los meses sin cierres y diciembre de 2026 parcial. El histórico ya se había usado. Los intervalos describen la muestra, sin corregir selección múltiple. La simulación de mercado cruza las puntas de la propia barra de revalidación y supone comisiones fijas de 1 USD por orden ejecutada. No se verificó una tarifa personal de IBKR ni se operó una cuenta.\n')
p('Ver PROTOCOLO.md, corridas.csv, anual.csv, predicciones.csv, diferencias.csv y operaciones.csv. Los saldos coinciden con QC. SHA-256 del protocolo '+sha('PROTOCOLO.md'))
(D/'INFORME.md').write_text('\n'.join(lines)+'\n',encoding='utf8')

