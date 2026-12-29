from auditar import *
def fmt(v):
    if pd.isna(v):return '—'
    return f'{v:+,.1f}' if v!=int(v) else f'{v:+,d}' if type(v)==int else f'{v:+,.0f}'
def prop(v):
    return f'{v:.1%}' if pd.notna(v) else '—'
def data(k):return pd.read_csv(D/(k+'.csv'))
def url(pre):
    a=js(pre+'.id.json')
    return 'https://www.quantconnect.com/project/'+str(a['projectId'])+'/'+a['backtestId']
def report():
    q=js('V13.qc.json')
    stats=q['runtimeStatistics']
    rows=data('resumen').set_index(['muestra','metodo'])
    cs=data('comparacion').set_index(['muestra','metodo','control'])
    pred=data('prediccion').set_index(['muestra','variable'])
    s=rows.loc[('all','SEM')]
    tests=[(lab,comp) for lab in labels for comp in ('V4','V11R','A')]
    success=all(cs.loc[(lab,'SEM',c)].delta>0 and cs.loc[(lab,'SEM',c)].dif_estres>0 for lab,c in tests)
    lines=[];append=lines.append
    append('# Matrix V13 · 0DTE y tres métodos de day-trader-skill')
    append('29 de diciembre de 2026 · QC LEAN · 749 sesiones de evaluación 2024–24/12/2026 · 10.000 USD por cartera, máximo un contrato y una entrada diaria. Efectivo sin remuneración = 0 USD. Todos los importes son acumulados simulados, sin anualizar.')
    append('**'+('Supera el contraste histórico de neto y estrés.' if success else 'La combinación no supera el contraste predefinido de neto y estrés.')+'** En la cartera principal SEM hubo %d compras y %d salidas. El neto fue %s USD, peor operación %s USD, saldo final %s USD. La mejora frente al ranking sin skills fue %s USD con NVDA y %s USD sin NVDA.'%(s.compras,s.compras,fmt(s.neto),fmt(s.peor),stats['Equity'],fmt(cs.loc[('all','SEM','A')].delta),fmt(cs.loc[('ex','SEM','A')].delta)))
    append('## Qué se integró')
    append('S detecta configuraciones técnicas en 21 cierres anteriores. E exige una vela cerrada de cinco minutos más allá del rango de apertura de 15 minutos con volumen ≥1,5×. M consulta hasta 60 sesiones previas, con mínimo de cinco precedentes, resultado de la opción tras costes y balance de objetivos frente a invalidaciones del subyacente. Si faltan precedentes propios, consulta otros símbolos de la familia. Las puts usan una adaptación bajista. Ver protocolo para la definición exacta y el modo de entrenamiento. La ejecución conserva 10:31 ET para decidir y 10:32 para validar y comprar, con la salida histórica H3. Sin abrir conexiones a brokers, descargar datos de Yahoo o invocar otro modelo.')
    append('A es el ranking V12A por V11 relativa, a un contrato. Cada letra anticipa el ranking por un voto, con desempate por A. V11R filtra V4 por expectativa positiva. El prefijo f significa filtrar solo la entrada de V4 y exigir todas las letras indicadas. min2 y min3 exigen dos o tres votos al ganador de SEM. El resto de controles se detalla en PROTOCOLO.md. Sin NVDA se excluyen también los días de elección original NVDA. Los ETF pueden conservar exposición indirecta.')
    append('Solo SEM con NVDA envió órdenes al simulador. Las otras carteras se calcularon en el mismo algoritmo con el ask de compra y primer bid admisible de salida. Un dólar por lado. Estrés añade otros dos dólares y media horquilla por lado. Son cotizaciones de minuto, sin garantía de ejecución real. Las alternativas sobre listas simultáneas se evalúan por separado, nunca se suman. El drawdown es de cierres en USD. Los guiones indican que no hubo operaciones medibles.')
    parts=[]
    for lab,title in [('all','Con NVDA'),('ex','Sin NVDA')]:
        append('## '+title)
        r=rows.loc[lab]
        offers=data('ofertas_'+lab)
        append('%d días con elección, %d candidatas de las que %d revalidan. La confirmación E quedó sin dato en %d. Para M hubo %d con muestra propia, %d con respaldo por familia y %d sin base suficiente.'%(offers.i.nunique(),len(offers),offers.valid.sum(),(offers.orb<0).sum(),(offers.fuente=='propio').sum(),(offers.fuente=='pares').sum(),(offers.fuente=='escaso').sum()))
        table=['| Regla | Op. | Positivas | Acierto | Neto | Peor | DD | Estrés |','|---|---:|---:|---:|---:|---:|---:|---:|']
        for k,v in r.iterrows():
            table.append(f'| {k} | {v.compras:.0f} | {v.gana:.0f} | {prop(v.acierto)} | {fmt(v.neto)} | {fmt(v.peor)} | {fmt(v.dd)} | {fmt(v.estres)} |')
        append('\n'.join(table))
        for name in ['A','V4','V11R']:
            a=cs.loc[(lab,'SEM',name)]
            append(f'Frente a {name}, SEM modifica {int(a.cambio)} días con ejecución en algún brazo. Suma {fmt(a.delta)} USD, intervalo histórico del 95 % [{fmt(a.inf95)}, {fmt(a.sup95)}], y {fmt(a.dif_estres)} USD de diferencia bajo estrés. Al retirar el mejor diferencial diario quedan {fmt(a.sin_mejor_dif)} USD. Incorpora {int(a.nuevas_ganadoras)} aciertos y {int(a.nuevas_perdedoras)} pérdidas, sacrifica {int(a.sacrificadas)} aciertos y evita {int(a.evitadas)} pérdidas.')
        pp=pred.loc[lab]
        append(f'Entre {int(pp.iloc[0].comparaciones)} pares de alternativas con netos distintos en {int(pp.iloc[0].dias)} días, el orden correcto medio por día pasa de {prop(pp.loc["score"].pareado)} con A a {prop(pp.loc["votos"].pareado)} con SEM. El AUC global de resultado neto positivo pasa de {pp.loc["score"].auc:.3f} con el pronóstico de A a {pp.loc["votos"].auc:.3f} solo con el número de votos, sin desempate. Son dos preguntas distintas.')
        import itertools
        attrib=[]
        for feature in 'SEM':
            diff=[]
            for seq in itertools.permutations('SEM'):
                mask=seq[:seq.index(feature)]
                key=lambda m:''.join(k for k in 'SEM' if k in m) or 'A'
                a=r.loc[key(mask+(feature,))]
                b=r.loc[key(mask)]
                diff.append([a.neto-b.neto,a.estres-b.estres])
            base,stress=np.mean(diff,axis=0)
            attrib.append(feature+' '+fmt(base)+' USD')
            parts.append(dict(muestra=lab,regla=feature,margen=base,estres=stress))
        assert abs(sum(x['margen'] for x in parts if x['muestra']==lab)-(r.loc['SEM'].neto-r.loc['A'].neto))<1e-5
        append('Reparto descriptivo del cambio frente a A por contribución marginal media en los seis órdenes de incorporación (Shapley). '+', '.join(attrib)+'. Incluye interacciones y no prueba causalidad futura.')
        year=data('anual');sd=data('sentido');sym=data('atribucion')
        for k in ['A','SEM']:
            f=lambda t:t[(t.muestra==lab)&(t.metodo==k)]
            top=f(sym).sort_values('neto').iloc[-1]
            append(k+' por año, '+', '.join(str(v.year)+' '+fmt(v.neto) for v in f(year).itertuples())+'. Por lado, '+', '.join(str(v.tipo)+' '+fmt(v.neto)+' ('+str(v.compras)+')' for v in f(sd).itertuples())+f'. Mayor contribución de {top.ticker} con {fmt(top.neto)} USD, resto {fmt(r.loc[k].neto-top.neto)} USD.')
    save(pd.DataFrame(parts),'aporte')
    append('## Hallazgo secundario · conservar el ticker de V4 y aplicar S como filtro')
    append('fS conserva 42 de 163 operaciones de V4. Entre ellas hay 21 positivas y 21 negativas. Las 121 descartadas suman −47 USD en conjunto, con 71 pérdidas evitadas y 50 ganadoras sacrificadas. Las compras, salidas y flujos de las 42 se contrastaron con las órdenes nativas originales de V4 en prueba_filtro_all.csv. El filtro deja +1.117 USD, +913 USD con estrés y +648 USD sin NVDA (+496,50 USD con estrés). A diferencia de usar S para elegir el ticker, el filtro conserva siempre la selección original o permanece en efectivo.')
    append('La diferencia de +47 USD frente a V4 tiene intervalo histórico del 95 % de −1.850 a +2.027 USD. En 2024 dejó +87 USD, en 2025 +1.019 y en 2026 +11. Bajo estrés, 2026 cae a −73,50. Las puts explican +985 y las calls +132. No es evidencia suficiente para adoptar la regla. Mantenerla congelada para una comparación futura y separada contra V4 y V11R, sin ajustar por año o activo.')
    append('## Alcance y reproducción')
    append('Se comparan días emparejados. Los intervalos remuestrean los mismos 36 meses con reemplazo, incluidos los meses sin compras, 20.000 réplicas, semilla 122913. Son descriptivos sobre años reutilizados. Las variantes secundarias son exploratorias y hay selección múltiple. Ningún máximo aislado valida rentabilidad futura. Un día excluido o sin compra aporta cero a la cartera en efectivo. Una oferta que no revalida carece de etiqueta económica.')
    append('Las 629 candidatas se concilian contra el archivo de V12, incluida su validación, pronóstico y neto H3. Se verifican las estadísticas de 22 reglas en dos universos. Las órdenes nativas se concilian por contrato, cantidad, fecha, precio, comisión, saldo y posición final. La verificación local usa datos derivados y órdenes guardadas. Recalcular velas y características desde origen requiere datos de QC y LEAN. La versión del protocolo queda enlazada al ID por SHA-256 '+sha('PROTOCOLO.md')+'.')
    append(' · '.join('['+k+']('+url(n)+')' for k,n in [('V13','V13'),('V12','ref/V12'),('V11','ref/V11'),('V4','ref/TRES')]))
    append('Descomprimir y ejecutar desde la raíz con Python 3.11, numpy y pandas. Ejecutar en orden verificar.py, test13.py, auditar.py, analisis.py, reporte.py. La ruta de resultados contiene los CSV de cartera, predicción, atribución, cambios, ofertas, movimientos y operaciones. Las diferencias de redondeo de presentación no se aplican al registro de órdenes.')
    (D/'INFORME.md').write_bytes(('\n\n'.join(lines)+'\n').encode('utf8'))
if __name__=='__main__':report()
