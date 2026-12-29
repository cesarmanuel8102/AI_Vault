from auditar14 import *
def table(a):
    return '\n'.join('| '+' | '.join(map(str,x))+' |' for x in [a[0],['---']*len(a[0]),*a[1:]])
def usd(x):
    if pd.isna(x):return '—'
    return (f'{x:+,.0f}' if x==int(x) else f'{x:+,.2f}').replace(',',' ').replace('.',',')
def pct(x):return f'{100*x:.1f}%'.replace('.',',') if pd.notna(x) else '—'
def data(k):return pd.read_csv(D/(k+'.csv'))
def url(k):
    m=js(k+'.id.json')
    return f"https://www.quantconnect.com/project/{m['projectId']}/{m['backtestId']}"
def report():
    totals=data('resumen')
    tests=data('contrastes')
    annual=data('anual')
    controls=data('controles')
    qc=js('V14.qc.json')
    rt=qc['runtimeStatistics']
    ok=[n for n in principal if tests[tests.metodo==n].supera.sum()==4]
    lines=[];add=lines.append
    add('# Matrix V14 · rescate de operaciones descartadas por el Scanner')
    add('29 de diciembre de 2026. Comparación exploratoria en LEAN. 749 sesiones de 2024 al 24/12/2026, tras calentamiento previo. Cartera simulada de 10.000 USD, un contrato 0DTE, máximo una entrada al día. Importes en USD acumulados tras costes. La referencia de efectivo sin intereses deja cero. Ninguna conexión a IBKR.')
    add('## Dictamen')
    add(('Cumplen el criterio histórico conjunto '+', '.join(ok)+'.' if ok else 'Ninguna de las cinco pruebas principales supera simultáneamente el criterio económico y de incertidumbre.')+' El filtro S fue identificado en V13 sobre estas mismas fechas. R también se podía cruzar con los datos ya analizados. Ningún resultado constituye validación prospectiva.')
    add('## Dónde aparece y dónde se pierde la mejora')
    add('E conserva las 42 del Scanner y añade 21 operaciones. Hay 10 ganancias por 1.011 USD y 11 pérdidas por 539 USD. De 50 ganadoras originales solo 10 sobreviven en la prueba. Las otras tres seleccionadas que eran ganadoras pasan a pérdida, y se añaden ocho ya perdedoras. Con las 23 confirmaciones, dos contratos no pasan la revalidación, uno a las 10:37 y otro a las 10:38. No se sustituyen ni se les asigna P&L simulado.')
    add('La espera incondicional deja 1.367 USD frente a 1.589 con E. Las 80 compras tardías sin confirmación suman −222 USD. El precio de confirmar también importa. Para las 21 operaciones que se pudieron ejecutar, las compras más caras restan 406 USD y las salidas compensan 193 USD. La cifra anterior de +685 USD para esas mismas entradas es un diagnóstico retrospectivo. A las 10:32 se desconocía qué velas confirmarían después.')
    add('Aporte de E sobre S en 2024, 2025 y 2026 de +269, +160 y +43 USD. En 2026, la cartera E en conjunto deja +54 USD con NVDA y −27 sin NVDA. Con costes agravados deja −72 y −118,50 respectivamente en ese último año. El drawdown por cierres del periodo sube de 301 a 427 USD con NVDA. Sin el mejor rescate la mejora histórica de E aún es +257 USD con NVDA y +88 sin NVDA. En R cae de +329 a −86 al quitar la mejor, y C y M pierden dinero en las entradas añadidas.')
    add('La principal prueba futura sería mantener E sin cambios y medirla en fechas nuevas frente a S y la espera incondicional. El mayor neto aislado de E39 se refiere solo al diagnóstico de latencia. No autoriza cambiar el minuto de compra.')
    add('## Lectura de las pruebas')
    add('V4 conserva su elección a las 10:31 y revalidación a las 10:32 ET. S exige la confirmación técnica de los cierres anteriores del Scanner. Cada variante conserva S y considera exclusivamente las demás operaciones válidas de V4. Sin NVDA retira los días en que V4 la escogió y excluye NVDA de los modelos adicionales. Puede haber exposición indirecta por ETF.')
    add('R exige esperanza neta positiva según V11 relativa. C combina dirección del activo y mercado con una prueba de revalorización del contrato a IV constante. M usa las descartadas históricas más próximas por volatilidad, prima y mercado. E exige continuación y volumen en los cinco minutos posteriores a las 10:32. Una sola letra basta si se prueba sola. Si se combinan, se requieren dos votos. Con dos inmediatos se entra a las 10:32. Si falta uno y se admite E, hay que confirmar y revalidar a las 10:38.')
    add('V14 es RCME. Espera compra a las 10:38 sin exigir E. E39 añade un minuto de latencia. Se mantiene la salida al primer bid desde el minuto siguiente al avance dirigido de una desviación horaria del subyacente, o desde las 11:32, con referencia recalculada en cada compra. Entrada ask y comisión 1 USD por lado. Estrés descuenta otros 2 USD más la mitad de la horquilla de entrada y salida. DD mide descenso acumulado desde máximos por cierres. Acierto significa neto estrictamente positivo.')
    for lab,title in [('all','Con NVDA'),('ex','Sin NVDA')]:
        add('## '+title)
        t=totals[totals.muestra==lab].set_index('metodo')
        s=t.loc['S'];v=t.loc['V4']
        add(f'Las {v.op-s.op:.0f} descartadas incluyen {v.gana-s.gana:.0f} ganadoras y {v.pierde-s.pierde:.0f} perdedoras. Tomarlas todas aporta {usd(v.neto-s.neto)} USD. El Scanner conserva {s.op:.0f} entradas.')
        a=[['Cartera','Op.','Acierto','Neto','Δ S','Δ V4','Peor','DD','Estrés']]
        for n in ['V4','S',*principal,'Espera','E39']+[n for n in names[2:17] if n not in principal]:
            r=t.loc[n]
            a.append([n,int(r.op),pct(r.acierto),usd(r.neto),usd(r.neto-s.neto),usd(r.neto-v.neto),usd(r.peor),usd(r.dd),usd(r.estres)])
        add(table(a))
        add('### Qué se recupera')
        add('Aciertos originales cuenta las ganadoras de V4 seleccionadas. Conservadas exige que terminen positivas también al precio de la nueva entrada. Convertidas contabiliza pérdidas originales que pasan a ganar. Pérdidas añadidas son las que se materializan en cada rescate. La última columna elimina la mejor operación añadida, sin tocar S.')
        a=[['Regla','Añadidas','Aciertos originales','Conservadas','Convertidas','Pérdidas añadidas','Peor extra','Neto extra','Extra estrés','Sin mejor extra']]
        for n in principal:
            r=t.loc[n]
            a.append([n,*[int(r[k]) for k in ['rescates','ganadoras_originales','recuperadas','convertidas','negativas']],*[usd(r[k]) for k in ['peor_extra','neto_extra','extra_estres','sin_mejor_extra']]])
        add(table(a))
        a=[['Neto por año','2024','2025','2026']]
        for n in ['V4','S',*principal]:
            a.append([n,*[usd(u) for u in annual[(annual.muestra==lab)&(annual.metodo==n)].neto]])
        add(table(a))
        tm=data('tiempo');f=tm[(tm.muestra==lab)&(tm.casos=='confirma')].iloc[0]
        add(f'En {int(f.ofertas)} confirmaciones, {int(f.fallan37)} fallan la comprobación inicial y {int(f.fallan38)} la siguiente. Las {int(f.compras)} que se pudieron comprar dejaron {usd(f.inmediata_mismas)} a las 10:32 y {usd(f.tardia)} a las 10:38. El precio de compra explica {usd(f.cambio_por_prima)} y el de salida {usd(f.cambio_por_salida)} de la diferencia. La espera incondicional añade {usd(t.loc["Espera"].neto_extra)} sobre S. Las entradas a las 10:39 con E suman {usd(f.latencia)} en {int(f.n39)} compras adicionales.')
        a=[['Δ contra S','Neto','Intervalo mensual 95%','Límite simultáneo inferior','Límite bajo estrés']]
        for r in tests[(tests.muestra==lab)&(tests.base=='S')].itertuples():
            a.append([r.metodo,usd(r.neto),f'[{usd(r.neto_bajo)}, {usd(r.neto_alto)}]',usd(r.neto_sim),usd(r.estres_sim)])
        add(table(a))
        a=[['Rescates','Control','Neto extra','Media simulada','Fracción ≥ observado']]
        for r in controls[controls.muestra==lab].itertuples():
            a.append([r.metodo,r.control,usd(r.resultado),usd(r.aleatorio),pct(r.p_sup)])
        add(table(a))
    add('## Auditoría y límites')
    add('Se remuestrean los mismos 36 meses, incluidos meses vacíos, con reemplazo en 50.000 repeticiones. Límite inferior unilateral Bonferroni para 40 contrastes. Se compara con S y V4 en las dos poblaciones y los dos costes. Se exige también superar el control sin el mejor día incremental y sin empeorar el drawdown. La corrección no abarca el desarrollo anterior de Matrix. El azar equipara frecuencia por año, dirección y bandas de prima de 100 USD en 10.000 sorteos. La permutación de M reasigna etiquetas anteriores solo dentro de cada historia disponible. Son controles descriptivos.')
    add(f'En [QC V14]({url("V14")}) la cartera E con S envió {rt["open"]} entradas y {rt["close"]} salidas al simulador. Saldo {rt["Equity"]}, comisiones {rt["Fees"]}, {rt["Remaining"]} pendientes, {rt["invalid"]} inválidas. El resto de variantes usa libros paralelos en LEAN. Las operaciones inmediatas se conciliaron contra [V4]({url("ref/TRES")}) y [V13]({url("ref/V13")}). La fuente es de minuto, sin garantía de ejecución real. Las comisiones son supuestos de simulación.')
    add('Ver PROTOCOLO.md y COMITE.md en la raíz. Huella del protocolo en la solicitud de QC, '+sha('PROTOCOLO.md')+'. Desde el directorio del paquete en Python 3.11 con numpy y pandas, ejecutar verificar.py, test14.py, auditar14.py, analisis14.py e informe14.py en orden. Los CSV contienen los contrastes, movimientos, vecinos y cambios por contrato. Reproducir desde velas originales requiere acceso a LEAN y datos QC.')
    (D/'INFORME.md').write_bytes(('\n\n'.join(lines)+'\n').encode())
if __name__=='__main__':report()
