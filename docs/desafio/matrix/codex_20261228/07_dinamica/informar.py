from atribuir import *

def money(v):
    if pd.isna(v):return '—'
    return f'{v:+.2f}'.replace('.',',').replace('-','−') if abs(v)>.00001 else '0,00'

def table(cols,rows):
    return '\n'.join(['| '+' | '.join(map(str,r))+' |' for r in [cols,['---']*len(cols)]+rows])
def link(m,txt):
    return f"[{txt}](https://www.quantconnect.com/project/{m['projectId']}/{m['backtestId']})"
def loadcsv(name):return pd.read_csv(root/(name+'.csv'))
names=dict(V3='V3',V3B='V3 + valoración',CASH='Efectivo',E='Solo exposición E',BASE='Selección dinámica',MEM='Dinámica + rechazadas',SUB='Una acción',ATM='0DTE ATM',ITM='0DTE ITM',SEM='Semanal ATM',DEB='Vertical débito',CRE='Vertical crédito')
def run():
    by=atribuir()
    s=loadcsv('economia').set_index('metodo')
    verdict=read(root/'veredicto.json')
    ci=loadcsv('intervalos')
    ids=loadcsv('corridas')
    st=loadcsv('errores').set_index(['metodo','anio'])
    sel=loadcsv('sesiones')
    stats=loadcsv('conciliacion')
    assert len(ids)==8 and ids.backtestId.nunique()==8 and not ids.residuo.any()
    assert np.isclose(stats.diferencia.abs().sum(),0)
    assert (stats.groupby('metodo').verificados.sum()==verdict['alternativas_verificadas']).all()
    assert np.allclose(s.neto,s.medio-s.cruce-s.fee)
    assert np.allclose(s.neto,s['2022']+s['2023'])
    for (a,b),c in by.groupby(['metodo','contra']):
        assert np.isclose(c.delta.sum(),s.loc[a,'neto']-s.loc[b,'neto'])
    assert np.allclose(s.loc[['V3','V3B','BASE','MEM'],'neto'],[-12,71,93.14,-64.48])
    assert np.allclose(s.loc[['V3','V3B','BASE','MEM'],'peor'],[-97,-62,-97,-97])
    assert np.allclose(s.loc[['V3','V3B','BASE','MEM'],'tension'],[-93,8.5,-27.40,-126.13])
    x=s.loc['BASE'];y=s.loc['MEM']
    train=loadcsv('entrenamiento')
    m=ci.query('contra=="BASE"').iloc[0]
    def econ(seq):
        return table(['Método','N','Ganadas','2022','2023','Neto','Peor','Estrés','Sin la mejor'],[[names.get(k,k),int(s.loc[k,'n']),int(s.loc[k,'gana'])]+[money(s.loc[k,c]) for c in ['2022','2023','neto','peor','tension','sin_mejor']] for k in seq])
    def verdict_str(k):return 'cumple' if verdict[k] else 'no cumple'
    report=f"""# Matrix · elección del instrumento y aprendizaje de las alternativas descartadas

**Resultado histórico 2022–2023 en USD por cuenta de 10.000.** Selección dinámica {money(x.neto)}, con rechazadas {money(y.neto)}. Frente a V3 + valoración las diferencias son {money(x.vsV3B)} y {money(y.vsV3B)}. El efectivo tiene rendimiento cero por hipótesis. Peor pérdida significa el neto mínimo de una operación completa. El estrés duplica la comisión y añade otra media horquilla por ejecución. No es una nueva simulación del libro de órdenes.

{econ(['V3','V3B','BASE','MEM','CASH','E'])}

Bajo la regla económica escrita en [el protocolo](../PROTOCOLO.md), BASE {verdict_str('BASE')} y MEM {verdict_str('MEM')}. Se exige rentabilidad superior a las tres referencias en cada año y escenario, al menos 12 operaciones y ganancia al quitar la mejor operación. El aprendizaje adicional {verdict_str('aprendizaje')} el criterio de predicción y mejora económica conjunta.

### Lectura económica

* BASE ganó 22,14 USD más que V3 + valoración pero su peor operación perdió 35 USD más. De las cuatro fechas compartidas, tres tuvieron el mismo contrato y la sustitución restante añadió 3 USD. Operar 15 fechas adicionales aportó 71,14 USD y omitir otras cuatro restó 52 USD. El cambio de fechas explica 19,14 USD de la diferencia.
* Sin los 153 USD de META del 2 de febrero de 2023, BASE pierde 59,86 USD. La combinación de +234,14 USD en 2023 y −141 USD en 2022 no prueba estabilidad. Bajo estrés V3 + valoración conserva 8,50 USD y BASE pierde 27,40 USD.
* Frente a BASE, MEM evitó siete operaciones que en conjunto perdían 118 USD. Dos entradas añadidas restaron 97,24 USD y cuatro sustituciones restaron 178,38 USD. En QQQ el 26 de mayo y el 24 y 29 de agosto de 2023, se pasó de tres opciones semanales con +216 USD a tres operaciones de una acción con −1,92 USD. Una unidad de cada instrumento representa exposiciones distintas. Esto identifica la contribución observada, sin aislar causalmente el efecto del apalancamiento.
* MEM ya perdía 2,83 USD al punto medio antes de comisiones y horquillas. Frente a BASE ahorra 58,89 USD en costes, pero pierde 216,51 USD en el resultado previo a costes. No hay base aquí para usar el aprendizaje de descartadas en la selección operativa ni ampliar el tamaño.

## Qué se comparó

501 sesiones, 63 señales elegidas previamente por el método H123M y 54 que pasan el mismo control de exposición E. El término «ganadores» del protocolo significa primeros del ranking de señales, incluidas operaciones perdedoras. La cinta ya se había estudiado. Esto mide el efecto histórico condicionado a esas señales. No estima una probabilidad de éxito futuro.

Máximo una posición y una unidad a la vez. Selección a las 10:31 ET y revalidación a las 10:32. Se controla la prima original y el coste o riesgo contractual de la alternativa. El tope de la clase semanal ausente en 2022T4 se arrastra del trimestre anterior. Las exposiciones nominales y el apalancamiento difieren. Para SUB bajista se supone préstamo sin coste y el nocional no constituye una pérdida máxima. Excluyendo esos cortos, BASE deja {money(s.loc['BASE_sin_corto','neto'])} y MEM {money(s.loc['MEM_sin_corto','neto'])}. La salida común es la barra posterior al desplazamiento favorable H3 del subyacente, o desde las 11:32. Compras al ask, ventas al bid del minuto, un dólar por pata y extremo. El simulador no garantiza profundidad ni ejecución real de una combinación.

V3 se contrasta con {link(read('referencia/V3.id.json'),'la ejecución original')}. V3 + valoración corresponde a las ocho operaciones de V3 que pasan también {link(read('referencia/VAL.id.json'),'el filtro de valoración')}. Es la intersección de resultados previos, sin otra corrida independiente. BASE y MEM parten de E, con libertad para elegir efectivo. No están restringidos a las ocho fechas de esa intersección.

## De dónde sale la diferencia

En una fecha común se compara el contrato completo. Una fecha omitida aporta el negativo del resultado que habría tenido la referencia. Los cambios se pueden seguir en [cambios.csv](cambios.csv).

{table(['Selector','Contra','Tipo','N','Neto selector','Neto referencia','Diferencia'],[[r.metodo,r.contra,r.tipo,r.n,money(r.actual),money(r.previa),money(r.delta)] for r in by.itertuples()])}

{table(['Método','Punto medio','Coste de horquilla','Comisiones','Neto','Peor fecha','Subyacente'],[[names[k],money(r.medio),money(-r.cruce),money(-r.fee),money(r.neto),r.peor_dia,str(r.peor_ticker).replace('FB','META')] for k,r in s.loc[['V3','V3B','BASE','MEM']].iterrows()])}

## Qué aprendió el modelo

Entrenamiento inicial común con {int(train.semilla.iloc[0])} observaciones de 2021. Ajustes trimestrales, sin resultados del trimestre en curso. BASE añade solo sus propias decisiones operadas. MEM registra también {int(stats.loc[stats.metodo=='MEM','rechazadas'].sum())} resultados alternativos sin contabilizarlos como ganancias. Al último ajuste habían entrado {int(train[train.metodo=='MEM'].nuevas.iloc[-1])} observaciones adicionales en MEM, incluidas las elegidas. Se pondera cada sesión por igual. En total hay {verdict['alternativas_verificadas']} alternativas observables repartidas entre 54 fechas y {verdict['cambios']} cambios de decisión efectiva.

{table(['Año','Fechas','Alternativas','Error cuadrático BASE','Error MEM','Brier BASE','Brier MEM'],[[yr,int(st.loc[('BASE',yr),'dias']),int(st.loc[('BASE',yr),'n'])]+[f'{st.loc[(k,yr),c]:.7f}' for c in ['mse','brier'] for k in ['BASE','MEM']] for yr in [2022,2023]])}

Menor es mejor. El error corresponde a retorno neto sobre capital unitario y el Brier a pérdida de al menos el 50 % de ese capital. Diferencia MEM menos BASE de {money(m.delta)} USD, intervalo descriptivo del 95 % de {money(m.li)} a {money(m.ls)}. Son 10.000 remuestreos pareados de los 24 meses completos, con meses en cero. Los desenlaces dentro de un día están correlacionados.

{table(['Método','Contra','Diferencia','Límite inferior','Límite superior'],[[r.metodo,r.contra,money(r.delta),money(r.li),money(r.ls)] for r in ci.itertuples()])}

## Controles por instrumento

Corridas independientes de comprobación. No se suman ni se elige retrospectivamente al ganador. En tres fechas el contrato ATM coincidió con el ITM y el selector lo consideró una sola vez. Las 46 simulaciones sobre una acción dejaron 1,04 USD tras la horquilla y antes de 92 USD en comisiones. El supuesto de una unidad por instrumento limita la interpretación de la comparación.

{econ(ARMS[2:])}

## Trazabilidad QC LEAN

{table(['Prueba','Proyecto','Backtest','Órdenes','Unidades finales'],[[r.brazo,r.projectId,link(r._asdict(),r.backtestId),r.ordenes,r.residuo] for r in ids.itertuples()])}

Las {int(ids.ordenes.sum())} órdenes simuladas se reconstruyeron por pata, fecha, cantidad, cotización y comisión. Cero posiciones finales, sin imputar salidas. Ver [conciliación](conciliacion.csv), [operaciones](operaciones.csv), [resumen por instrumento](por_instrumento.csv), [series mensuales](mensual.csv) e [identificadores y hashes](corridas.csv).
"""
    (root/'INFORME.md').write_text(report,encoding='utf8')
if __name__=='__main__':run()


