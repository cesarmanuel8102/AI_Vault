from auditar import *
def table(df):
    def row(x):return '| '+' | '.join(str(k) for k in x)+' |'
    return '\n'.join([row(df.columns),row(['---']*len(df.columns))]+[row(x) for x in df.to_numpy(dtype=object)])
def show(df,cols):return table(df[cols.split()].round(5))
def money(x):return f'{x:,.2f}'
def inter(key,k):
    x=intervals[(intervals.contraste==key)&(intervals.metrica==k)].iloc[0]
    return f'{x.cambio:+.5f} [{x.inf95:+.5f}, {x.sup95:+.5f}]'
base=results.iloc[0];end=results.iloc[-1];both='1+2+3+4 vs V1'
ev=cover[cover.year>=2022].sum(numeric_only=True)
def n(k):return int(ev.get(k,0))
def sel(a,ls):return a[a.modelo.isin(ls)]
judge=read('JUEZ.md') if Path('JUEZ.md').exists() else 'Pendiente'
lead=read('LECTURA.md') if Path('LECTURA.md').exists() else 'Pendiente'
r=f"""# Matrix Specialist V2 · NVDA

[Backtest LEAN {tag}](https://www.quantconnect.com/project/{rc['projectId']}/{rc['backtestId']}) · [Protocolo previo](../PROTOCOLO.md) · [Debate y fallo previo](../COMITE.md) · [Fuentes](../FUENTES.md) · [Auditoría del comité](../REVISION.md)

{lead}

## Pregunta principal

La combinación de las cuatro hipótesis produjo {int(end.ops)} cierres, USD {money(end.neto)} netos y una peor operación de USD {money(end.peor)}. Su diferencia frente al control fue de USD {money(end.delta)}. El efectivo sin remunerar tuvo cero operaciones, resultado y drawdown cero.

V1 carecía de operaciones. Para medir un diferencial económico se congeló una regla nueva para V1 y para los demás brazos sin H4. Se compra una call ATM si p(subida)>55 % o una put si es inferior al 45 %. Sin señal se conserva efectivo. El pronóstico V1 reproduce sus seis cifras por mes en los 60 meses (tolerancia 0,000001). No se trata del rendimiento de una cartera histórica de V1.

* 1 = información del straddle y veto de precio. El pronóstico de magnitud debe superar la referencia implícita para comprar opciones si hay H1 válida.
* 2 = titulares, resultados ya publicados y contexto sectorial.
* 3 = retardos de AMD, SMH, QQQ y NVDA.
* 4 = elección de instrumento por utilidad estimada, incluyendo efectivo. Sustituye la regla del 55 % y puede elegir una exposición distinta. Por construcción mantiene las mismas predicciones del subyacente.

## Pronósticos

3.730 pronósticos de 60 minutos, 2022 a 28/12/2026, entrenamiento inicial 2020–2021, reajuste trimestral usando solo los ocho trimestres anteriores. A las 10:15, 12:15 y 14:15 ET. Mismo historial utilizado en V1, retrospectivo. La columna acierto es la fracción de predicciones correctas del signo terminal al umbral de 50 %, no el acierto de las operaciones. En los errores y Brier, menor es mejor. MAE_pb se refiere a la magnitud del retorno final absoluto, 100 pb equivalen a 1 %. MAE_min mide la duración desde el primer cierre fuera de ±0,5 % hasta el reingreso, cruce al otro lado o fin del horizonte, con cero si no hubo cruce. MAE_cond solo sobre cruces. Brier_cruce mide la probabilidad de cruzar, no su signo.

{show(results.iloc[:8],'modelo Brier acierto MAE_pb MAE_min Brier_cruce MAE_cond')}

## Economía simulada en QC

USD 10.000 por cuenta independiente, un contrato por pata o acciones enteras y USD 1.000 máximos por entrada. Compras al ask y ventas al bid en t+1 y t+60. Costes por lado y pata. Estrés por duplicación del coste de spread y comisión sobre la misma cinta. DD_pct entre cierres. El motor de LEAN calculó carteras paralelas internas sin enviar órdenes. Los fills son hipótesis basadas en puntas de minuto, sin garantía de ejecución real o simultánea. El P&L de la cuenta nativa de QC es cero. No hubo conexión a IBKR.

{show(results,'modelo ops neto delta peor estres DD_pct acierto_trades desembolso_medio retrasos')}

### Dónde se pierde valor

medio_bruto valora las mismas operaciones al punto medio antes de costes. Se restan horquilla y comisiones. No equivale a precios realizables. La exposición media corresponde al desembolso, no a delta equivalente. Un menor número de entradas puede explicar una caída de pérdidas.

{show(results,'modelo medio_bruto horquilla comision neto faltante capital fecha hora_min vehiculo unidades')}

Las tres últimas columnas y fecha identifican el origen ET en minutos desde medianoche, instrumento y unidades de la peor operación, no el instante de ejecución. Los ceros en fecha indican que no se registró pérdida. El redondeo puede afectar a la última cifra decimal.

{show(sel(types,['V1','4','1+2+3+4']),'modelo vehiculo ops neto')}

### Por año

{show(sel(annual,['V1','4','1+2+3+4']),'year modelo ops neto estres Brier MAE_pb MAE_min')}

## Contraste del conjunto frente a V1

Positivo siempre expresa mejora. Los signos de los errores se invierten al comparar. Intervalos simultáneos del 95 % mediante 50.000 réplicas mensuales emparejadas. Sesenta meses, diciembre final parcial, semilla 291226. Los contrastes monetarios son sumas para el periodo completo, con tamaños históricos fijos. No se reinvierten los resultados remuestreados.

{show(intervals[intervals.contraste.str.startswith('1+2+3+4 vs')],'contraste metrica cambio inf95 sup95')}

### Aporte marginal de cada hipótesis

Cada cambio promedia los ocho pares con y sin ese componente, manteniendo los otros tres constantes. H4 tiene efecto predictivo exactamente cero por diseño. Se excluyen del ajuste los contrastes de diferencia idénticamente nula.

{show(intervals[intervals.contraste.str.endswith('marginal')],'contraste metrica cambio inf95 sup95')}

## Cobertura

En evaluación hubo {n('orig')} instantes antes de comprobar la hora posterior. {n('atmchange')} cambios de strike ATM entre preparación y decisión. H1 disponible en {n('H1')}, H2 en {n('H2')} y H3 en {n('H3')}. Las tres ampliaciones estuvieron activas en {n('full')}. En {n('news24')} instantes hubo alguna noticia en la ventana retrasada, y en {n('filings')} estaba activa la variable posterior a presentaciones de resultados. Disponibilidad del bloque H2 significa que se observaron sus variables de sector, no que las noticias o los registros estuvieran completos.

{table(cover.reindex(columns=['year','days','orig','news','news24','filings','pair','atmchange','H1','H2','H3','full'],fill_value=0).fillna(0).astype(int))}

## Juez tras los resultados

{judge}

## Evidencia

- [Motor en QC](../{tag}.py) y [selección y contabilidad](../mf_signals_econ.py). [Identificadores y hashes](../{tag}.id.json).
- [Mensual](mensual.csv), [anual](anual.csv), [instrumentos](instrumentos.csv), [16 carteras](comparacion.csv), [ajustes](ajustes.csv), [32 pares](marginales.csv) e [intervalos](contrastes.csv).
- SHA-256 protocolo {rc['protocol']}. SHA-256 de agregados QC {sha(tag+'.datos')}. La huella abreviada de la exportación se contrasta con QC. El archivo conserva sumas mensuales, extremos y contadores, no un archivo tick a tick de operaciones.
- Desde la carpeta padre se puede repetir la conciliación con python -B -X utf8 auditar.py {tag} y el informe con python -B -X utf8 informe.py {tag}. Pruebas locales mediante python -B -m pytest -q -p no:cacheprovider test2.py.
- La primera corrida completa [X](https://www.quantconnect.com/project/41900923/060a9e07e8a58c518253ad15308c5611) falló el 1 de enero de 2020 por un conflicto de zona horaria. Se preservó el fallo y se normalizó el reloj UTC sin variar el protocolo.
"""
(O/'INFORME.md').write_text(r,encoding='utf8')

