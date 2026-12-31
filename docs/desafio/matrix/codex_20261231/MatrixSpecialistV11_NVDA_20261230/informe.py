from auditar import *
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])

def selected(d,keys):
    return d[d.modelo.isin(keys)]
keys=['V5-B','V10-C','F-ABCD','T-ABCD','F-16','F-90','T-16','T-90']
focus=keys+[x+'-'+k for x in 'FT' for k in ['A','B','C','D']]
con=['F-ABCD vs V5-B','F-ABCD vs V10-C','T-ABCD vs V10-C','T-ABCD vs V5-B','F-ABCD vs Cash','T-ABCD vs Cash','F-ABCD vs F-16','F-ABCD vs F-90','T-ABCD vs T-16','T-ABCD vs T-90']
econ=intervals[intervals.contraste.isin(con)]
marg=intervals[intervals.contraste.str.contains(' efecto ')]
piv=intervals[intervals.metrica=='acierto pp']
note=lambda name:read(name+'.md') if Path(name+'.md').exists() else ''
ref=js(prev/'V10.id.json')
cases=[]
for start in (0,18):
    y=arms[start+15]
    change=y.neto-arms[start].neto
    z=y.assign(base=names[start],original=arms[start].neto,delta=change).join(tape[['A','B','C','D']])
    cases.append(z[z.objetivo!=60].reset_index())
ch=out(pd.concat(cases),'cambios_ABCD')
examples=ch[ch.base=='V5-B'].sort_values('delta')
show=pd.concat([examples.head(4),examples.tail(4)]).drop_duplicates()
out(tr.assign(ops=1).groupby(['modelo','objetivo','tipo'],as_index=False)[['ops','neto','estres']].sum(),'tipos_horizonte')
annual=pd.read_csv(R/'anual.csv')
yr=selected(annual,['V5-B','V10-C','F-ABCD','T-ABCD']).pivot(index='year',columns='modelo',values='neto').reset_index()
yr['delta_F']=yr['F-ABCD']-yr['V5-B']
yr['delta_T']=yr['T-ABCD']-yr['V10-C']
out(yr,'comparacion_anual')
risk=[]
for j,row in results.iterrows():
    u=arms[j]
    x=np.r_[10000,10000+u.neto.cumsum().to_numpy()]
    dd=1-x/np.maximum.accumulate(x)
    trough=dd.argmax()
    peak=x[:trough+1].argmax()
    low=u.neto.idxmin()
    risk.append(dict(modelo=row.modelo,peor_id=low,peor=u.neto.min(),estructura=u.loc[low,'tipo'],strike=u.loc[low,'K'],DD=row.DD,maximo=x[peak],minimo=x[trough],desde=int(u.index[peak-1]) if peak else 0,hasta=int(u.index[trough-1]) if trough else 0,tiempo_medio=u.salida.mean()-1))
risk=out(risk,'riesgo')
doc=f"""# Matrix Specialist V11 · Opciones de NVDA

30 de diciembre de 2026 · Prueba histórica de salidas sobre dos selecciones congeladas · 1 de enero de 2022 a 28 de diciembre de 2026. Neto acumulado en USD por cartera de 10.000. Efectivo sin remuneración, resultado cero.

{note('LECTURA')}

## Comparación principal y controles

{table(selected(results,keys),['modelo','ops','neto','vsV5','vsV10','peor','DD','win','estres','sinDia','sinTres'])}

F usa las entradas de V5-B y T las de V10-C. Ambas bases salen a los 60 minutos desde la señal. Las letras después del guion indican qué reglas de V11 se activan. Los controles 16 y 90 usan una hora fija desde la señal, con +60 si +90 no cabe en la sesión. DD mide el drawdown porcentual entre cierres, win el porcentaje de operaciones estrictamente positivas. Las dos últimas columnas excluyen el mejor día o los tres mejores días de cada cuenta. Los conjuntos se solapan, por lo que no deben sumarse.

[Gráfico interactivo](NVDA_V11.html) · [Tabla general](comparacion.csv) · [Operaciones](operaciones.csv) · [Meses](mensual.csv) · [Años](anual.csv) · [Tipos](tipos.csv)

### Evolución por año y riesgo

{table(yr,['year','V5-B','F-ABCD','delta_F','V10-C','T-ABCD','delta_T'])}

{table(selected(risk,keys),['modelo','peor_id','estructura','strike','peor','DD','maximo','minimo','tiempo_medio'])}

Los identificadores unen fecha en formato AAAAMMDD y minuto de origen de tres cifras. Máximo y mínimo son los saldos de la mayor caída relativa. Tiempo medio en minutos desde la compra. [Riesgo de las 36 carteras](riesgo.csv)

## Decisión del comité

{note('JUEZ')}

[Debate y fallo previo](../COMITE.md) · [Reglas congeladas](../PROTOCOLO.md) · [Revisión del código](../REVISION.md) · [Fuentes](../FUENTES.md)

## Lógica evaluada

- A exige pérdidas liquidables al bid en los minutos 5, 10 y 15, cada vez más grandes.
- B exige ausencia de avance en el sentido de la call o put a los 15 minutos. Para el strangle, movimiento absoluto inferior a la mitad de la mediana pronosticada a una hora.
- C exige que bajen tanto la volatilidad realizada de 15 minutos como la implícita de la pareja de opciones al precio de origen. Es distinta de la C de V10 que selecciona entradas.
- D solo actúa si se sigue dentro. Extiende cuando el neto del minuto 59 supera la mediana del tramo 45–59, esta supera la mediana del tramo 30–44 y ambas medianas son positivas.

A, B y C se deciden en +15. Basta una activa para liquidar desde +16. Si no, D puede prolongar hasta +90. Ante información incompleta se inhabilita solo la regla afectada. No se reabre la operación.

## Qué gana o sacrifica cada regla

{table(selected(attr,focus),['modelo','cambios','mejora','empeora','recupera','sacrifica','delta_perdedoras','delta_ganadoras','delta','delta_x2'])}

Se compara operación a operación con +60. Recupera significa que un neto no positivo pasó a ser positivo. Sacrifica significa el caso inverso. El cambio sobre pérdidas y ganancias incluye también alteraciones del importe sin cambio de signo. Los empates iniciales se registran aparte en [atribución](atribucion.csv).

{table(sub[(sub.modelo.isin(['F-ABCD','T-ABCD']))],['modelo','minuto','ops','neto','original','delta','estres','ganadoras','peor'])}

[Desglose por horizonte](horizontes.csv) · [Instrumento y horizonte](tipos_horizonte.csv)

### Casos de mayor impacto sobre V5-B

{table(show,['fecha','minuto','tipo','K','objetivo','original','neto','delta','A','B','C','D'],0)}

El minuto de origen se expresa desde medianoche de Nueva York. La D contrafactual se sigue observando aunque la cartera ya haya salido. Solo las operaciones que seguían abiertas podían usarla. [Todos los cambios de ABCD](cambios_ABCD.csv)

## Capacidad predictiva

El pronóstico del subyacente es idéntico al de V10, comprobado por firma. Acierto direccional de 51,80 % y error de magnitud de 37,769 pb en 3.730 observaciones según la referencia archivada. V11 pronostica la conveniencia de cambiar la hora de salida.

{table(pred,['base','factor','n','cubiertos','propuestas','buenas','precision','frecuencia','acierto','mantener','delta_pp','delta_neto'])}

Precisión es la fracción de cambios recomendados que mejoraron el neto. Frecuencia es el porcentaje entre todos los cubiertos donde habría convenido cambiar. Acierto considera tanto cambiar como mantener. Se contrasta con mantener siempre a +60. Un empate no es mejora. En ABC se exige cobertura completa de los tres para esta métrica. En la cuenta se usan todas las reglas disponibles. D tras ABC mide únicamente posiciones supervivientes. [Detalle predictivo](prediccion.csv)

{table(piv,['contraste','metrica','cambio','inf95','sup95'])}

## Incertidumbre y criterio de promoción

{table(econ,['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres','meses_gana','meses_pierde'])}

En esta tabla los mejores días son los del diferencial. Cada efecto marginal promedia los ocho pares de carteras que solo difieren por el filtro señalado.

{table(marg,['contraste','metrica','cambio','inf95','sup95','sinDia'])}

Se hicieron 50.000 remuestreos comunes de 60 bloques mensuales con reposición, diciembre de 2026 parcial. Semilla 301231. Intervalos simultáneos aproximados al 95 % sobre {len(iv)} contrastes mediante máximo estandarizado, crítico {crit:.3f}. No corrigen la exploración de versiones previas ni conservan toda la dependencia entre meses. Se exige incremento estresado con límite inferior positivo, persistencia sin mejor día diferencial y riesgo sin empeorar frente a ambas bases. Pasan {int(gate.groupby('modelo').cumple.all().sum())} de 34 alternativas y controles. Cualquier selección futura requiere una muestra inédita.

[Puerta económica](puerta.csv) · [Intervalos](intervalos.csv) · [Diferencias](diferencias.csv)

## Todas las carteras

{table(results,['modelo','ops','neto','vsV5','vsV10','peor','DD','win','estres','antes','extiende','retrasos'])}

## Trazabilidad

[QC V11 corregida](https://www.quantconnect.com/project/{rid['projectId']}/{rid['backtestId']}) · [QC V10](https://www.quantconnect.com/project/{ref['projectId']}/{ref['backtestId']}) · [Primer envío fallido excluido](https://www.quantconnect.com/project/41938384/3d18b64012452fe531d0390ad0cf37ee)

El primer envío intentó leer un snapshot fuera del minuto de entrada durante el calentamiento. Se corrigió la indentación de la llamada de inicio de seguimiento y se añadió una prueba. Se conservaron los criterios de decisión y los datos. El entrenamiento empieza en enero de 2020. Las decisiones se evalúan en 2022–2026.

LEAN calcula 36 carteras internas en la misma corrida. El informe nativo registra cero órdenes. Se simula un contrato por pata, máximo de 1.000 USD con comisión, una posición a la vez. Ask de +1 y bid conjunto del minuto objetivo o primera punta admisible posterior, sin imputar valores. Un dólar de comisión por lado y contrato. Estrés duplica horquillas y comisiones a operaciones fijas. Sin modelar impacto, prioridad de órdenes ni garantía de ejecución conjunta.

Se conciliaron las 103 entradas de V5-B y las 101 de V10-C, incluyendo precio, tipo de contrato, vencimiento, hora de salida, costes y neto. {int(tape.salida90.notna().sum())} comparaciones con horizonte de 90 minutos. {int(sum((tape['salida'+str(t)]>t).sum() for t in [16,60,90]))} salidas contrafactuales retrasadas entre los tres horizontes. Las últimas observaciones son previas al cierre y las cuentas se reconstruyen sin solapamiento. [Cinta de decisiones](cinta.csv) · [Conciliación](conciliacion.csv) · [Embudo original](embudo.csv)

- Protocolo SHA256 `{rid['protocol']}`
- Algoritmo SHA256 `{rid['sha256']}`
- Datos SHA256 `{sig}`
- Firma de predicciones `{rt['predMS']}`

Para reconstruir con la carpeta hermana de V10 disponible, ejecutar desde V11 `python -B -X utf8 informe.py`, `python -B grafico.py`, `node verificar.js` y `python -B verificar.py`. No requiere otro backtest.
"""
(R/'INFORME.md').write_text(doc,encoding='utf8')

