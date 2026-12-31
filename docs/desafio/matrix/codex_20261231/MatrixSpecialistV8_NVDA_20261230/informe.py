from auditar import *
import atribucion
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])

a=results.set_index('modelo')
sel=['V5-B','A','B','C','D','ABCD']
s=a.loc['ABCD']
r=a.loc[sel+tags[16:]].reset_index()
j=iv.merge(dfdiff,how='left',on=['contraste','metrica'],suffixes=('','_d'))
main=['ABCD vs V5-B','ABCD vs Cash','V5-B vs Cash']+[x+' vs V5-B' for x in 'ABCD']+['Efecto '+x for x in 'ABCD']+['C vs C_media','D vs D_ratio','D vs D_pareado']
bands=j[j.contraste.isin(main)&j.metrica.isin(['neto','estres'])]
check=ch[ch.contraste.isin(main+[x+' vs V5-B' for x in tags[16:]])]
detail=ch.set_index('contraste').loc['ABCD vs V5-B']
old7=pd.read_csv(prior/'resultado/panel.csv')
side=out(pd.concat([old7[old7.modelo.isin(['V2','V3-D','V5-B','ABCD'])].replace({'modelo':{'ABCD':'V7 ABCD'}}),r[r.modelo!='V5-B']],ignore_index=True)[['modelo','ops','neto','peor','DD','win','signo','estres']],'panel')
valid=iv[(iv.metrica=='estres')&(iv.inf95>0)&iv.contraste.str.endswith(' vs V5-B')].contraste.tolist()
def optional(file):return read(file) if Path(file).exists() else ''
def link(c):return f"https://www.quantconnect.com/project/{c['projectId']}/{c['backtestId']}"
text=f"""# NVDA · Matrix Specialist V8

## Hipótesis principal

Con 10.000 USD iniciales, ABCD cerró {int(s.ops)} operaciones, {s.neto:+,.2f} USD netos y {s.estres:+,.2f} con costes dobles. Diferencia de {s.vsV5:+,.2f} USD respecto de V5-B y {s.vsV7:+,.2f} respecto de V7 combinada. El efectivo sin remunerar dejó cero. Son acumulados desde enero de 2022 al 28 de diciembre de 2026.

{optional('LECTURA.md')}

[Gráfico interactivo](NVDA_V8.html) · [QC V8R]({link(rc)}) · [V7R]({link(js(prior/'V7R.id.json'))}) · [Protocolo](../PROTOCOLO.md) · [Debate](../COMITE.md) · [Revisión previa](../REVISION.md) · [Fuentes](../FUENTES.md)

## Qué se probó

A corrige las probabilidades con errores previos de NVDA en 50 situaciones parecidas por compresión y volumen. B aprende cómo cambia la dirección después de extensión y pérdida de velocidad. C compara el desplazamiento mediano con el precio de compra del straddle ajustado a una hora. D cambia strike o vencimiento según el beneficio esperado en dólares, con tope de prima del original.

Se conservan los horarios de Nueva York 10:15, 12:15 y 14:15. A y B se ajustan con pronósticos de trimestres anteriores a partir de 2022. Durante el arranque, el brazo que carece de historial suficiente conserva el pronóstico previo. La prueba mide anticipación a 60 minutos y no adelanta los horarios de entrada.

## Referencias y controles

Neto, peor operación y estrés en dólares. DD en porcentaje entre cierres. Win es el porcentaje de operaciones netas positivas. Signo es el acierto sobre la dirección de NVDA a una hora en el subconjunto de cada brazo, que incluye strangles. No deben confundirse. V2 y V3-D proceden del panel previo. La columna ABCD sin prefijo corresponde a V8.

{table(side,list(side.columns))}

## Calidad del pronóstico sobre horarios comunes

{table(pred,['modelo','n','signo','Brier','Brier4','MAE_pb','MAE_media','lado_cambia'],5)}

Signo en porcentaje. Menos error Brier es mejor. Brier4 distingue subida y bajada a cada lado del umbral absoluto de 150 pb. Los errores de magnitud son en puntos básicos, con mediana y con media. A tuvo vecinos suficientes en {int(ready.vecinos.sum())} horarios. B tuvo regresión y variables disponibles en {int(ready.ridge.sum())} de {int(ready.direccional.sum())} casos direccionales. El straddle se incorporó en {int(ready.straddle.sum())} y el desplazamiento posterior superó su referencia al medio en {int(ready.supera.sum())}. C y D heredan las probabilidades. El error de duración permanece en 6,72 min, sin cambio de modelo temporal.

Diferencias frente a V5-B en los 3.730 pronósticos. Signo en fracción. Los intervalos consideran en conjunto los contrastes registrados.

{table(iv[~iv.metrica.isin(['neto','estres'])],['contraste','metrica','cambio','inf95','sup95'],6)}

## Comparación de todas las carteras

{table(results,['modelo','ops','win','neto','vsV5','peor','DD','estres','sinDia','sinTres','fallan'])}

Cash al 0 %. C_media compara la media frente al punto medio del straddle. D_ratio maximiza rendimiento estimado sobre desembolso. D_pareado exige además prima y delta monetaria absoluta dentro del 10 % de la referencia al decidir. Todas las reglas de D exigen desembolso no superior al original en selección y entrada. Las sensibilidades pueden variar durante el siguiente minuto. La mínima caja de todas las carteras fue de {a.minimo.min():,.2f} USD.

## Descomposición

{table(check,['contraste','n_par','cambian','lado','delta_par','extra','neto_extra','excluidas','ganadoras_excluidas','ganancia_sacrificada','perdida_evitada'])}

Cambio neto de ABCD = {detail.delta_par:+.2f} por señales comunes + ({detail.neto_extra:+.2f}) por nuevas entradas − ({detail.neto_excluido:+.2f}) por excluidas. Cambian incluye cambios de vencimiento, strike o tipo. Los efectos individuales no son sumables porque comparten señales.

{table(r,['modelo','bruto','comision','spread','neto','prima_media','delta_abs','gamma','vega','demora'])}

Bruto a punto medio. Prima media incluye comisión inicial. Sensibilidades al seleccionar. En estrés se resta nuevamente la comisión y la distancia entre punta y medio, con operaciones congeladas. Demora cuenta salidas posteriores al objetivo de 60 minutos por falta de precio o tamaño.

## Dependencia temporal y focalización

{table(annual[annual.modelo.isin(sel)].pivot(index='year',columns='modelo',values='neto').reset_index(),['year']+sel)}

Cada efecto promedia ocho diferencias emparejadas. Se tomaron 50.000 remuestreos comunes de meses con reposición sobre 60 bloques, el último incompleto. Intervalos aproximados simultáneos del 95 % por máximo estandarizado entre {len(iv)} contrastes. SinDia y sinTres suprimen las mejores jornadas del diferencial. No corrigen la reutilización del histórico en investigaciones previas.

{table(bands,['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres'])}

Comparaciones con límite inferior positivo contra V5-B en estrés: {', '.join(valid) or 'ninguna'}. Cualquier mejora histórica exige confirmación inédita.

## Juez adversarial

{optional('JUEZ.md')}

## Ejecución y trazabilidad

El [primer intento](https://www.quantconnect.com/project/41934116/14edbbcdb55522dd45414e14aecb11c5) falló el primer día de entrenamiento por una referencia al módulo de vencimientos. V8R corrigió la referencia y agregó campos de auditoría. V5-B se reprodujo con las mismas 103 operaciones y huella global de pronósticos. La API de resultados de V8R devolvió solo parte de las estadísticas mensuales. La [réplica de auditoría]({link(js('V8Check.id.json'))}) conservó el código de decisión y los módulos. Exportó los 60 meses junto con el SHA-256 del registro económico completo generado en paralelo. Coincidieron el SHA-256 económico y los 200 caracteres conservados de cada uno de los 33 meses visibles en V8R. La serie completa procede de la réplica. Se conciliaron los saldos y riesgos de las 19 carteras. Un contrato por pata, sin superposición, NVDA en bruto. Compras al ask del minuto siguiente y ventas al bid a los 60 minutos desde la señal. Cartera simulada dentro de LEAN a partir de puntas de minuto. Cero órdenes nativas. No mide impacto, prioridad ni simultaneidad real de las patas. No se utilizó broker.

- SHA-256 protocolo {rc['protocol']}
- Código QC {rc['sha256']}
- Traza económica {sig}
- Huella de la predicción de referencia {rt['predMS']}

Desde la carpeta superior, `python -B -X utf8 informe.py {tag}` y `python -B -X utf8 grafico.py` reconstruyen la entrega con las trazas guardadas y la carpeta V7. [Panel](panel.csv) · [todas las carteras](comparacion.csv) · [predicción](prediccion.csv) · [operaciones](operaciones.csv) · [exclusiones de ejecución](exclusiones.csv) · [pares](cambios.csv) · [intervalos](intervalos.csv) · [conciliación](conciliacion.csv).
"""
(R/'INFORME.md').write_text(text,encoding='utf8')
print('Informe',len(text))

