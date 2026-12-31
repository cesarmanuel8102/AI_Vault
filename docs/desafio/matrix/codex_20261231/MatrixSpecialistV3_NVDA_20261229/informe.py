from auditar import *
def table(df):
    def row(x):return '| '+' | '.join(str(k) for k in x)+' |'
    return '\n'.join([row(df.columns),row(['---']*len(df.columns))]+[row(x) for x in df.to_numpy(dtype=object)])
def show(df,cols,n=4):return table(df[cols.split()].round(n))
def top(k):
    a=results.iloc[k]
    return f"{tags[k]} tuvo {int(a.ops)} operaciones, USD {a.neto:,.2f} netos, USD {a.peor:,.2f} de peor operación y {a.DD:.2f} % de drawdown entre cierres"
def pivot(rows):
    return annual[annual.modelo.isin(rows)].pivot(index='year',columns='modelo',values='neto').reindex(columns=rows).reset_index().round(2)
def note(n):
    return read(n+'.md') if Path(n+'.md').exists() else 'Pendiente'
summary=cover[cover.year>=2022].groupby('symbol').sum(numeric_only=True).drop(columns=['year']).reset_index()
best=int(results.iloc[:16].neto.idxmax())
short=list(dict.fromkeys([0,1,2,4,8,15,best]))
which=[tags[j] for j in short]
doc=f"""# Matrix Specialist V3 · Experimento NVDA y transferencia

[Backtest en QuantConnect](https://www.quantconnect.com/project/{rc['projectId']}/{rc['backtestId']}) · [Referencia V2](https://www.quantconnect.com/project/{ref['projectId']}/{ref['backtestId']}) · [Método fijado antes de medir](../PROTOCOLO.md) · [Comité adversarial](../COMITE.md) · [Revisión de implementación](../REVISION.md) · [Fuentes](../FUENTES.md)

## Veredicto

{note('LECTURA')}

{top(15)}. {top(0)}. El efectivo sin remunerar dejó USD 0, con cero operaciones y drawdown nulo. Horizonte completo, sin anualizar, entre enero de 2022 y el 28 de diciembre de 2026. Aprendizaje desde 2020. Muestra retrospectiva reutilizada, sin validación prospectiva.

## Cómo interpretar las 16 políticas

- V2 equivale a H1+H2+H3 de Specialist V2. El control debe replicar mensualmente sus resultados y predicciones. Las letras representan únicamente los cambios de V3.
- A reemplaza el filtro de movimiento implícito del straddle por una valoración de la posición exacta al cabo de una hora. Usa la distribución de V2 y mantiene la volatilidad implícita al origen. Se descuenta el precio de compra y la fricción estimada.
- B suprime las calls direccionales y mantiene las puts. No invierte una señal alcista. Con D pueden aparecer strangles.
- C amplía solo si NVDA deja el turno libre. Prioriza el suplente elegible con mayor distancia de la probabilidad de subida al 50 %, con desempate alfabético. Máximo una estructura abierta para toda la cartera. La comparación individual por activo usa tres réplicas adicionales sin mezclar su capital con C.
- D admite un strangle OTM adyacente con esperanza estimada positiva y probabilidad de subida entre 45 % y 55 %. Sin A conserva el veto de precio de V2.

## Economía · USD 10.000 por cartera

Cada cartera es un libro interno de LEAN con sus propias posiciones y saldo, sin órdenes al broker. El panel nativo de QC refleja cero transacciones. La ejecución hipotética usa puntas de minuto con tamaño y precios adversos, sin acreditar un fill de mercado. Límite USD 1.000 de entrada, una unidad por pata, señal a las 10:15, 12:15 y 14:15 ET, entrada al minuto siguiente, salida en el minuto 60 o primera cotización válida posterior. El estrés duplica el coste estimado de horquillas y comisiones manteniendo la misma secuencia de transacciones. Los resultados inferiores a −10.000 bajo estrés serían extrapolaciones sin freno de insolvencia. DD es el máximo descenso porcentual al cierre de operaciones. El peor resultado corresponde a una estructura cerrada, sin marcar pérdidas intraminuto.

{show(results.iloc[:16],'modelo ops extra neto dif peor DD estres exMejor positivo neto_op',3)}

Extra y dif comparan operaciones y dólares con V2. ExMejor excluye el mejor día de cada cartera. Positivo es la fracción de cierres rentables. [Detalle con fecha y minuto del peor caso, estrés, retrasos y rechazos](comparacion.csv).

### Dónde se produce el cambio

{show(results.iloc[short],'modelo bruto comision spread neto capital_op cierres_tarde max_min solapamiento cotizacion capital',3)}

Bruto representa valorar las mismas transacciones al medio. Capital_op es el desembolso medio, sin equiparar delta. Max_min son minutos adicionales sobre la hora prevista.

{table(pivot(which))}

### Vehículo y activo

{show(vehicle[(vehicle.modelo.isin(which))&(vehicle.ops>0)],'modelo tipo clave ops neto estres',3)}

No sumar las filas de símbolos a las de estructuras. Son dos descomposiciones de las mismas operaciones. [Todas las variantes](desglose.csv).

## Transferencia y predicción

Al aplicar el mismo criterio de V2 a cada activo de forma independiente se obtiene lo siguiente.

{show(results.iloc[[0,16,17,18]],'modelo ops neto peor DD estres capital_op positivo',4)}

El pronosticador de NVDA se conserva. La capacidad predictiva global se evalúa sobre todos los orígenes de cada titular, contra su frecuencia y distribución empíricas por hora. Un Brier inferior representa menor error de las probabilidades. Signo es el acierto de subida frente a no subida con umbral del 50 %. MAE_pb mide el error en puntos básicos del retorno absoluto a 60 minutos. MAE_min es el error de la duración restringida del primer desplazamiento de ±0,5 %, con cero si no se activa. Brier_cruce evalúa el evento sin considerar lado. El objetivo no mide el máximo intrahorario.

{show(pred,'simbolo metodo n subidas cruces Brier signo MAE_pb MAE_min Brier_cruce',6)}

### Predicción condicionada a señales ejecutadas

Cada subconjunto contiene casos potencialmente distintos. El acierto de signo en strangles es puramente diagnóstico. No acredita que se haya elegido una dirección ni que la predicción subyacente haya mejorado.

{show(results.iloc[:16],'modelo ops n_eval Brier signo MAE_pb MAE_min Brier_cruce',5)}

## Incertidumbre y concentración

Incrementos positivos significan mejora. Intervalos simultáneos al 95 % con 50.000 réplicas emparejadas de 60 meses, último mes parcial, semilla 291226. Se ajustó por el máximo estandarizado de {len(iv)} contrastes de variación no nula. Los efectos marginales promedian ocho pares. Los periodos de ajuste solapados, la selección retrospectiva de empresas y las versiones anteriores evaluadas en este histórico siguen siendo fuentes de sesgo.

{show(iv[iv.contraste.str.startswith(('efecto','ABCD vs'))],'contraste metrica cambio inf95 sup95',3)}

{show(iv[iv.contraste.str.endswith(' vs hora')],'contraste metrica cambio inf95 sup95',6)}

La exportación conserva el mejor resultado diferencial diario de cada variante frente a V2 y el mejor día de cada efecto marginal medio. Las columnas sin_mejor y sin_mejor_x2 restan esos valores calculados en LEAN sobre días emparejados. El día puede diferir entre escenarios. Se contrasta con pisos conservadores calculados a partir de extremos, operaciones y flujos mensuales. En pares individuales sin exportación exacta solo se muestra el piso.

{show(bounds,'contraste neto sin_mejor estres sin_mejor_x2',2)} [Cotas](diferencia.csv) · [Pares](pares.csv) · [Intervalos completos](intervalos.csv).

## Datos, integridad y limitaciones

[Primera corrida descartada para C](https://www.quantconnect.com/project/41904178/fee100b5bf81bdd1b7c2b81674b56402). La suscripción de Meta como FB no entregó historial. Se corrigió la identificación a META, se añadió validación de cobertura, reinicio defensivo de selecciones antes del origen y registro de máximos diferenciales diarios. [Segundo intento](https://www.quantconnect.com/project/41904178/a95c35fc936e46b8c20078dd26fc6497) detenido el 8/6/2022 a las 20 ET por una entrada sin objeto de noticias coincidiendo con el cambio de símbolo. El algoritmo final omite y cuenta ese tipo de entrada. Prueba local con dos emisores al mismo instante, uno sin contenido. Se preservaron las hipótesis, los módulos matemáticos y el protocolo. Se exigió coincidencia de predicciones agregadas mensuales para los otros tres activos y de la economía de las políticas sin C y las réplicas AMD y TSLA entre ambas corridas.

{table(summary)}

News cuenta titulares únicos según el reloj de QC. News24 son instantes con actividad informativa retrasada, no anuncios verificados. Full marca los tres bloques disponibles para el especialista. H1, H2 y H3 en esta tabla se refieren a la base de V2. Se conserva la fuente de semiconductores también para Tesla y Meta. Los resultados no aíslan causalidad ni permiten tratar estas empresas como una selección representativa.

- Verificación por mes de los {int(n[0])} orígenes de NVDA, sus cinco medidas predictivas y sus operaciones, neto y estrés del control. [Conciliación](conciliacion.csv). La verificación trabaja sobre agregados y no certifica individualmente cada tick.
- [Cortes de entrenamiento](ajustes.csv) · [Cobertura](cobertura.csv) · [Predicciones mensuales](prediccion_mensual.csv) · [Pérdidas y ganancias por mes](mensual.csv) · [Años](anual.csv).
- [Algoritmo](../{tag}.py) · [Reglas y contabilidad](../mf_signals_v3.py) · [Identificadores y hashes](../{tag}.id.json). SHA-256 protocolo {rc['protocol']}. SHA-256 del agregado recuperado {sig}. Motor {bt.get('status')}.
- Para regenerar los cálculos desde el log guardado, ejecutar python -B -X utf8 informe.py {tag} desde la carpeta padre. Las pruebas locales se ejecutan con python -B -m pytest -q -p no:cacheprovider test3.py.

## Dictamen independiente

{note('JUEZ')}
"""
(R/'INFORME.md').write_text(doc,encoding='utf8')

