from auditoria import *
def tab(t):
    return '\n'.join('| '+' | '.join(map(str,r))+' |' for r in [list(t.columns),['---']*len(t.columns)]+t.values.tolist())
def money(x):
    return '—' if pd.isna(x) else ('0,00' if abs(x)<.001 else f'{x:+.2f}'.replace('.',',').replace('-','−'))
def get(name):return pd.read_csv(D/(name+'.csv'))
def main():
    rec=get('corridas')
    v=load(D/'veredicto.json')
    ops=get('operaciones')
    eq=get('equivalencia')
    av=get('disponibilidad')
    pred=get('errores')
    dec=get('decisiones')
    econ=get('economia')
    ci=get('intervalos').copy()
    s=econ[['metodo','n','gana','2022','2023','neto','peor','vs_V3B','tension','por_contrato','sin_mejor']].copy()
    for k in s.columns[3:]:s[k]=s[k].map(money)
    s.columns=['Método','Operaciones','Ganadas','2022','2023','Neto','Peor','Δ vs V3+B','Estrés','Estrés por contrato','Sin mejor']
    links=[]
    for r in rec.to_dict('records')+[dict(metodo=t,**load('referencia/'+t+'.id.json')) for t in ('MEM','BASE','V3','VAL')]:
        pid=r['projectId'];bid=r['backtestId']
        links.append(f"* {r['metodo']} · proyecto {pid} · [{bid}](https://www.quantconnect.com/project/{pid}/{bid})")
    for c in ('delta','inf','sup'):ci[c]=ci[c].map(money)
    rows=[]
    for k in TAGS:
        z=ops[ops.metodo==k]
        t=dec[dec.metodo==k]
        r=rec[rec.metodo==k].iloc[0]
        rows.append([k,len(z),int((z.n>1).sum()),int((t.candidato!='CASH').sum()),int(r.falla_final+r.sin_entrada),int(r.retrasos),int(r.ordenes),int(r.residuo)])
    sz=pd.DataFrame(rows,columns=['Método','Entradas','Varias unidades','Selecciones','Fallos al entrar','Retrasos','Órdenes','Unidades finales'])
    contrib=ops.groupby(['metodo','inst']).agg(entradas=('i','size'),unidades=('n','sum'),neto=('neto','sum'),peor=('neto','min')).reset_index()
    for k in ['neto','peor']:contrib[k]=contrib[k].map(money)
    change=get('atribucion')
    change=change[change.contra.isin(['V3B','MEM','EQ','FAM'])].copy()
    change.delta=change.delta.map(money)
    ok=eq[eq.motivo=='ok']
    text=f"""# Matrix · igualar la exposición y separar el aprendizaje

Ensayo retrospectivo 2022–2023, 501 sesiones, 63 señales H123M, 54 que pasan el filtro original E. Cada cartera comienza con 10.000 USD. Todos los importes son dólares acumulados en dos años. El efectivo rinde cero por supuesto y no tiene operación perdedora. Los costes son simulados. No corresponde a una cuenta real ni a una validación en fechas nuevas.

{tab(s)}

V3B es la intersección de las ocho operaciones de V3 que pasaron el filtro de valoración, reconstruida a partir de pruebas anteriores. BASE corresponde al antiguo selector que aprendía solo de operaciones ejecutadas. MEM es el control del experimento factorial y aprende también de las rechazadas. EQ cambia respecto de MEM el tamaño y la factibilidad, FAM separa el modelo en seis familias y MIX aplica ambos cambios. Mismos datos y objetivo de predicción en los tres casos. Ver [protocolo previo](../PROTOCOLO.md).

Cumplen todos los criterios económicos escritos antes de correr las pruebas: {', '.join(k for k in TAGS if v[k]) or 'ninguna variante nueva'}. El protocolo exige superar V3, V3B y efectivo en cada año y bajo estrés, al menos 12 entradas y beneficio sin la mejor operación.

## Lectura de los resultados

La separación por familia con una unidad (FAM) mejora el neto frente al aprendizaje conjunto en 206,48 USD. De los 142 USD finales, 123 proceden de siete opciones ATM del día y 19 de ocho semanales. En estrés esos grupos dejan 94 USD y −52,50 USD. Son desgloses posteriores a la medición. La operación del 2 de febrero de 2023 en META aportó 153 USD por sí sola. La mayor pérdida individual fue de 97 USD tanto el 6 de junio como el 5 de julio de 2023 en META.

El modelo por familia reduce el error cuadrático del retorno unitario frente a MEM en un 5,54 % en 2022 y un 2,67 % en 2023. El Brier para pérdidas grandes disminuye un 4,52 % y un 2,87 %, respectivamente. Son reducciones relativas de error, no puntos de acierto ni probabilidades de ganar dinero.

La variante de exposición equivalente con modelo conjunto (EQ) obtuvo 38 USD al punto medio. La horquilla consumió 57 y las comisiones otros 22. El vertical de crédito de SPY del 10 de agosto de 2023, con dos unidades, perdió 108 USD netos. Las otras nueve entradas fueron de una unidad cada una.

En la combinación MIX, 14 operaciones son idénticas a FAM. La única diferencia fue SPY el 10 de agosto de 2023. Una call ATM 0DTE de 98 USD de prima perdió 74 USD. Dos verticales semanales de crédito con 686 USD de pérdida contractual máxima conjunta perdieron 108 USD. La sensibilidad inicial era 48,34 frente a 45,75 acciones equivalentes. La similitud de delta no igualó el riesgo de pérdida. La comparación entre ambas variantes depende de esa única sustitución.

FAM obtuvo 71 USD más que V3B y sufrió una peor pérdida individual 35 USD mayor. El intervalo pareado mensual de esa diferencia económica va de aproximadamente −406 a +636 USD. La incertidumbre abarca ambos signos. La evidencia permite priorizar FAM para una prueba fuera de muestra, manteniendo V3B como control y sin sustituirlo en operación.

## ¿Qué exposición se consiguió?

La delta firmada agregada equivale aproximadamente al número de acciones sensibles al mismo movimiento pequeño. Se usa el punto medio para estimarla y las puntas para operar. El objetivo es la opción original en cada fecha. La banda relativa ±20 % se exige al seleccionar y al ejecutar. No iguala gamma, vega, pérdida extrema o liquidez. En acciones el techo nominal anterior puede impedir el tamaño equivalente y en opciones la indivisibilidad puede eliminar alternativas enteras.

A las 10:31 hay {len(eq)} alternativas con datos y coste unitario admisible en fechas que superaron E a las 10:31. De ellas {len(ok)} caben en la banda y los límites. En las 54 fechas confirmadas de E, {int(((dec.metodo=='EQ')&(dec.filtro=='ok')&(dec.equiparables>0)).sum())} tienen al menos una alternativa dimensionable a las 10:31. La cantidad se congela y se comprueba de nuevo a las 10:32. Las 46 alternativas en acciones habrían requerido al menos 3.760,78 USD de nocional para entrar en la banda, frente a un tope máximo de 942 USD. Las 21 alternativas ITM restantes no entraron en la banda con contratos enteros. Por eso se prueba a la vez un cambio de tamaño y de elegibilidad. La tabla de disponibilidad cuenta opciones de elección, no operaciones independientes. La columna band indica imposibilidad por indivisibilidad, cap por capital o exposición, depth por tamaño de cotización, delta y target por sensibilidad no verificable, ok por admisibilidad.

{tab(av)}

{tab(sz)}

{tab(contrib)}

Compras al ask y ventas al bid del minuto, con un dólar por orden y pata. El estrés añade otra comisión y media horquilla en cada extremo. La columna adicional de estrés cobra dos dólares por contrato por pata y extremo en vez de dos por orden, con la misma penalización de horquilla. La simulación no garantiza ejecución simultánea ni préstamo de títulos para cortos. Peor significa el mínimo neto de una posición cerrada completa, no drawdown de cartera.

## Aprendizaje y atribución

El error cuadrático (mse) se refiere al retorno neto por capital unitario y el Brier a la probabilidad de perder al menos la mitad. Menor es mejor. Se entrena en 2021 y se reajusta trimestralmente con observaciones ya cerradas, dando igual peso a cada fecha. Los desenlaces de las rechazadas no son ganancias. Se contrasta sobre 263 alternativas que comparten solo 54 fechas. FAM y MIX tienen el mismo pronóstico por unidad, al igual que MEM y EQ.

{tab(pred.round(7))}

Se cumple la mejora simultánea exigida en ambos errores y años: {'sí' if v['mejora_prediccion'] else 'no'}. Para medir el aprendizaje familiar a igual tamaño se compara FAM con MEM y MIX con EQ. Para medir el tamaño, EQ con MEM y MIX con FAM. Diferencias netas e intervalos descriptivos del 95 % por 10.000 remuestreos emparejados de los 24 meses completos.

{tab(ci)}

{tab(change)}

## Evidencia

{chr(10).join(links)}

[Órdenes agrupadas por operación](operaciones.csv) · [Decisiones y delta](decisiones.csv) · [Alternativas](equivalencia.csv) · [Atribución](cambios.csv) · [Meses](mensual.csv) · [Ejecuciones y hashes](corridas.csv)
"""
    (D/'INFORME.md').write_text(text,encoding='utf8')
if __name__=='__main__':main()


