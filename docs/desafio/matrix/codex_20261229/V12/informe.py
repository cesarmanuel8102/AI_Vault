from prep import *
import pandas as pd
D=Path('resultado')
def data(k):return pd.read_csv(D/(k+'.csv'))
def f(x):
    if pd.isna(x):return '—'
    return f'{x:+,.2f}'.removesuffix('.00').replace(',','_').replace('.',',').replace('_','.').replace('-','−') if x else '0'
def num(x,d=2):return (f'{x:.{d}f}'.replace('.',',')) if pd.notna(x) else '—'
def pct(x):return num(100*x,1)+' %' if pd.notna(x) else '—'
def table(header,rows):return '\n'.join(['| '+' | '.join(header.split('/'))+' |','|---'+'|---:'*header.count('/')+'|']+['| '+' | '.join(map(str,t))+' |' for t in rows])+'\n'
def report():
    out=['# Matrix V12 · Elección, tamaño y salida de opciones 0DTE','**QuantConnect LEAN · 29/12/2026 · Cuenta inicial de 10.000 USD**',read('veredicto.md').strip(),
    '## Qué cambió',
    'Se conservaron las jornadas donde V4 tenía una elección a las 10:31 ET. A las 10:32 se revalidan precio y liquidez. Si falla la elegida, la cuenta queda en efectivo sin buscar otra ese día. Mismo límite original de prima. El efectivo rinde cero. Los importes son netos acumulados en USD durante 749 sesiones entre el 02/01/2024 y el 24/12/2026. Cada contrato se compra al ask y se vende al bid de barra de minuto con un dólar de comisión por lado. Las primas desplegadas suman las compras realizadas, por lo que pueden superar el saldo de la cuenta.',
    'El [comité adversarial](../COMITE.md) cuestionó si una selección diferente, más exposición o esperar por sistema podrían explicar los resultados. Locke propuso probar todas las combinaciones. El [protocolo](../PROTOCOLO.md) fija la prueba y las diferencias respecto de las sugerencias. El ranking se evalúa como elección efectiva por pronóstico en dólares. El segundo contrato se somete al límite de prima y a la liquidez observada en dos barras. Se conserva la simulación de órdenes de mercado de V4. Un precio límite real tendría riesgo de no ejecución.',
    '- **A · Ranking.** Ordenar el conjunto disponible a las 10:31 por beneficio neto previsto V11-R, incluida la candidata del selector original. Se permite elegir otra a esa hora. El signo se usa como veto solo cuando está C.\n- **B · Tamaño.** Una unidad por defecto. Dos si V11-R es positivo y supera el percentil 75 de las 20 previsiones anteriores de la selección original, con límite de prima y tamaño y volumen suficientes.\n- **C · Entrada y salida.** Comprar solo si V11-R es positivo. A las 10:47, cuando el subyacente no ha avanzado y H3 aún no se ha activado, salir desde 10:48 si V10 relativa estima que mantener no aporta.\n- **D · Prolongación.** Ante el primer disparo favorable H3, con ganancia liquidable, bid creciente, aceleración de la prima media y volumen estrictamente creciente en tres barras, esperar cinco minutos adicionales, como máximo hasta las 11:32. H3 por defecto usa el primer bid válido de la barra posterior al desplazamiento favorable de una desviación horaria desde la entrada o desde 11:32.',
    'Las letras se combinan sin cambiar umbrales. V4 es la referencia sin modificaciones. V10R y V10 representan salida relativa y conjunta. V11R y V11 representan entrada relativa y conjunta con salida H3. Cjoint sustituye la salida de C por V10 conjunta. Ext prolonga todos los disparos hasta cinco minutos con el mismo tope. Se conserva el universo histórico original. Sin NVDA se omiten los días en que el selector la había elegido a las 10:31. Se retira también de la competición, los umbrales y los ajustes adicionales de V10 y V11. Esta exclusión no rehace el universo base ni elimina exposición indirecta en índices.',
    '## Predicción y resultado económico',
    'Acierto de compras es el porcentaje de operaciones cerradas con neto positivo. La exactitud de entrada cuenta compras y rechazos correctos respecto del signo de H3 entre elecciones revalidadas. AUC mide si la estimación ordena una ganadora por delante de una no ganadora, con 0,50 como azar. Para los métodos que compran todo, el pronóstico V11-R se observa en paralelo y no se atribuye al método original. El tamaño cambia dólares y la salida cambia resultados, sin generar por sí mismos una nueva predicción de entrada. Cambiar de candidato modifica la muestra de AUC. La discriminación entre opciones del mismo día se informa aparte.']
    r=data('resumen');p=data('pares');tests=data('factores');rand=data('azar');an=data('anual')
    for lab,title in [('all','Con NVDA'),('ex','Sin NVDA')]:
        a=r[r.muestra==lab].set_index('metodo')
        b=p[p.muestra==lab];z=rand[rand.muestra==lab]
        k=data('ranking');k=k[k.muestra==lab]
        keys=['V4','V10R','V10','V11R','V11','A','B','C','D','ABCD']
        alt=k[k.cambio];both=alt[(alt.A==1)&(alt.v4==1)]
        comps=k[k.compite]
        def pair(t,base):return b[(b.metodo==t)&(b.vs==base)].iloc[0]
        out+=['## '+title,
        table('Regla/Operaciones/Contratos/Ganan/Acierto/Neto/Peor/Activo y día/Por 100 de prima/DD al cierre',[[i,d.n,d.contratos,d.ganan,pct(d.acierto),f(d.neto),f(d.peor),d.ticker+' '+d.dia,f(d.neto_por_100),num(d.dd)+' %'] for i,d in a.loc[keys].iterrows()]),
        table('Decisión/Válidas/Exactitud entrada/AUC del puntaje/Media error USD',[[i,d.elegibles,pct(d.exactitud),num(d.auc,3) if i in ('V11R','V11','A','ABCD') else '—',num(d.mae) if i in ('V11R','V11','A','ABCD') else '—'] for i,d in a.loc[['V4','V11R','V11','A','ABCD']].iterrows()]),
        'Frente a las referencias. IC bilateral del 95 % de la diferencia frente a V4, por remuestreo de meses. El estrés suma otra media horquilla y un dólar por lado y contrato. La demora retrasa cada salida una barra con bid admisible.',
        table('Variante/Δ V4/Δ V10R/Δ V10/Δ V11R/Δ V11/IC Δ V4/Neto estrés/Demora',[[i,*[f(pair(i,j).diferencia) for j in keys[:5]],f(pair(i,'V4').inf95)+' a '+f(pair(i,'V4').sup95),f(d.estres),f(d.demora)] for i,d in a.loc[keys[5:]].iterrows()]),
        '### Competencia efectiva',
        f'De {len(k)} decisiones previas a la revalidación, A cambió {len(alt)}. En {len(both)} ambas opciones pasaron la revalidación. Los reemplazos en esos casos aportaron {f(both.delta.sum())} USD. Las compras nuevas sumaron {f(alt.loc[(alt.A==1)&(alt.v4==0),"delta"].sum())} y la pérdida de acceso a compras de V4 aportó {f(alt.loc[(alt.A==0)&(alt.v4==1),"delta"].sum())}.',
        f'En {len(comps)} días con la primera elección válida y al menos otra alternativa válida, el activo elegido venció en {int(comps.pares_gana.sum())} comparaciones y perdió en {int(comps.pares_pierde.sum())}. El diferencial medio respecto de la media diaria de las opciones admisibles fue {f(comps.supera_media.mean())} USD. Son comparaciones descriptivas que comparten día.',
        '### Atribución y controles',
        table('Factor/Contrastes favorables de 8/Mediana Δ USD/Favorables con estrés/Límites positivos de 8',[[key,(v.delta>0).sum(),f(v.delta.median()),(v.delta_estres>0).sum(),(v.inferior_ajustado_estres_por_100>0).sum()] for key,v in tests[tests.muestra==lab].groupby('factor')]),
        table('Control/Casos/Variación real/Media aleatoria/P95 azar/Azar igual o superior',[[d.metodo,d.n,f(d.incremento),f(d.media),f(d.p95),pct(d.igual_supera)] for d in z[z.metodo.isin(['A','B','D','ABCD'])].itertuples()]),
        'Para A se sortea una candidata de la lista por día y una inválida obtiene efectivo. Para B y ABCD se sortea qué compras duplicar dentro de grupos de año, NVDA/resto, liquidez admisible y banda de prima de 50 USD. La cantidad de duplicaciones es idéntica. La prima se iguala por bandas y se contrasta además por dólar desplegado. D se compara contra prolongaciones aleatorias de igual frecuencia entre disparos con tiempo disponible. Si no hay activaciones, el control carece de potencia.',
        '### Todas las combinaciones y referencias',
        table('Regla/Operaciones/Contratos/2024/2025/2026/Neto/Peor/Estrés',[[i,d.n,d.contratos,*[f(v) for v in an.loc[(an.muestra==lab)&(an.metodo==i),'neto']],f(d.neto),f(d.peor),f(d.estres)] for i,d in a.iterrows()])]
    links=[]
    for k,pre in [('V4','ref/TRES'),('V10','ref/V10'),('V11','ref/V11'),('V12','V12')]:
        q=js(pre+'.id.json')
        links.append('['+k+'](https://www.quantconnect.com/project/'+str(q['projectId'])+'/'+q['backtestId']+')')
    out+=['## Ejecución y límites',' · '.join(links),
    'La cartera nativa de V12 es ABCD con NVDA. Las 31 restantes se calcularon dentro de LEAN en paralelo sobre los mismos datos y se reconstruyeron a partir de resultados por sesión. El control de salida conjunta y las prolongaciones incondicionales se calcularon localmente sobre los desenlaces registrados en LEAN. Las operaciones excluidas por un veto aportan cero al saldo, sin imputar beneficios. La predicción de candidatura se contrastó con V11 y las decisiones de salida con V10 en la muestra original. Las etiquetas de formación se actualizan tras terminar las observaciones, incluidas alternativas.',
    'Los controles estadísticos se calcularon localmente. Cada factor tiene ocho contrastes, uno por combinación de los demás. Se remuestrearon 20.000 veces las 749 sesiones emparejadas incluyendo la inactividad. Se exigió un límite inferior simultáneo positivo en mejora por dólar de prima con costes estresados, Bonferroni unilateral sobre 64 contrastes. También se remuestrearon 36 meses para evaluar incertidumbre del neto. Los años se usaron en estudios anteriores. No existe aquí validación prospectiva. Las barras de minuto no reproducen la cola de ejecución ni garantizan los precios en mercado real.',
    '[Resultados](resumen.csv) · [Comparación](pares.csv) · [64 contrastes](factores.csv) · [Azar](azar.csv) · [Ranking](ranking.csv) · [Con NVDA](detalle_all.csv) · [Sin NVDA](detalle_ex.csv) · [Uso de skills](../SKILLS.md)',
    'SHA256 del protocolo '+sha('PROTOCOLO.md'),
    'Verificación sin red con Python, NumPy y pandas. Desde la carpeta raíz ejecutar `python -B verificar.py`, `python -B test12.py`, `python -B analisis.py` y `python -B informe.py`. V12.py es el archivo principal de LEAN y los archivos mf_signals_*.py de la raíz son sus módulos.']
    (D/'INFORME.md').write_text('\n\n'.join(out)+'\n',encoding='utf8')
if __name__=='__main__':report()
