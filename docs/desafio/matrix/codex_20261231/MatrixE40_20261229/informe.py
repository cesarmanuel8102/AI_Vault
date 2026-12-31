from auditar import *
from math import isnan
def qlink(k):
    m=js(k+'.id.json')
    return f"[{k} · {m['projectId']} / {m['backtestId']}](https://www.quantconnect.com/project/{m['projectId']}/{m['backtestId']})"
def show(x):
    if pd.isna(x):return '—'
    return f'{x:+.2f}'.replace('.00','').replace('.',',').replace('-','−')
def create():
    s=pd.read_csv(D/'resumen.csv')
    d=pd.read_csv(D/'diferencias.csv')
    o=pd.read_csv(D/'operaciones.csv')
    rt=js('E40.qc.json')['runtimeStatistics']
    t=['# E40 frente a V14-E · contraste en fechas adicionales','',qlink('CINTA')+' · '+qlink('E40')+' · [Reglas fijadas](../PROTOCOLO.md)','',
       'Investigación retrospectiva en QuantConnect LEAN. Cuentas comparables de 10.000 USD por periodo y alternativa, máximo una compra de un contrato 0DTE al día. El escenario sin NVDA descarta sus días, sin elegir un sustituto. Los ETF pueden contenerla. Efectivo sin remuneración. Los resultados son acumulados y las carteras se solapan.','',
       'V14-E compra los rescates a las 10:38 ET. E40 solo espera en los rescates, comprueba la disponibilidad a las 10:38 y revalida a las 10:40. Las entradas del Scanner conservan las 10:32. H3 recalcula la salida desde la referencia efectiva. Se compra al ask, se vende al bid y se descuenta 1 USD por lado. El estrés añade 1 USD y media horquilla por lado. La caída máxima se mide sobre el saldo tras los cierres desde su máximo anterior, incluyendo el capital inicial. No mide el riesgo intradía.','',
       '## 2022–2023 · 501 sesiones','',
       'Se obtuvieron 424 fechas candidatas, 63 originales y 361 suplementarias. Estos años no figuraban en el contraste de reglas de V15. Sí se utilizaron en el desarrollo y aprendizaje de la Matrix. El ajuste trimestral usa solo trimestres anteriores. Las señales suplementarias no alimentan el predictor. No es validación prospectiva.','']
    for period in ('2022-23','2022','2023','posterior'):
        if period!='2022-23':
            t+=['## '+('28/12/2026 · sesión posterior al corte de V15' if period=='posterior' else period+' · saldo inicial reiniciado'),'']
        if not (s.periodo==period).any():
            t+=['Sin cobertura. No se atribuye resultado.',''];continue
        t+=['| NVDA | Método | Operaciones | Rescates | Neto USD | Adicional | Peor cierre | DD USD | DD % | Estrés |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for r in s[s.periodo==period].itertuples():
            delta=d[(d.periodo==period)&(d.universo==r.universo)].iloc[0].delta
            t.append('| '+' | '.join(['Sí' if r.universo=='all' else 'Sin',r.metodo,str(r.n),str(r.rescates),show(r.neto),show(delta) if r.metodo=='E40' else '—',show(r.peor),show(r.dd),show(round(r.dd_pct,2)),show(r.estres)])+' |')
        t+=['']
        if period=='2022-23':
            for r in d[d.periodo==period].itertuples():
                t+=[('Con' if r.universo=='all' else 'Sin')+f' NVDA cambian {r.cambian} decisiones de ejecución, con {r.omitidas} sin compra posterior. Mejoran {r.mejoran} días y empeoran {r.empeoran}. Diferencia neta sin el mejor día {show(r.sin_mejor)} USD. Bajo estrés, con todos los días, {show(r.delta_estres)} USD. Intervalo descriptivo del 95 % por remuestreo de los 24 meses completos [{show(r.lo)}, {show(r.hi)}] USD, incluidas las mensualidades sin compras. 50.000 réplicas con semilla 152912.','']
    x=o[o.metodo=='V14-E'].set_index('dia')
    y=o[o.metodo=='E40'].set_index('dia')
    t+=['## Sesiones con cambios','', '| Fecha | Símbolo | Tipo | V14-E | E40 | Diferencia |','|---|---|---|---:|---:|---:|']
    for dt in x.index[x.entrada!=y.entrada]:
        a=x.loc[dt];b=y.loc[dt]
        t+=[f'| {dt} | {a.ticker} | {a.tipo} | {show(a.neto)} | {show(b.neto) if b.trade else "efectivo"} | {show(b.neto-a.neto)} |']
    t+=['','## Diagnóstico de ejecución','']
    for scope,x1 in [('Con NVDA',x),('Sin NVDA',x[x.ticker!='NVDA'])]:
        x1=x1[x1.index<'2024']
        y1=y.loc[x1.index]
        base=x1[(x1.trade==1)&(x1.S==1)]
        assert (base.neto==y1.loc[base.index].neto).all()
        both=(x1.S==0)&(x1.trade==1)&(y1.trade==1)
        missed=(x1.trade==1)&(y1.trade==0)
        t+=[f'{scope}, las {len(base)} entradas directas sumaron {show(base.neto.sum())} USD en ambos métodos. Los {both.sum()} rescates comunes aportaron {show((y1.neto-x1.neto)[both].sum())} USD de diferencia al esperar. El cambio por omisiones fue {show(-x1[missed].neto.sum())} USD.','']
    t+=['La put de TSLA del 29/12/2023 pasó a las 10:38. El registro de LEAN carece de entrada admisible a las 10:40 y no discrimina el control exacto que falló. No se imputó ejecución. La peor pérdida corresponde a una entrada directa en NVDA el 24/11/2023 y, al excluirla, a META (clave histórica FB) el 01/12/2023. El 28/12/2026 la selección final de SPCX no superó la revalidación de las 10:32. No fue una observación de rescate.', '', 'La caída máxima mejoró, pero el neto empeoró en ambos universos, incluso con costes agravados. E40 no sustituye a V14-E. Ambas carteras perdieron frente al efectivo en 2022–2023. No hay evidencia para extender la espera como regla general.','', '## Conciliación','', 
        f'El libro nativo de E40 con NVDA abarca los dos tramos adicionales y cierra con {rt["Equity"]}, {rt["Fees"]} de comisiones, {rt["invalid"]} órdenes inválidas y {rt["Remaining"]} posiciones u órdenes pendientes. V14-E y la exclusión directa de NVDA son libros paralelos de LEAN. Se contrastaron los resúmenes del motor y las ejecuciones nativas. Cada fill se verificó por contrato, lado, vencimiento, precio de punta, hora, cantidad y coste. Los resultados en 2024–24/12/2026 se usaron únicamente para controlar la réplica de V15 y se excluyeron de la comparación nueva.','',
        '[Operaciones y oportunidades](operaciones.csv) · [Resumen](resumen.csv) · [Diferencias](diferencias.csv). La disponibilidad de una cotización de minuto no garantiza ejecución real. El corte posterior aporta como máximo una sesión y no alcanza el requisito de 36 meses futuros.']
    (D/'INFORME.md').write_text('\n'.join(t)+'\n',encoding='utf8')
if __name__=='__main__':create()

