from prep import *
p=Path('resultado')
s="""# Matrix Specialist V26 · NVDA
30 diciembre 2026 · Comparación histórica exploratoria en QuantConnect LEAN

**Conservar la candidata íntegra para contrastación independiente. No supera la puerta de validación.** V26 principal (15) aporta 416 USD frente a espera5, 3.623 frente a V24 y 4.093 frente a V25. Mayor neto observado en H2+H3+H4, elegido después de mirar. Las 16 combinaciones comparten señales. Ninguna es una réplica independiente del resto.

[Comité y protocolo previo](../PROTOCOLO.md) · [Revisión adversarial](../REVISION.md) · [Juez](../FALLO.md) · [Resumen](resumen.csv) · [Carteras por tramo](carteras.csv) · [Pares por tramo](pares.csv) · [Contrastes](contrastes.csv) · [Marginales](marginales.csv)

## Atribución

1. H1 cambia contrato al origen conservando el selector. Sola pierde 219 USD relativos. Gana 189 donde ambos compran, pierde 408 por cobertura. Aporta en dos de ocho contrastes de neto base. Exposición distinta.
2. H2 anticipa si el pago esperado positivo supera esperar por el mismo contrato. Añade 271 USD, 63 de ahorro de prima en las compras comunes y 208 de una sola compra adicional. Seis de ocho contrastes positivos. Sin H2 la combinación completa deja 4.891 USD.
3. H3 veta deterioro confirmado por dos estimaciones. Aislada emite 58 vetos, 55 sobre compras realizables. Evita 32 pérdidas por 2.624 y sacrifica 23 ganancias por 3.003. Pierde 379 USD frente a espera5, pero gana 314 bajo estrés. Su contribución depende del resto. Con H2 una compra anticipada positiva no puede ser vetada en el mismo instante.
4. H4 reevalúa salidas cada minuto del +11 al +58 con deterioro conjunto y regresión de continuación. Suma 203 USD sola con 56 salidas tempranas. Mejora el neto al añadirla en los ocho contrastes agregados, en promedio 330,13 USD. Empeora el peor DD aislada y pierde 137 USD relativos en 2019–21. Salir al primer deterioro sin regresión produjo −1.537 USD. El modelo se entrenó también en contratos valorables sin ejecución de entrada verificada. No se midió qué proporción representan. La comparación sin modelo se hizo solo para H4 aislada.

## Cobertura y exposición

4.777 ventanas amplias, una rechazada sin resolución. 148 admitidas, 367 variantes contando referencias. V26 principal ejecuta en 90, 53 vetos y 5 intentos sin compra. Anticipa 29 compras y cierra 36 antes de +60. En las 88 compras comunes frente a espera5 añade 313 USD y por cobertura 103 USD. Frente a V25 pierde 116 en las 40 comunes y suma 4.209 en las adicionales. La mejora frente a V25 procede de ampliar cobertura.

La prima acumulada pagada fue 20.863 USD en V26 y 35.259 en espera5. Capital reutilizado, sin igualar riesgo. Delta y gamma son aproximaciones agregadas al origen, sin emparejar exposición común. alt cuenta elecciones, no fills. V24 y V25 omiten algunos diagnósticos de elección. Las señales proceden de pruebas previas sobre este mismo histórico.

## Robustez

Con estrés, diferencias V26 menos espera5 en 2016–18, 2019–21 y 2022–26 de +230, +820 y +66 USD. Límites inferiores simultáneos de −846, −1.021 y −4.197. Se usan 30.000 remuestreos mensuales por tramo, máximo absoluto sobre 36 contrastes. No corrige búsqueda entre versiones. En pares.csv lower es límite simultáneo por tramo y drop es diferencial estresado al retirar el mejor día del diferencial. En contrastes.csv figuran los mínimos de esos campos entre tramos, no un intervalo agregado. En 2022–26 la diferencia base es −244 y drop es −369. La variante sin H1 destaca por neto y pérdida individual, pero tiene mayor drawdown que V26 y constituye una hipótesis exploratoria.

## Método y reproducción

Carteras internas de simulación en LEAN, sin órdenes nativas ni fills de broker. Un contrato por pata. Ask de entrada al minuto siguiente, bid de salida desde el minuto siguiente a la decisión o desde +60. La espera decide a +5 y compra a +6. Control de horquilla, cantidad y prima heredado. Base un dólar por pata y sentido, estrés duplica comisión y resta además media horquilla de entrada y salida. Sin garantía de simultaneidad entre patas. Efectivo al 0 %. Tramos reiniciados a 10.000 USD cada uno, se suman dólares sin componer. Drawdown máximo entre tramos sobre saldos cerrados, sin riesgo intraposición. 

32 pruebas locales. Los tres controles coinciden por tramo en operaciones, ganadoras, neto, estrés, peor pérdida, DD, retrasos y prima. Los archivos de identificación incluyen hashes de protocolo y módulos. Para repetir el análisis desde agregados, ejecutar python -B analizar.py HIST, repetir para ANT y DYN, después python -B agregar.py y python -B informe.py. No lanzar lote.py para leer resultados.

## Totales y enlaces a QuantConnect

"""
out=s+read(p/'tablas.md')
assert all(js(t+'.id.json')['backtestId'] in out for t in ['HIST','ANT','DYN'])
assert all((p/f).exists() for f in re.findall(r'\]\((?!https)([^)]+)\)',out))
(p/'INFORME.md').write_text(out,encoding='utf8')
print(len(out))

