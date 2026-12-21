from verify import *
def money(x):return '—' if x is None else f'{x:,.2f}'
def table(header,rows):
    return '\n'.join(['| '+' | '.join(header)+' |','|'+'---|'*len(header)]+['| '+' | '.join(map(str,row))+' |' for row in rows])
def window_title(w):
    return {'extra':'2022','replica':'2023–2024','original':'1 ene 2025–25 oct 2026','recent':'26 oct–18 dic 2026','TOTAL':'Total'}[w]
def summaries():
    for p in periods:
        w=p['ventana'];m=p['vehiculo']
        a=[x for x in out if x['vehiculo']==m and (w=='TOTAL' or x['ventana']==w) and x['estado']=='OK']
        expo=[abs(x['exposicion_delta_usd']) for x in a]
        yield [window_title(w),m,p['n'],p['pares'],money(p['neto']),money(sum(x['comisiones'] for x in a) if a else None),money(statistics.median(expo) if expo else None),money(p['capital_mediana'])]
lines=['# Vehículos para las 61 compras M5 archivadas',
'Un único backtest de diagnóstico QC recorrió las cuatro ventanas con cero órdenes. Los cuatro backtests M5 de cuenta aportan los fills y las comisiones originales. El runner recuperó las 165 barras del 0DTE con idénticos bid, ask y tamaños y las 61 deltas de entrada modeladas. Las medias por ventana concuerdan con las estadísticas QC a cuatro decimales. Los archivos de órdenes QC identifican las comisiones por fill.',
'## Exposición inicial comparable',
'Importes en USD. Neto y comisiones corresponden a señales con todos los tramos dentro de profundidad. La exposición es la mediana absoluta delta-dólar de esas señales. El capital mediano incluye todas las entradas con precio, incluso cuando al menos un tramo supera el tamaño mostrado. Efectivo conserva el débito de la compra original.',
table(['Ventana','Vehículo','Compras','Con profundidad','Neto','Comisiones','Exposición mediana','Capital mediano'],summaries()),
'## Diferencias sobre las mismas compras',
table(['Ventana','A','B','Pares','A neto','B neto','B menos A'],([window_title(x['ventana']),x['a'],x['b'],x['n'],money(x['neto_a']),money(x['neto_b']),money(x['diferencia_b_a'])] for x in paired)),
'Dos compras admitieron los cuatro vehículos al tamaño primario, ambas en réplica. En esas dos, el 0DTE sumó 38,08 USD, el ETF 48,40 USD, el 1DTE 20,94 USD y el efectivo 0 USD.',
'## Sensibilidad al mismo capital inicial',
'Cada entrada dispone exactamente del débito del control más su comisión de entrada. Se toma la mayor cantidad entera que cabe al precio de entrada, sin consultar las salidas para dimensionar. Una salida que exigiría una fracción de acción o contrato invalida el par. La garantía propia del corto se estima al 50%. Esta sensibilidad cambia la exposición direccional. El saldo sin invertir rinde cero.',
table(['Ventana','Vehículo','Pares','Neto','0DTE mismos pares','Estados'],([window_title(x['ventana']),x['vehiculo'],x['pares'],money(x['neto']),money(x['control']),x['estados']] for x in caps)),
'## Costes, cobertura y límites',
'En el 1DTE, QC listó vencimiento del derecho correcto en 39 de 61 entradas. En 20 de las 39, el tamaño exigido superó la profundidad conservadora al menos una vez. En las 19 restantes el coste frente al punto medio sumó 7.597,00 USD de horquilla, 2.788,49 USD de deslizamiento supuesto y 495,50 USD de comisión. En ETF hubo cotizaciones para las 61, pero 57 superaron el límite de tamaño. En las cuatro restantes la comisión sumó 10,38 USD. El 0DTE pagó 2.448,55 USD en comisiones según los eventos de cuenta.',
'La exposición ETF se redondea por contrato y se mantiene fija. Las opciones evolucionan con el mercado y el paso del tiempo. El recuento de contratos 1DTE conserva exactamente las salidas aunque su delta difiera. El capital de entrada no agrega posiciones simultáneas. En el ETF, 46 entradas requerían por sí solas más de los 100.000 USD iniciales. Ninguna entrada ETF ni 1DTE con precio cabía a exposición primaria en el débito original. Las barras representan el último precio y tamaño de cada lado en el minuto. No identifican cola, profundidad de más niveles ni disponibilidad histórica de préstamo. El neto indicativo de los CSV ignora insuficiencia de tamaño y queda fuera de los pares principales.',
'## Reproducción y archivos',
'En la carpeta vehiculos, prepare.py reconstruye señales y calendario. run.py usa lean.container para el proyecto aislado, recupera el único backtest y descarga SEL y LEG. order_fees.py descarga las órdenes archivadas. Finalmente python -B informe.py reconstruye CSV, parámetros, verificaciones e informe. criterios.md fija los supuestos. tramos.csv facilita la auditoría de cotizaciones y operaciones.csv muestra exposición, capital, estado y costes por señal. pareadas.csv identifica las señales de cada comparación.',
'[Backtest QC del diagnóstico](https://www.quantconnect.com/project/'+str(load('project.json'))+'/'+load('backtest.json')['backtestId']+') · [Datos de cotización ETF en QC](https://www.quantconnect.com/docs/v2/cloud-platform/datasets/quantconnect/us-equities)']
(r/'INFORME.md').write_text('\n\n'.join(lines)+'\n',encoding='utf8')

