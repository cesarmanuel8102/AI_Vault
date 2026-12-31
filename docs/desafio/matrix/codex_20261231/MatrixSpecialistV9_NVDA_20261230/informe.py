from auditar import *
import diagnostico
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])

def link(row):return f"https://www.quantconnect.com/project/{row['projectId']}/{row['backtestId']}"
def note(k):
    p=Path(k+'.md')
    return read(p) if p.exists() else ''
sel=['V5-B','V8','Crudo','A','B','C','D','ABCD','B_puro']
short=out(results.set_index('modelo').loc[sel].reset_index(),'panel')
u=short[short.modelo=='ABCD'].iloc[0]
key=ch.set_index('contraste')
i=iv.merge(dfdiff,how='left',on=['contraste','metrica'])
look=['ABCD vs V5-B','ABCD vs Crudo','ABCD vs V8','ABCD vs Cash','V5-B vs Cash','V8 vs Cash']+['Efecto '+c for c in 'ABCD']
det=pred[pred.modelo.isin(sel)]
x=names.index('ABCD')
bits=ready=','.join(k+' '+str(int(n)) for k,n in zip(coverage.factor,coverage.n))
l=limit[limit.modelo.isin(sel)]
common=key.loc['ABCD vs V5-B']
h=prior('prediccion').iloc[0]
ks=iv[(iv.metrica=='estres')&(iv.inf95>0)&iv.contraste.str.endswith(' vs V5-B')]
report=f"""# NVDA · Matrix Specialist V9

**Contraste principal.** V9 ABCD dejó {u.neto:+.2f} USD en {int(u.ops)} operaciones frente a +4.886 de V5-B, +3.024 de V8 ABCD y 0 del efectivo sin remuneración. Respecto a V5-B, el cambio neto fue {u.vsV5:+.2f} USD. Saldo final {10000+u.neto:.2f} USD. Cifras acumuladas del 1 de enero de 2022 al 28 de diciembre de 2026.

{note('LECTURA')}

[QC V9]({link(id9)}) · [QC V8]({link(js(prev/'V8R.id.json'))}) · [Gráfico de las carteras](NVDA_V9.html) · [Protocolo](../PROTOCOLO.md) · [Debate previo](../COMITE.md) · [Revisión técnica](../REVISION.md) · [Fuentes](../FUENTES.md)

## Mismo subyacente y distinta valoración

V9 modifica la estimación económica de opciones para las estructuras escogidas por V5-B. Se conservan la señal y el horario del pronóstico del subyacente, con {h.signo:.2f} % de acierto de dirección sobre 3.730 horarios. El error de magnitud fue {h.MAE_pb:.3f} pb. En V8 combinada, la recalibración A+B había obtenido {prior('prediccion').iloc[3].signo:.2f} %. La vuelta al pronóstico original explica la diferencia entre versiones en el subyacente.

A calibra la esperanza neta en USD. B mezcla en partes iguales la revaloración inicial y un pronóstico del bid conjunto a los 60 minutos. C estima diferencias de error por calls, puts y strangles. D aplica un ajuste por régimen de volatilidad dentro de cada estructura. El orden es B, A, C, D. Los ajustes se estiman sobre los errores de pronósticos emitidos en trimestres previos. B_puro es el control de estimación directa con retorno al modelo original cuando faltan datos.

## Cartera completa y límites

{table(short,['modelo','ops','neto','vsV5','vsV8','peor','DD','win','estres','sinDia','sinTres'])}

DD es el máximo retroceso porcentual entre cierres, sin medir la caída intraposición. Win es el porcentaje de operaciones netas positivas, distinto del acierto predictivo. Estrés duplica costes manteniendo las operaciones. SinDia y sinTres restan las mejores jornadas de la propia cartera. Se reproducen V5-B y C_media y se compara contra los flujos archivados de V8 ABCD. Crudo y C_media coinciden en estas fechas.

### Las dieciséis políticas

{table(results.iloc[:16],['modelo','ops','neto','peor','DD','win','estres','bruto','spread','comision'])}

### Prueba restringida a los 103 horarios de V5-B

Aplicar la misma predicción a la puerta original permite separar la decisión económica de ampliar el universo. Mismo entrenamiento y contratos. Reconstrucción auxiliar desde las decisiones registradas por LEAN en la unión.

{table(l,['modelo','ops','neto','vsV5','peor','DD','win','estres'])}

### Cómo se forma la diferencia

{table(ch[ch.contraste.isin([s+' vs V5-B' for s in sel if s not in ('V5-B','V8')]+['ABCD vs V8','ABCD vs Crudo'])],['contraste','comunes','delta_comun','nuevas','ganan','neto_nuevas','eliminadas','ganadoras','perdedoras','sacrifica','evita'])}

Comunes se refiere al horario. V8 puede tener una estructura diferente en el mismo horario. Ganadoras y perdedoras corresponden a las eliminadas. En V9 combinada frente a V5-B hay {int(common.nuevas)} nuevas, {int(common.eliminadas)} eliminadas y {int(common.comunes)} comunes.

## Pronóstico económico

Sobre todas las opciones ejecutables de la unión con salida exacta a 60 minutos, incluso las que cada regla rechazó. MAE y RMSE miden el error absoluto medio y el error cuadrático medio en su raíz, en USD por estructura. Sesgo es previsión menos resultado. Acierto compara el signo neto previsto con el realizado, con el cero clasificado como no positivo. Los totales previstos no son saldos y no incluyen el filtro de cada política.

{table(det[det.muestra=='Union'],['modelo','n','MAE','RMSE','sesgo','acierto','previsto','real','positivas','neto_positivas'])}

Cobertura de los ajustes en {len(ev)} casos con salida exacta: {bits}. En B_activo el error bid_MAE compara precio previsto y bid conjunto observado en dólares. Para el modelo estructural es el bid implícito calculado sumando ask de selección y comisiones al EV. El beneficio realizado usa el ask real del minuto siguiente. El error monetario de A, C y D tiene sentido como error neto. Esas correcciones no modelan explícitamente un bid.

{table(det[(det.muestra=='B_activo')&det.modelo.isin(['Crudo','B','B_puro'])],['modelo','n','bid_MAE','MAE','sesgo','acierto'])}

Comparación homogénea de contratos y fechas. V8_comun contiene solo contratos idénticos con predicción V8 ABCD observable y cierre a 60 minutos en ambas. Es una muestra seleccionada por V8. A los rechazos sin predicción disponible no se les asigna un valor.

{table(det[det.muestra.isin(['V5-B','Extras','V8_comun','call','put','strangle'])&det.modelo.isin(['Crudo','V8','ABCD'])],['muestra','modelo','n','MAE','sesgo','acierto','previsto','real'])}

## Robustez

{table(annual[annual.modelo.isin(sel)].pivot(index='year',columns='modelo',values='neto').reset_index(),['year']+sel)}

Intervalos simultáneos aproximados al 95 % de {len(iv)} contrastes mediante el máximo error estandarizado en 50.000 remuestreos de 60 bloques mensuales comunes, último mes parcial. El cambio MAE favorece la nueva política si es negativo. Los cambios monetarios positivos la favorecen. Cada efecto promedia ocho pares sobre la unión. SinDia y sinTres restan los días que más favorecieron a la diferencia. La corrección no cubre la selección histórica entre versiones.

{table(i[i.contraste.isin(look)],['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres'])}

Comparaciones con límite inferior positivo en estrés frente a V5-B: {', '.join(ks.contraste.tolist()) or 'ninguna'}. El análisis de las 227 adicionales y la selección de NVDA ya estaban informados por pruebas anteriores. Todo resultado es retrospectivo.

## Juez adversarial

{note('JUEZ')}

## Control de ejecución

Carteras independientes con 10.000 USD iniciales, un contrato por pata, prima y comisión de entrada hasta 1.000 USD. Minutos 10:15, 12:15 y 14:15 de Nueva York. Ask del minuto siguiente, venta al bid a partir del minuto 60 desde la señal. Un dólar por contrato y lado. Precios de minuto con tamaño y control de horquilla en la compra. Contabilidad simulada en LEAN, cero órdenes nativas. No se garantiza prioridad, sincronía real de las patas, ausencia de impacto o reproducción en broker.

De {counts['origin']} orígenes, {counts['sin_origen_por_diferencia']} quedaron sin origen utilizable por diferencia de contadores (sin desglose de falta de cadena o cotización), {counts.get('reject1',0)} no pasaron el control de puntas y {counts.get('reject2',0)} excedieron el presupuesto. Se valoraron {counts['priced']} estructuras incluyendo oportunidades fuera de la unión. Quedaron {counts['labels']} etiquetas ejecutables de 60 minutos para los ajustes posteriores. No entraron {counts.get('no_entry',0)} por cotización o presupuesto, {counts.get('missing_bid',0)} ejemplos de aprendizaje sin bid exacto y {counts.get('late',0)} cierres diferidos en la unión. De {len(records)} candidatos de la unión en t, {len(failures)} no se pudieron comprar. No se imputan resultados a esos casos. Caja mínima de las carteras {results.minimo.min():.2f} USD.

- Huella de predicción V5-B {rt['predMS']}
- Protocolo SHA-256 {id9['protocol']}
- Código principal SHA-256 {id9['sha256']}
- Traza de la simulación SHA-256 {sig}

Reproducción local desde la carpeta superior con numpy, pandas, la carpeta anterior V8 y los archivos de QC guardados. Ejecutar `python -B -X utf8 informe.py {tag}`, `python -B -X utf8 grafico.py` y `python -B -X utf8 verificar.py`.

[Comparación](comparacion.csv) · [Predicción](prediccion.csv) · [Cinta](cinta.csv) · [Ejecuciones simuladas](operaciones.csv) · [Pares con V8](pareadasV8.csv) · [Entrenamiento](entrenamiento.csv) · [Fallos de entrada](no_ejecutadas.csv) · [Intervalos](intervalos.csv) · [Conciliación](conciliacion.csv)
"""
(R/'INFORME.md').write_text(report,encoding='utf8')
print('Informe',len(report))

