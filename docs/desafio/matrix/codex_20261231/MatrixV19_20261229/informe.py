from auditar19 import *
def load(f):return pd.read_csv(D/(f+'.csv'))
def table(x,labs):
    def fmt(v):
        if isinstance(v,str):return v
        if pd.isna(v):return '—'
        return ('%.2f'%v).rstrip('0').rstrip('.').replace('.',',').replace('-','−')
    return '\n'.join(['| '+' | '.join(labs.values())+' |','|'+'|'.join(['---']+['---:']*(len(labs)-1))+'|']+['| '+' | '.join(fmt(t[k]) for k in labs)+' |' for _,t in x.iterrows()])
def make():
    q,rt=check()
    r,mar,ci,op,ann,attr,assets,contracts=[load(x) for x in ['resumen','marginal','intervalos','operaciones','anual','atribucion','activos','contratos']]
    text=[]
    add=text.append
    add('# Matrix V19 · Más oportunidades, diversificación, tamaño y horario')
    add(f"[QC · simulación](https://www.quantconnect.com/project/{q['projectId']}/{q['backtestId']}) · [Dictamen posterior](../DICTAMEN.md) · [Debate previo](../COMITE.md) · [Protocolo](../PROTOCOLO.md)")
    add('V17 conserva al titular y veta calls directas que se deterioran entre 10:28 y 10:31. V18-H4 añade el segundo puesto, sin promoverlo si se rechaza el titular. Las 15 variantes se aplican sobre V18-H4. Las etiquetas H1 a H4 de esta tabla corresponden exclusivamente a V19.')
    add('1. **H1 · Más puestos.** Congela hasta cuatro del ranking suplementario TRES a las 10:31 y exige igual hora de entrada que el titular. El tercer y cuarto puesto no sustituyen al titular.\n2. **H2 · Diversificación.** Veta secundarios del mismo sector histórico o con correlación absoluta de 0,70 o más con alguno ya admitido, sobre 20 rendimientos diarios previos. Si falta historia sincronizada se excluye el secundario. Los ETF no reciben sector ficticio.\n3. **H3 · Tamaño.** Tras reservar una unidad por entrada, permite como máximo un contrato extra al día para la compra de mayor margen esperado positivo, descontando el ancho y 2 USD. Se exige profundidad en ambas puntas y volumen para dos en las dos comprobaciones previas. La salida del segundo espera un bid válido posterior si no hay dos disponibles.\n4. **H4 · Mediodía.** Recalcula TRES en los candidatos suplementarios a las 12:31 usando el impulso 11:30–12:30, preserva el gap de apertura y aplica las mismas reglas con dos horas de desplazamiento. Los activos ya comprados se excluyen sin sustituirlos.')
    add(f"Se evaluaron 1.251 sesiones desde enero de 2022 al 28/12/2026. Entrenamiento anterior. Se usan los 1.174 días de señal de la cinta, con {rt['pm19']} sesiones aptas por horario para la segunda ventana y {rt['rankpm']} con ranking de mediodía. La independencia temporal no queda demostrada. Sin NVDA se descarta la ventana cuando es titular o su puesto cuando es secundario. Los ETF pueden incluirla. Las comparaciones usan precios históricos simulados y no requieren conexión al broker.")
    add('Cuenta de 10.000 USD por variante. Prima diaria limitada por la cinta sin reutilizar desembolsos. Una entrada es un activo y señal, con uno o dos contratos. Neto en USD acumulado por el periodo, al ask para entrar, al bid para salir y con 1 USD de comisión por lado y contrato. Estrés añade otro dólar y media horquilla por lado. Efectivo a 0. Δ op. es la diferencia de conteos. La atribución por identificador distingue entradas nuevas de eliminadas. Peor agrupa contratos de una señal. Día suma todos los cierres de esa jornada. DD desde el máximo al cierre, partiendo del capital inicial. No mide el mínimo intradía.')
    for u in U:
        add('## '+u.capitalize()+' NVDA')
        x=r[r.uni==u].copy()
        add(table(x,dict(metodo='Variante',n='Op.',unidades='Contratos',op17='Δ op. 17',op18='Δ op. 18',neto='Neto',vs17='Δ USD 17',vs18='Δ USD 18',estres='Estrés',peor='Peor',peor_dia='Día',dd='DD',dd_pct='DD %')))
        add('### Qué produjo la diferencia frente a V18-H4')
        a=attr[(attr.uni==u)&(attr.vs=='V18-H4')&attr.maskid.isin([1,2,4,8,15])]
        add(table(a,dict(metodo='Regla',nuevas='Nuevas',nuevas_ganan='Nuevas ganan',neto_nuevas='Neto nuevas',omitidas='Omitidas',sacrificadas='Ganadoras perdidas',neto_omitido='Neto omitido',cambio_comunes='Δ en comunes',delta='Δ total')))
        add('La diferencia se obtiene sumando el neto de las entradas nuevas y el cambio de tamaño en las comunes, y restando el neto de las omitidas. Se conserva la señal con el mismo identificador incluso si cambia su cantidad.')
        add('### Prima, tamaño y concentración')
        a=x[x.maskid.isin([-1,0,1,2,4,8,15])]
        add(table(a,dict(metodo='Variante',total_prima='Primas acumuladas',prima_max='Prima máx. día',por_prima='Neto / prima %',nvda='Prima NVDA %',hhi='HHI',extras='Extras',neto_extra='Neto extras',parciales='Salidas partidas',tardes='Entradas PM',neto_pm='Neto PM')))
        add('HHI es la suma de las participaciones de prima por activo al cuadrado. Mayor valor indica más concentración. Neto por prima usa primas acumuladas, no patrimonio. Las últimas cuatro columnas pueden coincidir en un contrato adicional de mediodía, por lo que no se deben sumar.')
        add('### Aporte marginal')
        ls=[]
        for rule,t in mar[mar.uni==u].groupby('regla'):
            ls.append(dict(h=rule,win=(t.delta>0).sum(),tie=(t.delta==0).sum(),loss=(t.delta<0).sum(),low=t.delta.min(),high=t.delta.max(),stress=(t.delta_estres>0).sum(),ok=(t.sin_mejor_estres>0).sum()))
        add(table(pd.DataFrame(ls),dict(h='Regla',win='Mejor',tie='Igual',loss='Peor',low='Mínimo Δ',high='Máximo Δ',stress='Mejor estrés',ok='Mejor estrés sin mejor día')))
        add('Cada fila compara los ocho pares de variantes que se diferencian solo en esa regla. No son muestras independientes.')
        add('### Incertidumbre del incremento respecto a V18-H4')
        a=ci[(ci.uni==u)&ci.maskid.isin([1,2,4,8,15])]
        add(table(a,dict(metodo='Regla',variable='Coste',total='Δ',sin_mejor='Sin mejor día',meses_cambio='Meses con Δ',ic025='Inf. 95 %',ic975='Sup. 95 %',sim_inf='Inf. simultáneo',sim_sup='Sup. simultáneo')))
        add('### Resultados anuales en USD')
        tab=ann[(ann.uni==u)&ann.maskid.isin([-1,0,1,2,4,8,15])].pivot(index='metodo',columns='year',values='neto').reset_index()
        add(table(tab,{k:str(k) for k in tab.columns}))
    add('## Reproducibilidad')
    add(f"QC ejecutó con órdenes de LEAN la combinación completa con NVDA. Las demás carteras se calcularon dentro del algoritmo sobre la misma secuencia de datos. Se verificaron sus {q['statistics']['Total Orders']} órdenes simuladas por contrato, cantidad, hora, precio, lado y comisión. Saldo {rt['Equity']}, comisiones {rt['Fees']}. Sin órdenes ni posiciones finales. Se cotejaron las 288 candidatas titulares y 202 segundas de V18, junto con ambas referencias monetarias, y se conciliaron unidades, beneficio y peor unidad para las 34 carteras. La salida de texto se contrastó por su longitud y por la huella publicada cuando estuvo disponible o por doble lectura. SHA-256 local de la traza {sha('V19.datos')}.")
    add('La tabla de candidatas contiene todas las referencias de V18. Para las candidatas nuevas retiene solo los turnos donde un titular habría podido pasar el filtro inicial. El contador de turnos de mediodía con ranking incluye también los que no podían pasar. Los datos de minuto no prueban el orden intraminuto de llegada de la orden y el precio.')
    add('Intervalos por remuestreo conjunto de 60 meses con ceros, último mes parcial, 50.000 réplicas, semilla 172912. El percentil 95 del máximo absoluto estandarizado ajusta conjuntamente quince variantes, dos universos y dos costes. No corrige las versiones previas ni garantiza generalización. Contraste primario de la combinación completa frente a V18-H4. Los demás resultados son exploratorios.')
    add('[Resumen](resumen.csv) · [Atribución](atribucion.csv) · [Marginales](marginal.csv) · [Intervalos](intervalos.csv) · [Contratos](contratos.csv) · [Operaciones](operaciones.csv) · [Días](diario.csv) · [Años](anual.csv) · [Activos](activos.csv) · [Candidatas](candidatas.csv) · [Filtros](filtros.csv) · [Algoritmo](../V19.py) · [Reglas](../mf_signals_v19.py) · [Auditoría](../auditar19.py) · [ID y hashes](../V19.id.json)')
    (D/'INFORME.md').write_text('\n\n'.join(text)+'\n',encoding='utf8')
if __name__=='__main__':make()

