from auditar import *
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])

def selected(d,keys):
    return d[d.modelo.isin(keys)]
keys=['V5-B','V10-C','F-Base','T-Base','F-ABCD','T-ABCD','F-Directo','T-Directo','F-Directo4','T-Directo4']
focus=keys+[x+'-'+k for x in 'FT' for k in ['A','B','C','D']]
con=['F-ABCD vs V5-B','F-ABCD vs V10-C','T-ABCD vs V10-C','T-ABCD vs V5-B','F-ABCD vs Cash','T-ABCD vs Cash','F-ABCD vs F-Base','F-ABCD vs F-Directo4','T-ABCD vs T-Base','T-ABCD vs T-Directo4']
econ=intervals[intervals.contraste.isin(con)&intervals.metrica.isin(['neto','estres'])]
marg=intervals[intervals.contraste.str.contains(' efecto ')]
piv=intervals[intervals.contraste.isin(con)&~intervals.metrica.isin(['neto','estres'])]
note=lambda name:read(name+'.md') if Path(name+'.md').exists() else ''
ref=js(prev/'V11R.id.json')
cases=[]
for start in [0,21]:
    y=arms[start+15]
    change=y.neto-arms[start+19].neto
    z=y.assign(base=names[start+19],original=arms[start+19].neto,delta=change).join(tape[['p15_16','p15_60','p15_90','neto16','neto60','neto90']])
    cases.append(z.reset_index())
ch=out(pd.concat(cases),'pareado_ABCD')
examples=ch[(ch.base=='V5-B')&(ch.objetivo!=60)].sort_values('delta')
show=pd.concat([examples.head(4),examples.tail(4)]).drop_duplicates()
annual=pd.read_csv(R/'anual.csv')
yr=selected(annual,['V5-B','V10-C','F-ABCD','T-ABCD']).pivot(index='year',columns='modelo',values='neto').reset_index()
yr['delta_F']=yr['F-ABCD']-yr['V5-B']
yr['delta_T']=yr['T-ABCD']-yr['V10-C']
out(yr,'comparacion_anual')
risk=[]
for j,row in results.iterrows():
    u=arms[j]
    u=u[u.objetivo>0]
    x=np.r_[10000,10000+u.neto.cumsum().to_numpy()]
    dd=1-x/np.maximum.accumulate(x)
    trough=dd.argmax();peak=x[:trough+1].argmax();low=u.neto.idxmin()
    risk.append(dict(modelo=row.modelo,peor_id=low,peor=u.neto.min(),estructura=u.loc[low,'tipo'],strike=u.loc[low,'K'],DD=row.DD,maximo=x[peak],minimo=x[trough],desde=int(u.index[peak-1]) if peak else 0,hasta=int(u.index[trough-1]) if trough else 0,tiempo_medio=u.salida.mean()-1))
risk=out(risk,'riesgo')
doc=f"""# Matrix Specialist V12 · Elección previa de horizonte y efectivo en NVDA

30 de diciembre de 2026. Backtest en QuantConnect entre enero de 2022 y el 28 de diciembre de 2026. Cada cartera empieza con 10.000 USD y el efectivo se considera sin remuneración.

{note('LECTURA')}

## Comparación económica

{table(selected(results,focus),['modelo','ops','neto','vsV5','vsV10','peor','DD','win','estres'])}

F usa las oportunidades de V5-B y T las de V10-C. Los dos universos se solapan y no se suman. Base es la regresión anclada al valor esperado a 60 minutos, sin A/B/C/D. Directo estima el neto sin ancla y sin A/B/C/D. Directo4 estima el neto con las cuatro familias, sin ancla. El DD es la caída porcentual máxima entre cierres y win el porcentaje de operaciones con neto positivo. Estrés duplica comisiones y coste de cruzar la horquilla, manteniendo las decisiones.

[Gráfico interactivo](NVDA_V12.html) · [Tabla general](comparacion.csv) · [Decisiones](decisiones.csv) · [Operaciones](operaciones.csv) · [Meses](mensual.csv) · [Años](anual.csv) · [Tipos](tipos.csv)

## Comité y reglas

{note('JUEZ')}

[Debate y fallo previo](../COMITE.md) · [Protocolo](../PROTOCOLO.md) · [Revisión técnica](../REVISION.md) · [Fuentes](../FUENTES.md)

- A estima agotamiento mediante retroceso, ineficiencia y cambio del volumen.
- B incorpora frecuencia y contenido de titulares con 15 minutos de retraso. El modo sin B también se usa cuando faltan datos. La actividad en siete días es una aproximación a la cobertura. La comparación puede mezclar cambios de información y muestra de ajuste.
- C mide continuación mediante impulso frente a SMH, persistencia, volumen firmado y aceleración.
- D mide extrínseco, vega, fricción y deterioro temporal específico de cada plazo con precio e IV fijos.

En t se congela la decisión de quedarse en efectivo o salir a los 16, 60 o 90 minutos desde la señal. Se elige el horizonte con neto previsto más alto, siempre que sea positivo. El ancla de 60 minutos sumada por igual a los tres pronósticos se cancela al ordenarlos. La regresión sobre residuos y las características del horizonte pueden cambiar lo aprendido. Cuando las tres matrices de diseño son idénticas, la diferencia frente al directo se concentra en aceptar o rechazar la operación.

## Qué aportan los descartes y el cambio de plazo

{table(selected(attr,focus),['modelo','descarta','ganadoras_excluidas','perdedoras_excluidas','evita','sacrifica','delta_caja','delta_plazo','delta','delta_x2'])}

Se compara contra el cierre en +60 de cada base. La contribución por quedarse en efectivo es la diferencia contra las operaciones descartadas. El efectivo por sí solo rinde cero. La columna de plazo mide el cambio solo en las posiciones compradas. [Atribución](atribucion.csv)

{table(selected(sub,['F-ABCD','T-ABCD']),['modelo','minuto','n','neto','original','delta','estres','ganadoras','peor'])}

Minuto 0 identifica los descartes. [Horizontes](horizontes.csv)

{table(show,['fecha','minuto','tipo','K','objetivo','original','neto','delta'])}

Los minutos de origen se cuentan desde medianoche en Nueva York. [Contrafactuales de ABCD](pareado_ABCD.csv)

## Capacidad predictiva

Se conservó la firma de 3.730 pronósticos de NVDA. El acierto direccional heredado de 51,80 % y el error de magnitud de 37,769 pb no miden el resultado de la opción. La nueva prueba mide el mejor momento de venta entre tres plazos y la decisión de comprar. No estima el minuto exacto del máximo intradiario.

{table(selected(pred,focus),['modelo','n','MAE16','MAE60','MAE90','MAE','plazo','plazo60','accion','accion60','delta_pp','correctas','referencia'])}

Solo se incluyen observaciones con modelo ajustado. MAE es el error absoluto medio en USD. Plazo mide el porcentaje de acierto al anticipar el mejor de tres cierres aunque todos den pérdidas. Acción mide el porcentaje de veces que la decisión elegida produce el mayor neto entre esos plazos y efectivo, admitiendo empates. Plazo60 y accion60 usan la regla fija de compra y cierre en +60. El modelo decide con precisión completa. Para valorar pronósticos se usan importes redondeados al centavo. En descartes se reconstruye el ranking hipotético de plazos con esas cifras. [Pronósticos](pronosticos.csv) · [Métricas](prediccion.csv)

{table(piv,['contraste','metrica','cambio','inf95','sup95'])}

### Aprendizaje y cobertura

Se recalibran los tres modelos cada trimestre con los ocho trimestres anteriores como máximo. La historia incluye candidatos rechazados, sin usar su resultado hasta trimestres posteriores. De {counts['priced']} estructuras valoradas, {counts['no_entry']} no tuvieron compra válida, {counts['incomplete']} carecieron de tres salidas puntuales y {counts['labels']} tuvieron etiquetas completas. Este requisito favorece la liquidez. En V5-B hubo {int(tape.entrenado.sum())} observaciones ajustadas, de las cuales {int(tape.usa_B.sum())} tenían cobertura para B. Durante el arranque sin ajuste se mantiene +60.

{table(selected(stages,keys),['modelo','fase','n','ops','neto','delta','estres','peor'])}

[Arranque y fase ajustada](etapas.csv) · [Entrenamiento trimestral](entrenamiento.csv)

## Años y riesgo

{table(yr,['year','V5-B','F-ABCD','delta_F','V10-C','T-ABCD','delta_T'])}

{table(selected(risk,keys),['modelo','peor_id','estructura','strike','peor','DD','maximo','minimo','tiempo_medio'])}

Los identificadores unen fecha en formato AAAAMMDD y minuto de origen de tres cifras. Máximo y mínimo son los saldos de la mayor caída relativa. Tiempo medio en minutos desde la compra. [Riesgo](riesgo.csv)

## Incertidumbre y decisión

{table(econ,['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres','meses_gana','meses_pierde'])}

Los mejores días excluidos corresponden al diferencial. Cada efecto marginal promedia los ocho pares que difieren únicamente en esa familia de variables.

{table(marg,['contraste','metrica','cambio','inf95','sup95','sinDia'])}

50.000 remuestreos comunes de 60 bloques mensuales con reposición, diciembre de 2026 parcial. Semilla 301232. Intervalos simultáneos aproximados al 95 % para {len(iv)} contrastes mediante máximo estandarizado, crítico {crit:.3f}. No corrigen la selección en versiones previas ni preservan toda la dependencia entre meses. Se exige mejora estresada con límite inferior positivo frente a ambas bases, resistencia sin el mejor día y riesgo sin empeorar. Pasan {int(gate.groupby('modelo').cumple.all().sum())} de 40 alternativas y controles. Para atribuir mejora predictiva completa se exige además reducción ajustada de MAE en los tres horizontes frente al control anclado. Se requiere confirmación en datos inéditos.

[Puerta económica](puerta.csv) · [Intervalos](intervalos.csv) · [Diferencias](diferencias.csv)

## Las 42 carteras

{table(results,['modelo','ops','neto','vsV5','vsV10','peor','DD','win','estres','antes','extiende','caja','retrasos'])}

## Trazabilidad

[QC V12](https://www.quantconnect.com/project/{rid['projectId']}/{rid['backtestId']}) · [QC V11R](https://www.quantconnect.com/project/{ref['projectId']}/{ref['backtestId']})

El motor LEAN calcula carteras internas, con cero órdenes nativas. Un contrato por pata, máximo de 1.000 USD incluida comisión y una posición simultánea. Compra al ask de +1 y venta al bid conjunto del minuto objetivo o primera punta válida posterior. Comisión de 1 USD por contrato y lado. Sin modelar impacto, prioridad de ejecución ni garantía de ejecución conjunta. No se enviaron órdenes al broker.

Se conciliaron las 103 oportunidades de V5-B y las 101 de V10-C con V11, incluidos los tres cierres alternativos. [Cinta](cinta.csv) · [Conciliación](conciliacion.csv) · [Embudo](embudo.csv)

- Protocolo SHA256 `{rid['protocol']}`
- Algoritmo SHA256 `{rid['sha256']}`
- Datos SHA256 `{sig}`
- Firma de predicciones `{rt['predMS']}`

Para reproducir desde la carpeta V12 con el archivo hermano V11 disponible, ejecutar `python -B -X utf8 informe.py`, `python -B grafico.py`, `node verificar.js` y `python -B verificar.py`. No requiere otro backtest.
"""
(R/'INFORME.md').write_text(doc,encoding='utf8')

