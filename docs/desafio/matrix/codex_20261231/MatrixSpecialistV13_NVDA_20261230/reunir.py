from prep import *
import pandas as pd
R=Path('resultado')
def file(tag,c):return pd.read_csv(R/tag/(c+'.csv'))
assert js('ANT.id.json')['modules']==js('V13.id.json')['modules']
# Descriptive distributions, no strategy selection.
d=pd.concat([file(t,'distribuciones').assign(ventana=t) for t in ['ANT','V13']])
d.to_csv(R/'distribuciones_ambos.csv',index=False)
gt=[]
for t in ['ANT','V13']:
    tab=file(t,'puerta')
    gt.append(tab.groupby('modelo').cumple.all().rename(t))
g=pd.concat(gt,axis=1);g['ambos']=g.all(axis=1)
g.to_csv(R/'decision.csv')
assert len(g)==30
doc=f"""# Matriz especialista V13 · NVDA

30 de diciembre de 2026 · Dos simulaciones históricas de opciones en QuantConnect · Capital inicial de 10.000 USD en cada cartera · Neto en USD acumulado. Las ventanas son independientes en contabilidad. No se encadenan ni se anualizan.

{read('LECTURA.md')}

## Dictamen independiente

{read('JUEZ.md')}

[Protocolo anterior a las corridas](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Revisión técnica](../REVISION.md) · [Fuentes y limitaciones](../FUENTES.md) · [Decisión en ambas ventanas](decision.csv) · [Distribuciones de variables](distribuciones_ambos.csv)

## Cómo leer la prueba

Las carteras F usan oportunidades V5-B y las T usan V10-C, que ya lleva un filtro de cola anterior. Las letras tras el guion designan los nuevos métodos de V13. El porcentaje win es el acierto entre operaciones ejecutadas. DD es máxima caída porcentual de la cuenta entre cierres. Dobles cuenta operaciones cuyo neto superó el desembolso completo con comisión. La referencia de efectivo sin intereses rinde cero.

1. **A.** Recuperar el veto a la entrada de V12. Si ningún plazo tenía neto previsto positivo, no comprar. El cierre de lo aceptado queda a +60.
2. **B.** Ponderar cada ejemplo histórico por la magnitud absoluta de su resultado neto. Una puntuación monetaria inferior a 0,50 veta la entrada. No es una probabilidad calibrada.
3. **C.** Estimar la probabilidad de superar 100 % neto sobre lo pagado. En solitario, aceptar si excede su frecuencia histórica por tipo de opción. En combinación protege grandes pagos potenciales.
4. **D.** Estimar si comprar en el primer minuto deja un neto positivo superior a la mediana de esperar uno a quince minutos. Cada espera preserva el contrato y cierra a los 60 minutos desde la señal desplazada. El modelo puntúa con 30 antecedentes de la misma estructura más cercanos tras estandarizar variables con historia anterior. Se requieren 100 muestras completas de esa clase.
5. **S, salida en sombra.** Solo con datos disponibles en el minuto 59, anticipar si vender en el 60 supera la mediana de los quince minutos siguientes. La etiqueta admite reducir una pérdida. La simulación económica nunca difiere la venta a causa de este indicador.

La combinación requiere mayoría estricta de vetos de A, B y D que formen parte de la variante. C puede salvar una entrada. Si falta un voto necesario, se respeta la entrada de referencia. La cobertura incompleta puede generar una aparente mejora sin que el método haya decidido. Se separan los rescates de la falta de datos.

## Diagnóstico adicional de ordenación

Tras observar que D no aceptó ninguna entrada puntuada en 2022–2026, se añadió una comprobación descriptiva de la puntuación continua. No se modificó ningún umbral ni se repitió el entrenamiento. El AUC estima con qué frecuencia el modelo da mayor puntuación a un caso favorable que a otro desfavorable, contando medio acierto por empate. Un valor de 0,50 equivale a ordenar al azar. La correlación por rangos con el puesto invierte el signo para que positivo signifique mejor posición. Esta comprobación está fuera de las pruebas confirmatorias prerregistradas.

[Ordenación 2022–2026](V13/ordenacion.csv) · [Ordenación 2019–2021](ANT/ordenacion.csv)

## Patrón y validación temporal

Se congelaron los dos programas antes de ejecutar el primero. El conjunto de entrenamiento de los predictores económicos se actualiza al principio de cada trimestre con hasta ocho anteriores, sin etiquetas del trimestre evaluado. NVDA, SPY, QQQ y SMH aportan contexto. D combina 26 variables de precio, opción, noticia, tendencia, volumen y volatilidad. S observa 11 variables distintas. Los ficheros de distribuciones incluyen medias, desviaciones y percentiles 25, 50 y 75 de los casos cubiertos. Se construyeron después para interpretación. No reajustan el modelo.

El bloque de 2019 a 2021 examina transferencia hacia atrás, con calentamiento desde 2017 y observaciones económicas a partir de 2019. El bloque de 2022 a 2026 reproduce las oportunidades conocidas con calentamiento desde 2020. El calentamiento del segundo comparte años con la prueba anterior. Hay predicciones fuera de la muestra de entrenamiento trimestral, pero no existe un periodo futuro inédito. La muestra pequeña y la exigencia de cotizaciones continuas limitan inferencias, especialmente para los máximos. La selección entre versiones previas no queda corregida por los intervalos.

Se efectuaron 50.000 remuestreos de bloques mensuales con reposición, acordando el mismo sorteo para las carteras de cada periodo. Intervalos simultáneos aproximados del 95 % ajustados por el máximo estandarizado de los contrastes de ese periodo. Los cambios Brier requieren 15 meses cubiertos para el intervalo. No se preserva toda la dependencia entre meses sucesivos. Superan la puerta económica de ambas ventanas {int(g.ambos.sum())} de 30 políticas nuevas. Se exige además confirmación prospectiva.

## Qué se ejecutó

Cada backtest calculó 32 cuentas simuladas en LEAN bajo los mismos precios, con cero órdenes nativas. Los saldos provienen del registro interno, verificado de forma independiente a partir de cotizaciones y decisiones. Una estructura simultánea, un contrato por pata. Señal a las 10:15, 12:15 o 14:15 ET, compra al ask en +1, bid conjunto en +60 desde la señal o primera punta válida posterior. Coste supuesto de un dólar por lado y contrato. Bajo estrés se duplican comisiones y coste de cruzar la horquilla en las mismas operaciones. No se garantiza ejecución simultánea, tamaño disponible a posteriori ni prioridad en un broker. [Conciliación con V12](V13/conciliacion.csv).

La referencia de precios futuros solo usa cotizaciones de minuto. La mejor de las dieciséis alternativas no equivale al máximo de toda la sesión. Se excluyen las rejillas incompletas de la etiqueta pertinente y nunca se descarta por ese motivo una operación decidida antes. La secuencia de las rejillas de D se expresa por minutos de retraso desde t y la de S desde +60.

{read(R/'V13'/'apartado.md')}

{read(R/'ANT'/'apartado.md')}

## Reconstrucción

SHA256 del protocolo `{sha('PROTOCOLO.md')}`. Para revisar sin otra corrida desde V13 con la carpeta hermana V12, usar para cada identificador V13 y ANT el comando `python -B -X utf8 informe.py ID`, seguido de `python -B ordenacion.py ID`, `python -B grafico.py ID`, `node verificar.js ID`, `python -B verificar.py ID`. Al final, `python -B reunir.py`.
"""
(R/'INFORME.md').write_text(doc,encoding='utf8')
assert all((R/u).exists() for u in re.findall(r'\]\(([^)]+)\)',doc) if not u.startswith('http'))
print('Paired gates',g.ambos.sum(),'/ 30')

