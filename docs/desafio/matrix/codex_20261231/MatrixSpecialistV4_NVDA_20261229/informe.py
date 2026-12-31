from auditar import *
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])
sel0=['V2','V3-D','A','B','C','D','ABCD','Malla','Proteccion','Extension']
order=sel0[:2]+tags[1:16]+sel0[7:]
s=results.set_index('modelo').loc[order].reset_index()
s['acierto_%']=100*s.win
s['signo_%']=100*s.signo
s['por_prima_%']=100*s.neto_prima
s['estres_prima_%']=100*s.estres/(s.ops*s.prima_media)
ss=s[s.modelo.isin(sel0)]
i=iv.merge(dfdiff,how='left',on=['contraste','metrica'],suffixes=('','_d'))
used=int(cover.usedFixed.sum())
m=ss.loc[ss.modelo=='ABCD'].iloc[0]
delta=pred.iloc[0]
cols=['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres']
set0=['V3-D vs V2','V3-D vs Cash','ABCD vs V3-D','ABCD vs V2','ABCD vs Cash','A vs V3-D','B vs V3-D','C vs V3-D','D vs V3-D','C vs Malla']+['Efecto '+l for l in 'ABCD']
doc=f"""# Matrix Specialist V4 · NVDA
[Backtest en LEAN](https://www.quantconnect.com/project/{rc['projectId']}/{rc['backtestId']}) · [Control previo V3](https://www.quantconnect.com/project/41904178/a04f55a5f81c6a128bc6e3fce8df31ec) · [Protocolo previo](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Segunda revisión](../REVISION.md) · [Fuentes](../FUENTES.md)

## Decisión del juez tras abrir resultados
{read('JUEZ.md') if Path('JUEZ.md').is_file() else 'Pendiente'}

## Comparación principal
ABCD frente a V3-D cambia el neto acumulado en {m.vsV3:+.2f} USD y frente a V2 en {m.vsV2:+.2f} USD. Su resultado frente a efectivo a interés cero es {m.neto:+.2f} USD. Capital independiente de 10.000 USD. Historial explorado 2022–28 diciembre 2026 tras entrenamiento inicial de dos años. Veinte carteras simuladas dentro de una ejecución de QC. Todas las entradas y salidas son cálculos propios en LEAN con datos de minuto, sin órdenes nativas ni fills del broker. El saldo nativo de QC no mide estas carteras.

A filtra strangles por riesgo de movimiento absoluto ≥1,5 % a una hora. B añade titulares y pares sectoriales al predictor direccional. C cambia los horarios por rupturas con volumen. D activa protección tras +25 % y evalúa prolongar hasta 90 minutos. V2 conserva H1+H2+H3. V3-D añade strangles en indecisión. Malla usa 19 horarios sin ruptura y conserva la lógica de V3-D.

{table(s,['modelo','ops','neto','vsV3','vsV2','peor','DD','acierto_%','estres','sinDia','sinTres'])}

Importes en USD. DD porcentual de máximo a mínimo entre cierres, con riesgo intradía no medido. Acierto económico es la fracción de operaciones netas positivas. Estrés duplica comisiones y fricción de horquilla manteniendo operaciones. sinDia y sinTres quitan los mejores días propios. En la tabla de diferencias se quitan los mejores días de ventaja relativa.

## Predicción
{table(pred,['reloj','n','subidas','signo','signo_B','Brier','Brier_B','MAE_pb','MAE_min','Brier_cruce'],6)}

Sobre los mismos {int(delta.n)} instantes del reloj fijo B cambia el acierto en {100*(delta.signo_B-delta.signo):+.3f} puntos porcentuales. El contador de uso sectorial y textual en orígenes fijos marca {used}, incluyendo eventuales orígenes sin etiqueta completa. B conserva la predicción original si faltan datos. El error de Brier mide calidad probabilística y cuanto menor mejor. El signo es subida frente a retorno no positivo a una hora, con umbral 0,50 para evaluar. La dirección del movimiento de NVDA y la ganancia de la opción son variables distintas. Magnitud absoluta en puntos básicos al final de 60 minutos. Duración en minutos desde el primer cruce de 50 pb hasta que deja de sostenerse, truncada al final de la hora y cero si no cruza. Solo B cambia la distribución direccional. Ninguna hipótesis cambia el modelo de magnitud o duración en los mismos instantes.

{table(pred,['reloj','extremos','P_cola','Brier_cola','Brier_hora','pasan_A','cola_pasa','cola_fuera'],6)}

A se mide sobre todos los orígenes y en cartera solo filtra strangles. Su referencia es la frecuencia histórica del horario más cercano. Las rupturas son una selección diferente, con etiquetas superpuestas. Una mejor tasa condicionada no prueba que haya mejorado el predictor.

{table(i[i.metrica.str.startswith('mejora')],cols[:5],6)}

Valores positivos de mejoraB y mejoraCola significan menor Brier que la predicción original y que la frecuencia horaria, respectivamente.

## Diferencias emparejadas
{table(i[i.contraste.isin(set0)],cols)}

Cada efecto es la media de ocho comparaciones del mismo conjunto con y sin el factor. Intervalos simultáneos aproximados del 95 % para {len(iv)} contrastes mediante 50.000 remuestreos comunes de 60 meses, máximo estandarizado {crit:.3f}. Preservan dependencia intramensual, sin corregir la elección histórica de NVDA, las versiones anteriores o la dependencia entre meses. Los intervalos expresan incertidumbre de la muestra. El análisis requiere evidencia prospectiva independiente.

## Costes, exposición y salidas
{table(ss,['modelo','ops','bruto','comision','spread','prima_media','por_prima_%','estres_prima_%','bloqueos','sin_punta','capital','retrasos'])}

Bruto al medio antes de fricciones, 1 USD por contrato y lado. Por prima divide resultado por suma de desembolsos con comisión de entrada, sin ajustar tiempo en mercado. Límite de 1.000 USD por entrada, una posición simultánea, un contrato por pata, compra al ask del minuto siguiente y venta al bid conjunto. Los contadores de ejecución parten de propuestas que ya pasaron filtros en el instante de la señal. sin_punta incluye cotizaciones inválidas, tamaño insuficiente y vetos de horquilla en entrada. La demora de salida se cuenta desde el momento programado. Ni prioridad de ejecución ni simultaneidad intraminuto están garantizadas.

{table(ss,['modelo','armadas','stop','stop_perdida','neto_stop','extiende','neto_ext','tiempo','antes','despues'])}

Los resultados de protecciones y extensiones pueden solaparse. neto_stop y neto_ext recogen resultados completos, no el aporte incremental. El tiempo se mide desde la señal. stop_perdida cuenta cierres activados por protección que perdieron dinero.

## Composición
{table(vehicles[vehicles.modelo.isin(sel0[:7])],['modelo','vehiculo','ops','neto','estres'])}

{table(ss,['modelo','n_eval','signo_%','Brier','MAE_pb','MAE_min','extremos','cola_strangle','fecha','minuto','pata'])}

Precisión condicionada a entradas evaluables. Las últimas tres columnas identifican la peor operación, con minuto de la señal desde medianoche en Nueva York.

## Calendario
{table(annual[annual.modelo.isin(sel0[:7])],['year','modelo','ops','neto','estres'])}

## Integridad
Se conciliaron 120 filas de controles mes a mes con la versión anterior para operaciones, neto, estrés, pronósticos y errores. [Conciliación](conciliacion.csv) · [Cobertura](cobertura.csv) · [Resultados](comparacion.csv) · [Predicciones](prediccion.csv) · [Intervalos](intervalos.csv) · [Mensual](mensual.csv).

- Proyecto {rc['projectId']}, backtest {rc['backtestId']}, archivo {tag}.py con SHA-256 {rc['sha256']}.
- Protocolo {rc['protocol']}. Datos extraídos {sig}. Módulos en ../{tag}.id.json.
- Repetir el análisis local con python -B -X utf8 informe.py {tag} desde la carpeta del estudio. Los agregados descargados permiten verificar totales y contrastes. Para reconstruir cada operación se requiere volver a procesar las cotizaciones en LEAN.
"""
(R/'INFORME.md').write_text(doc,encoding='utf8')

