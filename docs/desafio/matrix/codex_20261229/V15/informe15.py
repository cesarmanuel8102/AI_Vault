from auditar15 import *
def readcsv(k):return pd.read_csv(D/(k+'.csv'))
def usd(x):
    if pd.isna(x):return '—'
    return (f'{x:+,.0f}' if x==int(x) else f'{x:+,.2f}').replace(',',' ').replace('.',',')
def pct(x):return (f'{x*100:.2f}%'.replace('.',',')) if pd.notna(x) else '—'
def table(a):return '\n'.join('| '+' | '.join(map(str,x))+' |' for x in [a[0],['---']*len(a[0]),*a[1:]])
def url(k):
    m=js(k+'.id.json')
    return f"https://www.quantconnect.com/project/{m['projectId']}/{m['backtestId']}"
def report():
    q=js('V15.qc.json');rt=q['runtimeStatistics']
    totals=readcsv('resumen');test=readcsv('contrastes');an=readcsv('anual');pr=readcsv('prediccion')
    direction=readcsv('direccion');comp=readcsv('control')
    lines=[];add=lines.append
    add('# Matrix V15 · decisión, predicción y ejecución de opciones 0DTE')
    add('29/12/2026. Histórico exploratorio reutilizado, 749 sesiones de evaluación de enero de 2024 al 24/12/2026. Una cuenta simulada de 10.000 USD por regla, una entrada diaria como máximo, un contrato. Efectivo sin intereses. Importes netos en USD sin anualizar. El entrenamiento anterior de V4 no entra en el P&L mostrado.')
    ok=test.groupby('metodo').supera.sum()
    add('## Veredicto')
    add(('Superan el contraste numérico inicial en ambos universos '+', '.join(ok[ok==2].index)+'. Queda por exigir el control específico correspondiente.' if (ok==2).any() else 'Ninguna máscara supera el criterio conjunto de promoción en ambos universos.')+' No hay validación prospectiva. Las mejoras históricas aisladas requieren una muestra sin explorar.')
    if Path('comentario.txt').exists():add(read('comentario.txt'))
    add('## Qué se probó')
    add('V14-E compra las entradas técnicas del Scanner a las 10:32. Para las descartadas exige avance y volumen en cinco minutos, después compra a las 10:38 si se revalida. El universo V4 y el sentido de cada operación se mantienen. Al excluir NVDA se retiran los días de su selección y sus ejemplos de las regresiones nuevas. Los ETF pueden seguir expuestos indirectamente.')
    add('R exige previsión positiva con volatilidad histórica de SPY, sentido e interacción. Se estima con datos anteriores en dos grupos independientes, Scanner y rescates. Antes de reunir 20 ejemplos y cinco del lado pertinente se conserva la decisión de referencia. Q exige eficiencia direccional ≥0,50. A confirma en tres minutos y compra a las 10:36. P requiere que el ask mejore un centavo dentro de los dos minutos siguientes y omite la operación si no se cumple. Q, A y P se aplican solo a rescates. Cada máscara combina las letras presentes. Ver PROTOCOLO.md para las reglas y COMITE_V15.md para las objeciones.')
    add('Compras al ask y ventas al bid. Salida H3 por avance del subyacente de una desviación horaria respecto a la compra efectiva, bid desde el minuto siguiente o desde las 11:32. Se descuenta 1 USD por lado. Estrés descuenta otros 2 y media horquilla por cada lado. DD es la caída máxima por cierres. P detecta un precio admisible en cotizaciones de minuto. No simula prioridad de cola. La columna de acierto mide operaciones con P&L neto estrictamente positivo.')
    add('### Dos medidas de predicción')
    add('No se cambia de call a put. Se mide la selección de oportunidades con cada dirección. Cada política deja una decisión binaria de entrar o pasar antes de las 10:41. Sobre exactamente las mismas filas por objetivo, se contrasta con el avance firmado del subyacente entre las 10:41 y las 11:32 y, por separado, con el neto de la opción al ask común de las 10:41 con H3. Las etiquetas sin dato se excluyen por igual. El ejercicio mide información residual desde las 10:41, incluso si una entrada anterior ya salió. No mide el acierto de un pronóstico emitido a las 10:31 ni el beneficio de una compra a esa hora.')
    add('Exactitud equilibrada = promedio de la fracción de ganadoras admitidas y la fracción de no ganadoras descartadas, o sus equivalentes direccionales. Una política constante da 50 %. Se muestran variaciones en puntos porcentuales frente a V14-E. Las tasas de acierto de las compras reales del simulador se dan aparte. Intervalos predictivos descriptivos sin ajuste adicional de multiplicidad.')
    for lab,title in [('all','Con NVDA'),('ex','Sin NVDA')]:
        add('## '+title)
        v=totals[totals.muestra==lab].set_index('metodo')
        b=test[test.muestra==lab].set_index('metodo')
        r=readcsv('senales_'+lab)
        add(f'{len(r)} oportunidades V4. {r.S.sum()} del Scanner y {(r.S==0).sum()} descartadas. De las descartadas, {((r.S==0)&(r.A==1)&(r.E!=1)).sum()} confirman a tres minutos y no a cinco. {((r.S==0)&(r.A!=1)&(r.E==1)).sum()} confirman solo a cinco. La señal tardía no constituye la etiqueta de rentabilidad.')
        a=[['Cartera','Op.','Acierto','Neto','Δ vs V14-E','Peor','DD','Estrés','Scanner','Rescates']]
        for k in principal+[n for n in names[:16] if n not in principal]:
            x=v.loc[k]
            a.append([k,int(x.op),pct(x.acierto),usd(x.neto),usd(b.loc[k].delta),usd(x.peor),usd(x.dd),usd(x.estres),usd(x.base),usd(x.rescate)])
        add(table(a))
        a=[['Regla','Calls op.','Acierto','Neto','Puts op.','Acierto','Neto','2024','2025','2026']]
        for k in principal+['QAP','A38']:
            d=direction[(direction.muestra==lab)&(direction.metodo==k)].set_index('tipo')
            a.append([k,*[z for side in ['call','put'] for z in [int(d.loc[side].op),pct(d.loc[side].acierto),usd(d.loc[side].neto)]],*[usd(i) for i in an[(an.metodo==k)&(an.muestra==lab)].neto]])
        add(table(a))
        for field,text in [('sentido','Avance direccional'),('positivo','Opción rentable a precio común')]:
            t=pr[(pr.muestra==lab)&(pr.objetivo==field)].set_index(['metodo','tipo'])
            add('### '+text+' · exactitud equilibrada y diferencia')
            a=[['Regla','Calls','Δ pp','IC 95% Δ','Puts','Δ pp','IC 95% Δ']]
            for k in principal+['QAP','A38']:
                z=[t.loc[(k,side)] for side in ['call','put']]
                a.append([k,*[val for x in z for val in [pct(x.equilibrada),usd(x.delta_pp),f'[{usd(x.inf_pp)}, {usd(x.sup_pp)}]']]])
            add('Cobertura común, '+', '.join(str(int(t.loc[("V14-E",side)].evaluables))+' de '+str(int((r.tipo==side).sum()))+' '+side+'s' for side in ['call','put'])+'.')
            add(table(a))
        a=[['Regla','Nuevas','Retiradas','Cambio de hora','Δ por nuevas','Δ por retiro','Δ por hora','IC 95% Δ total','Límite simultáneo']]
        for k in principal[1:]+['QAP','A38']:
            z=b.loc[k]
            a.append([k,int(z.anade),int(z.quita),int(z.cambia_hora),usd(z.por_anadir),usd(z.por_quitar),usd(z.por_hora),f'[{usd(z.inf)}, {usd(z.sup)}]',usd(z.sim)])
        add(table(a))
        add('### Controles')
        add('D usa solo sentido y DV añade volatilidad sin interacción. W36 y W38 esperan sin confirmación. A38 y QA38 fijan la señal de tres minutos pero mantienen la compra a las 10:38. E39, E40, A37 y A38alt esperan uno o dos minutos tras la elegibilidad inicial. Un control puede omitir contratos sin revalidación.')
        add(table([['Control','Op.','Neto','Estrés','Peor']]+[[k,int(v.loc[k].op),usd(v.loc[k].neto),usd(v.loc[k].estres),usd(v.loc[k].peor)] for k in names[16:]]))
    add('## Procedencia y límites')
    add(f'[QC V15]({url("V15")}) ejecutó la cartera completa RQAP con NVDA. {rt["open"]} entradas y {rt["close"]} cierres. Saldo {rt["Equity"]}, comisiones {rt["Fees"]}, {rt["Remaining"]} pendientes y {rt["invalid"]} inválidas. Las demás variantes son carteras paralelas calculadas dentro de LEAN con las mismas reglas de cotización. Se cotejaron los contratos de [V4]({url("ref/TRES")}) y [V14-E]({url("ref/V14")}), los flujos de V15, los pronósticos de régimen y los totales de 26 políticas en ambos universos.')
    add('Se remuestrean los mismos 36 meses completos o parciales en 50.000 réplicas emparejadas, incluyendo meses vacíos. Límite unilateral al 95 % con Bonferroni para 60 contrastes económicos. Esto no corrige la selección en versiones anteriores. La valoración depende de la calidad de las barras y del modelo de comisión. No se usó IBKR ni se cambió Day1.')
    add('Protocolo SHA-256 '+sha('PROTOCOLO.md')+'. Desde la raíz del paquete, ejecutar verificar.py, test15.py, auditar15.py, analisis15.py e informe15.py con Python 3.11, numpy y pandas. El paquete reproduce la auditoría y las tablas desde los datos derivados y órdenes. La regeneración desde datos originales requiere el entorno QC.')
    (D/'INFORME.md').write_bytes(('\n\n'.join(lines)+'\n').encode())
if __name__=='__main__':report()
