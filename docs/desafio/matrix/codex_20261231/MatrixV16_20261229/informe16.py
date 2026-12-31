from auditar16 import *
def show(n,digits=1):
    if pd.isna(n):return '—'
    return (f'{n:.{digits}f}'.rstrip('0').rstrip('.') if digits else str(int(n))).replace('.',',').replace('-','−')
def table(t,cols,labels):
    return ['| '+' | '.join(labels.split('|'))+' |','|'+'---|'*len(cols)]+['| '+' | '.join((str(a) if type(a)==str else show(a,2)) for a in row)+' |' for row in t[cols].itertuples(index=False,name=None)]
def report():
    s=pd.read_csv(D/'resumen.csv');p=pd.read_csv(D/'periodos.csv')
    o=pd.read_csv(D/'senales.csv')
    q=js('V16.qc.json');r=q['runtimeStatistics']
    labels={'all':'Con NVDA','ex':'Sin NVDA directa'}
    lines=['# Matrix V16 · vetos a las entradas directas del Scanner','',
    f"[Backtest QC {q['projectId']} / {q['backtestId']}](https://www.quantconnect.com/project/{q['projectId']}/{q['backtestId']}) · [Protocolo](../PROTOCOLO.md) · [Fallo previo](../JUEZ.md) · [Conclusión posterior](../DICTAMEN.md)",'',
    '## Diseño y objeciones del comité','',
    'Se reevalúan 1.251 sesiones de enero de 2022 a 28/12/2026. El historial incluye el periodo que motivó el cambio y el que dio origen a V14-E. No permite validar resultados futuros. La cuenta de cada alternativa arranca con 10.000 USD. USD acumulados tras cruce de puntas y 1 USD por lado. Estrés añade 1 USD y media horquilla por lado. El efectivo rinde cero. Una opción 0DTE por entrada, sin reemplazo. Se mantienen las reglas H3. Los drawdowns se miden por cierres desde el máximo de saldo previo, incluyendo capital inicial.','',
    'Las señales se fijan con información de las 10:31 ET. Una alerta conserva el dinero en efectivo y afecta solo a entradas directas de las 10:32. Se mantienen los rescates originales a las 10:38. Los días de NVDA no se sustituyen al excluirla. Los ETF pueden contener NVDA.','',
    '- [S · fiscal estadístico](../S.md). Se veta si el subyacente retrocede desde el cierre de las 10:28 contra la dirección propuesta. Hipótesis principal. Un retroceso también puede anticipar continuación.',
    '- [B · mercado](../B.md). Tanto SPY como QQQ van en contra desde la apertura. Sus componentes están correlacionados.',
    '- [M · microestructura](../M.md). Horquilla relativa superior al percentil 90 de las últimas 60 candidatas previas con dato. El juez agrupa activos y lados por falta de observaciones por contrato. La comparación puede mezclar niveles de liquidez distintos.',
    '- SB requiere simultáneamente S y B. La [propuesta de VWAP y cinco minutos](../T.md) quedó fuera por solapamiento y multiplicidad.','',
    '## Comparación emparejada','']
    for lab,name in labels.items():
        a=s[s.universo==lab]
        z=o[(o.universo==lab)&(o.S==1)]
        lines+=['### '+name,'',f'{len(z)} directas con {sum(z.neto>0)} ganadoras y {sum(z.neto<0)} perdedoras. Casos sin datos suficientes para vetar en S, B y M respectivamente, {z.faltaS.sum()}, {z.faltaB.sum()} y {z.faltaM.sum()}. Se conserva la operación original en cada regla sin datos.','']
        lines+=table(a,'metodo n neto delta peor dd dd_pct estres sacrifica evitadas'.split(),'Método|Op.|Neto|Δ neto|Peor|DD|DD %|Estrés|Ganadoras vetadas|Perdedoras evitadas')+['']
        lines+=table(a.iloc[1:],'metodo ahorra renuncia sin_mejor perd_veto perd_directas_conservadas lo hi'.split(),'Veto|Ahorro|Ganancia omitida|Δ sin mejor día|% pierden vetadas|% pierden conservadas|IC 95 % mín.|IC 95 % máx.')+['']
        lines+=['El intervalo se refiere al efecto neto frente a V14-E. Los porcentajes de pérdidas solo comparan entradas directas. [Diagnóstico por sentido y por datos suficientes](diagnostico.csv), en fracciones.','']
        lines+=['#### Estabilidad del incremento neto frente a V14-E por año','']
        annual=p[(p.universo==lab)&(p.metodo!='V14-E')]
        w=annual.pivot(index='metodo',columns='periodo',values='delta').reindex(names[1:]).reset_index()
        cols=['metodo','2022','2023','2024','2025','2026','2022-23','2024-26']
        lines+=table(w,cols,'|'.join(cols))+['']
    lines+=['## Detalle de las alertas de la regla principal','']
    t=o[(o.universo=='all')&(o.S==1)&(o.vS==1)]
    lines+=table(t,'dia ticker tipo neto estres'.split(),'Fecha|Subyacente|Lado|Resultado original|Estrés original')
    lines+=['','## Verificación','',
        f"QC ejecutó S con NVDA de forma nativa. {q['statistics']['Total Orders']} órdenes simuladas, saldo final {r['Equity']}, comisiones {r['Fees']}, {r['Remaining']} posiciones u órdenes pendientes, {r['invalid']} órdenes inválidas. El resto son libros paralelos calculados en LEAN. Se cotejaron las 288 selecciones de las 10:31, incluidas las fallidas, contra el registro original de [E40](https://www.quantconnect.com/project/41890180/17ec8887a5ae867aa59b51bc27430050). Se comprobaron las 10 carteras y se conciliaron contrato, lado, precio, hora, comisión y saldo de las órdenes nativas.",'',
        '50.000 remuestreos emparejados de los 60 meses, con meses vacíos y diciembre de 2026 parcial. El intervalo descriptivo no corrige la selección histórica. Los límites unilaterales ajustados por 16 comparaciones están en [resumen](resumen.csv). No se añade evidencia independiente al reutilizar meses ni al excluir NVDA.','',
        '[Carteras](carteras.csv) · [Señales antes del veto](senales.csv) · [Periodos](periodos.csv) · [Atribución por activo](atribucion.csv). En carteras, una fila con trade=0 describe una operación descartada y conserva los horarios de referencia.']
    (D/'INFORME.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':report()

