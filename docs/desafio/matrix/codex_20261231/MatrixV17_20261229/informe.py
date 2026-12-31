from auditar17 import *
def table(x,labels):
    def fmt(v):
        if isinstance(v,str):return v
        if pd.isna(v):return '—'
        return ('%.2f'%v).rstrip('0').rstrip('.').replace('.',',').replace('-','−')
    hdr=['| '+' | '.join(labels.values())+' |','|'+'|'.join(['---']+['---:']*(len(labels)-1))+'|']
    return '\n'.join(hdr+['| '+' | '.join(fmt(t[k]) for k in labels)+' |' for _,t in x.iterrows()])
def load(k):return pd.read_csv(D/(k+'.csv'))
def make():
    q,rt=check()
    sums,contrast,books,paths,prs,ops=[load(k) for k in ('resumen','contraste','libros','trayectoria','pares','oportunidades')]
    text=[]
    add=text.append
    add('# Matrix V17 · Qué hacer cuando falla una señal del Scanner')
    add(f"[Backtest en QuantConnect](https://www.quantconnect.com/project/{q['projectId']}/{q['backtestId']}) · [Protocolo](../PROTOCOLO.md) · [Decisión previa del juez](../JUEZ.md) · [Conclusión](../DICTAMEN.md)")
    add('## Pregunta y comparación')
    add('Una call pierde valor tanto en una caída como en una pausa. ¿La alarma permite comprar rentablemente la put contraria o solo evitar la compra original? El defensor señala la oportunidad de capturar la primera caída. Estadística exige superar a quedarse en efectivo. Microestructura advierte del coste de cruzar las puntas y riesgo exige comprobar un minuto de latencia. [Fiscal](../Debate_H1.md) · [Defensa](../Debate_H2.md) · [Objeción](../Debate_H3.md) · [Ejecución](../Debate_H4.md).')
    add('Se evaluaron 1.251 sesiones de 2022 a 28/12/2026, con entrenamiento previo y 1.174 señales de partida. USD acumulados por cuenta de 10.000, un contrato 0DTE como máximo al día, entrada al ask y salida al bid con 1 USD por lado. Bajo estrés se añade 1 USD y media horquilla por lado. El efectivo rinde cero. DD es la mayor caída desde máximo de saldo al cierre, no mide la pérdida intradía. Retirar NVDA excluye sus fechas sin reemplazo. Los ETF pueden seguir expuestos a la compañía.')
    add('Una alarma significa que de 10:28 a 10:31 ET el subyacente fue contra la dirección de la entrada. Las estrategias cambian solo las alertas correspondientes. Los rescates son entradas de la base que requieren confirmación a las 10:37. Para esperar se exige liquidez en 10:37 y 10:38. Para la put contraria se elige el strike ATM a las 10:30, con liquidez en 10:31 y 10:32. Se conserva el disparador de salida de V14-E orientado al lado comprado. Al no activarse, se busca la primera cotización válida desde las 11:32. Ningún cierre se ha completado con un precio inventado.')
    add('1. **Cancelar** omite la call directa alertada. La expansión aumenta la preselección suplementaria de 5 acciones y 5 ETF a 10 y 10, con el mismo núcleo y ranking.\n2. **Reanudar** exige que la put directa alertada recupere la tesis bajista a las 10:37 para entrar a las 10:38. VetarPut cancela y DemorarPut espera hasta 10:38 sin exigir ese movimiento.\n3. **Esperar** exige avance y volumen de la call alertada antes de entrar a las 10:38. **Invertir** compra la put contraria a las 10:32. Call33 y Put33 retrasan la entrada un minuto con revalidación.\n4. **Persistir** omite el rescate de put si el movimiento adverso sigue presente a las 10:37 frente a las 10:28. PersistirAmbos extiende la regla a rescates de calls.')
    add('Una ganadora sacrificada es una operación positiva de V14-E que pasa a efectivo o a un resultado no positivo. La columna «Omit.» identifica las que pasan a efectivo. «Recup.» cuenta pérdidas que pasan a ganancias. Las filas son alternativas excluyentes. No se suman entre sí.')
    for lista,title in [('ORI','original'),('AMP','ampliada')]:
        add('## Preselección '+title)
        y=ops[ops.lista==lista]
        add(f"{len(y)} candidatas seleccionadas a las 10:31. {sum(y.b=='-')} no revalidaron a las 10:32 y {sum((y.b!='-')&(y.base==0))} no completaron el requisito de rescate. Quedan {sum(y.base)} operaciones base.")
        for g,subtitle in [('all','Con NVDA'),('ex','Sin NVDA')]:
            add('### '+subtitle)
            x=sums[(sums.lista==lista)&(sums.universo==g)]
            add(table(x,dict(metodo='Método',n='Op.',neto='Neto',dif='Δ base',estres='Estrés',peor='Peor',dd='DD',dd_pct='DD %',sacrificadas='Sacrif.',omitidas='Omit.',recuperadas='Recup.')))
            v=contrast[(contrast.lista==lista)&(contrast.universo==g)]
            add('Solo en calls directas con alarma, frente a efectivo en esas mismas fechas. Incluye alertas sin ejecución a cero. Los intervalos del 95 % se calculan por meses.')
            add(table(v,dict(metodo='Alternativa',alertas='Alertas',ejecutadas='Op.',gana='Gana',pierde='Pierde',neto='Neto',estres='Estrés',peor='Peor',sin_mejor='Sin mejor',IC025='Inf.',IC975='Sup.',estres025='Inf. estrés',estres975='Sup. estrés')))
        x=books[(books.lista==lista)&(books.universo=='all')&(books.metodo=='V14-E')]
        add('### Trayectoria del subyacente')
        add('Directas con y sin alarma, incluyendo NVDA. Las medias están en puntos básicos desde el cierre de 10:32 hasta cierre de 10:38 y medio cotizado de 11:32. Los signos describen al subyacente. El neto corresponde a la opción con su propia salida.')
        v=paths[(paths.lista==lista)&(paths.universo=='all')&(paths.S==1)&(paths.muestra=='todas')]
        add(table(v,dict(original='Lado',alerta='Alarma',n='Número',ganan='Ganan',neto='Neto',n38='Obs. 38',cae38='Caídas',pb38='pb a 10:38',n1132='Obs. 11:32',pb1132='pb a 11:32')))
        if lista=='AMP':
            z=x[x.nueva==1]
            add(f'Hay {len(z)} operaciones sin coincidencia exacta de fecha, activo, sentido y strike en la base original. Pueden reemplazar operaciones del mismo día. Su neto aislado de {z.neto.sum()} USD no representa el incremento de cartera.')
        s=prs[(prs.lista==lista)&(prs.universo=='all')]
        for lado in ['call','put']:
            z=s[s.tipo==lado]
            if len(z):
                add(f"{lado.capitalize()} · {len(z)} alertas con control del mismo ticker y lado, emparejado por movimiento desde apertura hasta 10:28 más cercano. Medias a 10:38 de {z.ret38.mean():.1f} pb en las alertas y {z.ret38_c.mean():.1f} pb en los controles. Hay {z.control.nunique()} fechas de control distintas. Comparación descriptiva con reposición y sin restricción temporal, ajena a la selección de operaciones.")
    add('## Auditoría y límites')
    add(f"LEAN ejecutó Invertir con NVDA en la lista original. Se verificaron las {q['statistics']['Total Orders']} órdenes simuladas por contrato, tipo, sentido, cantidad, precio, hora y comisión. Saldo {rt['Equity']}, comisiones {rt['Fees']}, sin órdenes pendientes ni posiciones finales. Los demás resultados son libros paralelos calculados en LEAN. La API no devolvió hash0 ni hash1. Se verificó por separado y en conjunto la igualdad de las dos descargas, sus índices, las longitudes publicadas y las huellas SHA-256 locales abreviadas {sha('V17.0.datos')[:16]} y {sha('V17.1.datos')[:16]} y se cotejaron 44 resúmenes de número, neto y peor cierre. Las 288 observaciones originales, alertas y cotizaciones de referencia coinciden con V16.")
    add('Se remuestrearon conjuntamente los 60 meses, incluidos los meses sin operaciones y diciembre de 2026 parcial, en 50.000 repeticiones con semilla 172912. El contraste principal es Invertir menos Cancelar en el universo original incluyendo NVDA. Las demás pruebas son exploratorias. El historial se reutilizó para descubrir la regla de calls y los dos universos se solapan. La valoración al cierre del mismo minuto no demuestra prioridad en la cola ni que sobreviva a la latencia. Esta prueba no valida rentabilidad futura.')
    add('[Resumen](resumen.csv) · [Solo alertas de calls](contraste.csv) · [Detalle por fecha y método](libros.csv) · [Oportunidades y descartes](oportunidades.csv) · [Años](anual.csv) · [Símbolos](por_activo.csv) · [Trayectorias](trayectoria.csv) · [Controles](pares.csv) · [Código](../V17.py) · [Reglas](../mf_signals_v17.py) · [Conciliación](../auditar17.py) · [Identificadores y SHA](../V17.id.json)')
    (D/'INFORME.md').write_text('\n\n'.join(text)+'\n',encoding='utf8')
if __name__=='__main__':make()

