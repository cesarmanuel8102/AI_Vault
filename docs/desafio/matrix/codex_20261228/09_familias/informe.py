from auditar import *
def load(n):return pd.read_csv(dst/(n+'.csv'))
def money(v):return '—' if pd.isna(v) else ('0,00' if abs(v)<1.e-5 else f'{v:+.2f}'.replace('.',',').replace('-','−'))
def table(t,cols,heads,amt=''):
    t=t[cols.split()].copy()
    for k in amt.split():t[k]=t[k].map(money)
    return '\n'.join('| '+' | '.join(map(str,r))+' |' for r in [heads.split(),['---']*len(t.columns)]+t.values.tolist())
def main():
    s=load('economia');annual=load('anual');pairs=load('comparacion');p=load('solapamiento');runs=load('corridas')
    pred=load('prediccion')
    v=js(dst/'veredicto.json')
    rt=js('VB.qc.json')['runtimeStatistics']
    z=p[p.grupo=='P'];a=p[p.grupo=='S']
    ctr=load('operaciones');sel=ctr[ctr.arm=='SCAN']
    new=sel[sel.grupo=='S']
    links='\n'.join(f"* {x.arm} · proyecto {x.projectId} · [{x.backtestId}](https://www.quantconnect.com/project/{x.projectId}/{x.backtestId})" for x in runs.itertuples())
    def econ(t):return table(t,'arm n gana neto peor tension sin_mejor','Método Cerradas Ganadas Neto Peor Estrés Sin_mejor','neto peor tension sin_mejor')
    text=f"""# Matrix · 2024–2026 · transferencia histórica en QC LEAN

Del 2 de enero de 2024 al 24 de diciembre de 2026. Cuentas separadas con USD 10.000 iniciales, importes acumulados en USD. Costes y ejecuciones simulados. Peor pérdida individual de una operación cerrada. El efectivo al 0 % es la referencia contable. Estudio retrospectivo sobre fechas reutilizadas.

{econ(s)}

Cumplen las condiciones del [protocolo](../PROTOCOLO.md) para investigación adicional: {', '.join(k for k in v if v[k]) or 'ninguna de las tres variantes'}. La decisión requiere al menos 12 operaciones, beneficio al retirar la mejor, superar ambas referencias cada año con costes base y agravados y un límite inferior positivo en el remuestreo frente a ambas. No autoriza usar dinero real.

## Comparación de señales

VB aplica V3 y valoración conjuntamente en QC. FAM actualiza seis regresiones separadas por trimestre a partir de cierres anteriores, incluyendo las rechazadas. ZERO prueba solo opciones de vencimiento diario ATM o ITM. Combina la probabilidad de un desplazamiento favorable H3 con los retornos netos medios observados con y sin ese desplazamiento. SCAN mantiene todas las decisiones de ZERO y añade oportunidades en otras fechas. Los métodos se comparan por simulación y no se suman sus resultados.

La diferencia de cantidad entre carteras es nuevas menos omitidas. Las sustituciones son el mismo día con otro contrato. El intervalo del 95 % de la diferencia económica es descriptivo, con 10.000 remuestreos emparejados de 36 meses, incluido diciembre parcial.

{table(pairs,'arm contra nueva omitida sustitucion delta_n delta inf sup','Método Frente_a Nuevas Omitidas Cambios ΔN ΔNeto Inferior Superior','delta inf sup')}

El screener ordena alternativas por movimiento de apertura normalizado y penalizado por coste a las 10:31 ET. Considera IWM, QQQ, SPY, DIA, XLF, XLE, XLK, AAPL, MSFT, AMZN, GOOGL y META. Se amplían días, sin añadir símbolos. No se usa otra entrada si falla la revalidación de las 10:32. Se registra un solo candidato adicional por sesión, sin actualizar los modelos con el universo adicional.

* {rt['eval']} sesiones. {len(z)} señales principales y {int((z.estado=='ok').sum())} superan el filtro sobre la opción original a las 10:31 y 10:32. 
* {len(a)} fechas adicionales con candidato. {int((a.estado=='ok').sum())} pasan exposición y cotización original. {len(new)} entradas adicionales, {money(new.neto.sum())} neto, peor {money(new.neto.min())} y estrés {money(new.tension.sum())}.
* Cierres H3 después de un avance favorable de una volatilidad diaria previa de 20 retornos multiplicada por raíz(60/390), o desde 11:32 ET. Compra al ask, venta al bid, cotizaciones del minuto y tamaño bilateral, comisión fija de USD 1 por pata y lado. Estrés sobre los mismos fills con otra comisión y media horquilla por extremo. Un contrato o estructura, o una acción, máximo una posición. No se verificó préstamo de acciones. El supuesto de ejecución no reproduce un libro de órdenes real.

## Resultados por año

{table(annual,'arm anio n gana neto peor tension','Método Año N Ganadas Neto Peor Estrés','neto peor tension')}

## Dónde cambia la economía

{table(load('instrumentos'),'arm grupo inst n neto peor medio cruce comisiones tension','Método Origen Instrumento N Neto Peor Medio Horquilla Comisiones Estrés','neto peor medio cruce comisiones tension')}

P identifica las señales originales y S las adicionales. SUB es una acción, ATM e ITM son opciones de vencimiento diario, SEM es semanal y DEB y CRE son verticales de débito y crédito. El neto se obtiene del movimiento a punto medio menos el cruce de la horquilla y las comisiones.

## Costes de las 100 entradas añadidas

{table(load('costes_anuales'),'anio entradas medio entrada salida comisiones neto peor','Año N Medio Horquilla_entrada Horquilla_salida Comisiones Neto Peor','medio entrada salida comisiones neto peor')}

Los 2.270 USD de ganancia teórica al punto medio se reducen en 1.619,50 USD al comprar al ask, en 1.713,50 USD al vender al bid y en 200 USD por comisiones. El resultado es −1.263 USD. Las 58 ITM adicionales aportan −1.145 USD y las 42 ATM otros −118 USD. La horquilla media de ida y vuelta de todas las operaciones adicionales fue de 33,33 USD, con mediana de 15,25 USD. El deterioro en 2025 y 2026 requiere auditar la calidad de las cotizaciones antes de interpretarlo como comportamiento de mercado.

El 29 de abril de 2026 la call AMZN 265 tuvo puntas 2,70/6,70 al comprar y 2,13/6,30 al salir. El coste respecto al punto medio fue 408,50 USD. El movimiento de los puntos medios restó 48,50 USD y las comisiones 2 USD. Esta simulación usa puntas de barras de minuto, sin verificar que el libro real estuviera disponible al mismo instante. El punto medio es un diagnóstico contable, no un precio de ejecución demostrado. Los precios por operación están en [costes adicionales](costes_adicionales.csv).

La Matrix por familias por sí sola ya perdía 329,50 USD al punto medio, y el especialista perdía 437,50 USD. Mejorar la ejecución por sí sola no demuestra rentabilidad. La regla del screener penalizó el coste relativo al clasificar, pero no exigió que la ventaja sobreviviera a una horquilla máxima al ejecutar. Para una futura prueba se debería estudiar la calidad y persistencia de ambas puntas y la fricción esperada antes de entrar, en un periodo independiente. No se seleccionó ningún umbral después de medir.

## Calidad de la predicción del movimiento H3

Brier menor indica menor error cuadrático en la probabilidad de alcanzar el movimiento. Se compara con la frecuencia histórica de la misma familia disponible al inicio del trimestre. Cada candidato observado cuenta una vez. ATM e ITM pueden compartir día y resultado del movimiento. Se representa una sola vez el panel común y el adicional. Los resultados en sombra nunca entran en la rentabilidad.

{table(pred[pred.arm=='SCAN'].round(6),'grupo anio n h3 brier frecuencia_previa mejora_pct','Origen Año Alternativas Alcanzan_H3 Brier Modelo_frecuencia Mejora_%')}

El resumen de SCAN en QC devolvió 64 estadísticas y omitió el Brier adicional de 2025. Se deja sin estimación. También faltan algunos contadores trimestrales, reconstruidos a partir de las etiquetas disponibles y comparados donde se publicaron. Los archivos entrenamiento_*.csv distinguen los dos orígenes. El contador de aperturas de SCAN se reconstruyó desde las órdenes de entrada, se emparejó cada una con su cierre y se contrastó con las 148 salidas reportadas. Los netos se verificaron contra el saldo de QC.

## Solapamiento

V2 ya utilizó 2024 como entrenamiento y 2025–18/12/26 como evaluación. De {len(p)} fechas con candidato en esta prueba, {int(p.misma_fecha.sum())} aparecen en la cinta de señales de V2 y {int(p.mismo_activo.sum())} coinciden en fecha y símbolo, incluyendo registros posteriores a su corte. Esto no prueba que sean los mismos contratos. La ausencia de coincidencia no prueba independencia de otras investigaciones. El 21, 22 y 23 de diciembre hay también registros de ELON. El tramo posterior al 18 de diciembre es demasiado corto para validar.

{econ(load('posterior'))}

## Evidencia técnica

{links}

{table(runs,'arm sesiones ordenes saldo residuo sin_cierre_observado retrasos fallo_entrada','Método Sesiones Órdenes Saldo Unidades_abiertas Faltan_etiquetas Cierres_tardíos Sin_entrada')}

Cada fill se contrastó con la punta de la orden y la posición por pata. El número de etiquetas faltantes es el de alternativas sin desenlace, no operaciones abiertas. Las marcas de fallo de entrada incluyen candidatos originales sin precio, sin sustituir la señal. Los ajustes de FAM se contrastan con 2022–23 y se excluyen sus operaciones de los saldos del periodo nuevo.

[Operaciones](operaciones.csv) · [Señales](solapamiento.csv) · [Decisiones](decisiones.csv) · [Cambios](cambios.csv) · [Mensual](mensual.csv) · [IDs y hashes](corridas.csv)
"""
    (dst/'INFORME.md').write_text(text,encoding='utf8')
if __name__=='__main__':main()

