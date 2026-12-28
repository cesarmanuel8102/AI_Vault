from prep import *
import pandas as pd
d=Path('resultado')
def data(f):return pd.read_csv(d/(f+'.csv'))
r=data('corridas').set_index('arm')
s=data('economia').set_index('arm')
y=data('anual')
a=data('atribucion')
c=data('intervalos')
v=js(d/'veredicto.json')
assert not any(v.values())
g=data('grupos_economia')
lines=[]
def add(x):lines.append(x)
def table(head,rows):
    add('| '+' | '.join(head.split('/'))+' |')
    add('|'+'---|'*len(head.split('/')))
    for row in rows:add('| '+' | '.join(map(str,row))+' |')
    add('')
def usd(n):
    return f'{n:+.2f}'.rstrip('0').rstrip('.') if abs(n)>.0001 else '0'
def link(k):
    x=r.loc[k]
    return f'[{k}](https://www.quantconnect.com/project/{x.proyecto}/{x.backtestId})'
add('# Matrix 0DTE · ¿Cuánto cuesta ejecutar la señal?\n')
add('**2 de enero de 2024 a 24 de diciembre de 2026 · 749 sesiones · USD 10.000 por alternativa · un contrato por posición.** Cifras acumuladas en USD simulados. Efectivo sin intereses.\n')
b=s.loc['BOTH']
add(f'El filtro de liquidez a mercado deja **+470 USD**, mejora 2.616 USD frente al screener y pierde 149 USD en 2026. Usar límites además del filtro cambia el resultado en **{usd(b.neto-470)} USD**. Ninguna variante cumplió todas las condiciones fijadas antes de medir.\n')
add('## Resultados de QuantConnect LEAN\n')
table('QC/Intentos/Compras canceladas/Cerradas/Ganadoras/Ventas forzadas/Neto/Δ vs SCAN/Peor/Sin la mejor/Estrés',[[link(k),int(r.loc[k].intentos),int(r.loc[k].canceladas),int(z.n),int(z.ganan),int(r.loc[k].forzadas),*[usd(x) for x in [z.neto,z.vs_SCAN,z.peor,z.sin_mejor,z.tension]]] for k,z in s.iterrows()]+[['Efectivo',0,0,0,0,0,0,'+2146','—',0,0]])
add('SCAN es el screener de referencia. LIQ aplica el filtro y cruza a mercado. LIM mantiene los intentos de SCAN y envía límites. BOTH envía límites en los intentos de LIQ. Todas las cuentas terminan sin posiciones ni órdenes abiertas. Peor significa resultado neto de una operación cerrada.\n')
table('Método/2024/2025/2026 parcial/Peor fecha/Contrato',[[k,*[usd(q.neto)+' ('+str(q.n)+')' for q in y[y.arm==k].itertuples()],z.fecha_peor,z.contrato_peor] for k,z in s.iterrows()])
add('Cada año muestra neto y número de operaciones. La medida de estrés añade USD 1 por cada ejecución y media horquilla adicional por cada extremo en su barra de ejecución, sobre el precio efectivamente simulado. Las compras canceladas se conservan con resultado cero. No hay intereses ni rentabilidad sobre el efectivo ocioso.\n')
add('## Dónde se pierde dinero\n')
add(f'El control {link("AUD")} reproduce las 296 ejecuciones históricas. En SCAN el cambio teórico entre puntos medios suma +1.832,50. Cruzar las puntas resta 3.682,50 y las comisiones 296. De ese cruce, 3.460 USD se concentran en 136 extremos con horquilla superior a diez centavos. En 68 de 71 entradas anchas y 64 de 65 salidas anchas persiste en cuatro o más de las siete barras examinadas. Las dos barras posteriores solo se usan para el diagnóstico.\n')
add('AMZN, call 265 del 29 de abril de 2026, muestra 2,70/6,70 a las 10:32 y 2,13/6,30 a las 11:32 ET. Se pierden 459 USD, incluidos 408,50 de cruce y 2 de comisión. Ninguna de las 14 barras de las dos ventanas muestra volumen negociado. Las barras agregadas no permiten distinguir por sí solas entre datos anómalos y falta de contrapartida.\n')
add('En LIQ el cambio a puntos medios cae a +735. El coste de cruzar baja a 155 y las comisiones a 110. De la mejora de 2.616, evitar 93 operaciones explica 2.569 y cambiar de contrato en cinco fechas explica 47. Las otras 50 operaciones son idénticas. La evidencia favorece controlar fricción. La predicción direccional no se modificó.\n')
table('Primer motivo atribuido a la exclusión/Excluidas/Ganadoras excluidas/Neto anterior',[[{'abs':'Ancho absoluto','jump':'Salto de ancho','cost':'Pronóstico insuficiente frente al coste'}[q.motivo],q.n,q.ganadoras,usd(q.neto)] for q in data('excluidas').itertuples()])
add('Los motivos se registran en secuencia por candidato y el motivo final por sesión puede corresponder al contrato alternativo. Las tres exclusiones por salto de anchura sumaban +381. Es una observación posterior sobre tres casos, insuficiente para suprimir esa regla.\n')
add('## Órdenes limitadas y selección adversa\n')
for k,ref in [('LIM','SCAN'),('BOTH','LIQ')]:
    u=a[(a.arm==k)&(a.ref==ref)].set_index('tipo')
    f=u.loc['mismo']
    w=u.loc['omitida']
    h=data('cambios')
    h=h[(h.arm==k)&(h.ref==ref)&(h.tipo=='omitida')]
    add(f'**{k} frente a {ref}.** En los {int(f.n)} contratos ejecutados, la entrada aporta {usd(f.efecto_entrada)} y la salida {usd(f.efecto_salida)}. Los {int(w.n)} que no se compraron incluían {int((h.antes>0).sum())} ganadores y habrían dejado {usd(w.previo)}. Diferencia total de {usd(s.loc[k].neto-s.loc[ref].neto)}.\n')
add('La diferencia de −406 entre BOTH y LIQ se explica por −164 de oportunidades perdidas y −242 al ejecutar los contratos comunes. Para las órdenes limitadas, el modelo de ejecución exige atravesar estrictamente el límite con la punta contraria al cierre de una de las dos barras siguientes, con tamaño positivo. Imputa el precio límite. Si la venta falla, cancela y cruza al primer bid admisible. Este supuesto de cola es una simulación. Los cierres por minuto omiten cruces intrabar, el precio real puede diferir y el mercado a las 10:32 se simula sobre la misma barra de revalidación. La diferencia también refleja demora y selección de qué contratos se ejecutan.\n')
add('## Concentración e incertidumbre\n')
table('Método/Fechas principales · neto (n)/Fechas añadidas · neto (n)',[[k,*[usd(q.neto)+' ('+str(q.n)+')' for q in g[g.arm==k].itertuples()]] for k in s.index])
add('En las fechas añadidas por el screener, LIQ deja +515 en 2024, +310 en 2025 y +4 en 2026. En ese último tramo son ocho operaciones y bajo estrés dejan −41,50. En la cartera LIQ completa, el put de QQQ del 9 de junio de 2026 aporta +415. Si se elimina, quedan +55 en casi tres años. Los subgrupos se examinaron tras medir, sin crear una nueva estrategia.\n')
table('Variante/Referencia/Δ neto/Inferior 95 %/Superior 95 %',[[q.arm,q.ref,usd(q.delta),usd(q.inf),usd(q.sup)] for q in c.itertuples()])
add('LIQS y LIQP desglosan LIQ en fechas adicionales y principales. Intervalos descriptivos de la diferencia acumulada por remuestreo pareado de 36 meses con reemplazo, incluidos meses sin operaciones y diciembre de 2026 parcial. Se usan 10.000 repeticiones y semilla 20261227. Reutilizar años conocidos, seleccionar tras observar AMZN y probar varios métodos limita la inferencia sobre el futuro.\n')
add('## Alcance y trazabilidad\n')
add('LEAN comienza en noviembre de 2020 para acumular antecedentes y entrenar. La primera fecha evaluada es el 2 de enero de 2024. El CAGR global que presenta la plataforma incluye años previos sin operar. Aquí se comparan los saldos durante las 749 sesiones de evaluación. Se mantiene la dirección de Matrix, el mismo límite previo de prima y el mismo horizonte H3. El disparador favorable se mide desde las 10:32 ET y se pide la salida en la barra siguiente o desde las 11:32. Son 105 fechas principales y 644 adicionales, con hasta una elección diaria entre doce subyacentes. LIQ evalúa a las 10:31 y revalida a las 10:32. Exige tamaño en ambas puntas, horquilla ≤0,10 y ≤5 % del punto medio, volumen negociado en ambas barras, estimación neta superior a una horquilla completa más dos dólares y estabilidad del ancho. Ver PROTOCOLO.md para las reglas completas.\n')
add('El archivo corridas.csv vincula proyectos, backtests y hashes de código. eventos.csv y operaciones.csv concilian cantidades, precios, comisiones y saldos con QC. En cancelaciones LEAN reemplazó la etiqueta por el motivo. Se recuperó la correspondencia por la fecha ET única y el identificador exacto del contrato, comprobando hora y cotización de la orden contra su referencia. Los JSON originales permanecen intactos. Los meses, señales, alternativas, rechazos y ventanas de cotizaciones se incluyen en los CSV adyacentes.\n')
add('SHA-256 del protocolo '+sha('PROTOCOLO.md'))
(d/'INFORME.md').write_text('\n'.join(lines)+'\n',encoding='utf8')


