from auditar18 import *
def load(f):return pd.read_csv(D/(f+'.csv'))
def table(x,labs):
    def fmt(v):
        if isinstance(v,str):return v
        if pd.isna(v):return '—'
        return ('%.2f'%v).rstrip('0').rstrip('.').replace('.',',').replace('-','−')
    return '\n'.join(['| '+' | '.join(labs.values())+' |','|'+'|'.join(['---']+['---:']*(len(labs)-1))+'|']+['| '+' | '.join(fmt(t[k]) for k in labs)+' |' for _,t in x.iterrows()])
def make():
    q,rt=check()
    r,mar,ci,op,ideas,pairs,annual,attr=[load(x) for x in ['resumen','marginal','intervalos','operaciones','oportunidades','pares','anual','atribucion']]
    text=[]
    add=text.append
    add('# Matrix V18 · Tendencia, estructura, mercado y segunda posición')
    add(f"[Resultado en QC](https://www.quantconnect.com/project/{q['projectId']}/{q['backtestId']}) · [Fallo y conclusiones](../DICTAMEN.md) · [Comité](../COMITE.md) · [Protocolo previo](../PROTOCOLO.md)")
    add('Una simulación de opciones 0DTE en LEAN. La muestra de evaluación incluye 1.251 sesiones desde enero de 2022 hasta el 28/12/2026 y 1.174 señales candidatas. V14-E constituye la referencia previa al veto. V17 cancela una call de entrada directa si el cierre de las 10:31 ET fue inferior al de las 10:28. Las cuatro ideas se aplican sobre V17. Las 15 configuraciones son alternativas, no sumas de carteras.')
    add('1. **H1, tendencia.** Volver a comprar una call cancelada solo si abrió por encima del cierre previo, avanzó desde la apertura y la pendiente de los 20 cierres previos fue positiva.\n2. **H2, estructura.** Vetar si los retornos de los 240 minutos regulares terminados a las 10:16 y los siguientes 15 minutos contradicen la dirección. Se excluye el salto nocturno. Es una adaptación, no una copia del módulo ETF de HIVE.\n3. **H3, mercado.** Vetar si SPY y al menos 6 sectores de 11 se oponen al lado desde la apertura, con todos los datos presentes.\n4. **H4, riesgo compartido.** Conservar el primer clasificado e incluir el segundo del ranking suplementario solo si ambos cumplen las reglas en el mismo minuto y sus primas juntas respetan el límite de la señal. No hay sustitución. Se comprueba tanto en directas de las 10:32 como en rescates de las 10:38.')
    add('USD sobre 10.000 iniciales por cuenta, acumulados en todo el periodo. Entrada al ask y salida al bid. Un dólar por contrato y lado. Estrés añade otro dólar y media horquilla por lado. Efectivo sin remuneración. Salida al primer bid válido después de alcanzar el umbral de movimiento favorable o desde 11:32. Sin NVDA, sus días de titular quedan vacíos. Si era segundo, se excluye solo ese contrato. Los ETF conservan exposición indirecta.')
    add('Peor es el resultado neto mínimo por contrato. Día mide el peor resultado sumando contratos simultáneos. DD mide la caída máxima desde pico según cierres diarios, con capital inicial incluido. G14 y G17 cuentan ganadoras de cada referencia que dejaron de ejecutarse aunque otra ganara el mismo día. En V14-E respecto a V17 se puede recuperar una ganadora, sin sacrificar ninguna de V17.')
    for u in U:
        add('## '+u.capitalize()+' NVDA')
        x=r[r.uni==u].copy()
        x.loc[x.maskid==-1,'vs17']=int(x[x.maskid==-1].neto.iloc[0]-x[x.maskid==0].neto.iloc[0])
        x.loc[x.maskid==-1,'sacr17']=0
        add(table(x,dict(metodo='Variante',n='Op.',neto='Neto',vs14='Δ14',vs17='Δ17',estres='Estrés',peor='Peor',peor_dia='Día',dd='DD',dd_pct='DD %',sacr14='G14',sacr17='G17')))
        add('### Aporte de cada regla')
        m=mar[mar.uni==u]
        summary=[]
        for nm,g in m.groupby('regla'):
            summary.append(dict(h=nm,win=(g.delta>0).sum(),flat=(g.delta==0).sum(),loss=(g.delta<0).sum(),low=g.delta.min(),high=g.delta.max(),stress=(g.delta_estres>0).sum(),remain=(g.sin_mejor>0).sum()))
        add('Cada regla se añade por separado a los ocho subconjuntos de las otras tres. Los contrastes se solapan. Una cuenta de ocho resultados favorables no equivaldría a ocho réplicas independientes.')
        add(table(pd.DataFrame(summary),dict(h='Regla',win='Mejora',flat='Igual',loss='Empeora',low='Δ mín.',high='Δ máx.',stress='Mejora bajo estrés',remain='Mejora sin mejor día')))
        add('### Riesgo y utilización del límite')
        add(table(x[x.maskid.isin([-1,0,8,15])],dict(metodo='Método',dias='Días',adicionales='Pares',neto_segundas='Neto segundas',perdidas_dobles='Dos pérdidas',prima_max='Máx. prima/día',prima_total='Primas acumuladas',minutos='Minutos × contratos',comisiones='Comisiones')))
        for mask in [8,15]:
            pg=pairs[(pairs.uni==u)&(pairs.maskid==mask)]
            pgok=pg[pg.razon=='ok']
            same=pgok[pgok.mismo_sentido==1]
            add(f"{name(mask)} · {len(pg)} titulares. Sin segundo en el ranking para {sum(pg.razon=='sin_ranking')}. Superan los filtros y coinciden en hora {sum(pg.razon.isin(['ok','cap']))} pares antes del límite de gasto. Descarta por prima {sum(pg.razon=='cap')}. Admite {len(pgok)} pares, {len(same)} con igual sentido, {len(pgok)-len(same)} con sentido opuesto. El sentido no mide la exposición a un mismo sector.")
        add('### Neto incremental frente a V17')
        z=ci[(ci.uni==u)&ci.maskid.isin([1,2,4,8,15])]
        add(table(z,dict(metodo='Método',variable='Coste',total='Δ',sin_mejor='Sin mejor día',meses_cambio='Meses con Δ',ic025='Inf. 95 %',ic975='Sup. 95 %',sim_inf='Inf. simultáneo',sim_sup='Sup. simultáneo')))
        add('### Desglose anual')
        tmp=annual[(annual.uni==u)&annual.maskid.isin([-1,0,1,2,4,8,15])].pivot(index='metodo',columns='year',values='neto').reset_index()
        add(table(tmp,{k:str(k) for k in tmp.columns}))
    add('## Control de calidad')
    prim=ideas[(ideas.rankid==1)&(ideas.estado=='ok')]
    add(f"Coinciden las 288 candidatas originales y registros de entrada y salida con V17. En las {len(prim)} compras de V14-E, {sum(prim.r4==9)} no tuvieron historia completa para H2 y {sum(prim.spy==9)} quedaron sin dato completo de mercado en H3. En esos casos se conservó la decisión previa. Se registraron {sum(ideas.rankid==2)} candidatos a segundo puesto. Cada huella de la traza se verificó contra la estadística publicada por QC cuando estuvo disponible, o mediante descarga doble y longitud.")
    add(f"QC ejecutó la combinación H1+H2+H3+H4 con NVDA en el libro nativo de LEAN. Se conciliaron sus {q['statistics']['Total Orders']} órdenes simuladas, símbolos, vencimientos, strikes, cantidades, horas, precios y comisiones. Saldo final {rt['Equity']}, comisiones {rt['Fees']}. Sin posiciones ni órdenes pendientes al terminar. Las restantes 33 carteras se calcularon en paralelo dentro del mismo backtest. La reconstrucción independiente comprobó para las 34 carteras cantidad de operaciones, neto y peor operación. La ejecución al precio del mismo minuto no prueba que el precio dure hasta la recepción de una orden real.")
    add('Se remuestrearon juntos 60 meses con meses en cero y último mes parcial, 50.000 veces, semilla 172912. Los intervalos simultáneos usan el percentil 95 del máximo absoluto estandarizado de desviaciones del remuestreo entre los 15 subconjuntos, dos universos y dos medidas de coste frente a V17. Se omiten límites simultáneos cuando no hay dispersión. No corrigen las decisiones de investigación previas a esta versión. Son datos ya examinados. El contraste principal es la combinación completa frente a V17. No elegir el máximo retrospectivo como validación.')
    add('[Resumen](resumen.csv) · [Atribución](atribucion.csv) · [Marginales](marginal.csv) · [Intervalos](intervalos.csv) · [Operaciones](operaciones.csv) · [Días con señal](diario.csv) · [Años](anual.csv) · [Pares](pares.csv) · [Candidatas](oportunidades.csv) · [Algoritmo](../V18.py) · [Reglas](../mf_signals_v18.py) · [Control](../auditar18.py) · [Identificadores](../V18.id.json)')
    (D/'INFORME.md').write_text('\n\n'.join(text)+'\n',encoding='utf8')
if __name__=='__main__':make()

