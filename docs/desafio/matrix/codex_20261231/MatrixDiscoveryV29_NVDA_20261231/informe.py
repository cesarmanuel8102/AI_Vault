from prep import *
p=Path('resultado')
s="""# NVDA Matrix Specialist V29 · 31 diciembre 2026

**Rechazar la combinación principal.** Los cuatro bloques juntos dejan 5.130 USD. El núcleo sin bloques deja 5.547. V27 H1 y V27 H1+H2 reproducen 5.322 y 5.365 USD. La mejor variante observada usa H3 y H4 con la regla de rescate V27 y deja 5.706 USD. Su selección es retrospectiva y se mantienen las referencias previas.

[Protocolo y comité](../PROTOCOLO.md) · [Revisión previa](../REVISION.md) · [Juez](../FALLO.md) · [Resumen](resumen.csv) · [Tramos](carteras.csv) · [Cobertura](cobertura.csv) · [Errores](predictivo.csv) · [Pares](pares.csv) · [Contrastes](contrastes.csv) · [Marginales](marginales.csv)

## Qué se puso a prueba

La modificación es un veto de entrada. El modelo deja pasar la compra prevista salvo previsión de pérdida. Nunca cambia contrato, cantidad, minuto de compra ni salida. Las compras comunes tienen diferencia económica cero, comprobada en los 57 pares de cada tramo. Los modelos con prefijo Rescate repiten el filtro sobre V27 H1+H2. Ese rescate pertenece a la versión anterior. No hubo búsqueda de nuevos tickers ni optimización de umbrales.

4.777 ventanas amplias con una rechazada sin resolución. 148 admitidas. Sobre la base V27 H1, 83 intentos elegibles incluidos dos sin ejecución. Entrenamiento trimestral de ridge sobre etiquetas netas de compras contrafactuales previas de referencia. Mínimo 100 casos de los ocho trimestres anteriores. La ausencia de un bloque devuelve el subconjunto observable, o la compra heredada si falta modelo. Las métricas predictivas comunes cubren 70 intentos de 83. El MAE mide error de neto por intento en USD. El acierto es la fracción de compras cerradas en positivo, sujeto a selección.

## Resultados

1. H2, liderazgo de QQQ, SMH, AMD y AVGO rezagado cinco minutos. Pierde 717 USD frente al núcleo y 778 frente al orden temporal inverso usando exclusivamente pasado. Perjudica ocho de ocho contrastes marginales. Las series contienen exposición compartida con NVDA. No hay respaldo para atribuir causalidad ni para invertir la señal.
2. H4, cambios y divergencia de volumen frente a las veinte sesiones anteriores al mismo minuto. Aporta 30 USD al núcleo al evitar una pérdida. Combinada con H2 deja 4.605, 717 menos que V27 H1. No se observan absorción real ni agresores. Los horarios incompletos reducen cobertura.
3. H1, desequilibrio en tamaños de opciones y presión aproximada por cuerpos de velas de NVDA. Igual neto que el núcleo aislado. Estas barras de minuto no identifican órdenes individuales ni cancelaciones.
4. H3, IV entre strikes y sus cambios en cuatro contratos fijos. Aporta 33 USD sobre el núcleo y mejora en ocho de ocho comparaciones agregadas que comparten observaciones. La segunda banda de vencimiento con par ATM deja 5.580 USD, sin incremento. Añadir concentración del interés abierto de las cuatro opciones deja 5.550. Solo 63 decisiones con soporte completo para esta extensión. Se exigió misma marca temporal en las cuatro observaciones, sin relleno y con antigüedad máxima cinco días. Los registros Interest29.json por tramo muestran antigüedades de cero a dos días a nivel de captura. No representan la cadena completa. La IV emplea aproximación sin dividendos ni tipos y reloj de negociación.

## Qué explica el resultado

V29 completa excluyó 14 compras de V27 H1. Once pérdidas evitadas ahorraron 953 USD y tres ganadoras excluidas costaron 1.145. El error cae de 152,37 a 152,05 frente al núcleo, con un deterioro económico de 417 USD. El resultado bajo estrés es 4.420 frente a 4.400,50 de V27 H1 y 4.426,50 de V27 H1+H2. Frente a V27 H1, límites inferiores simultáneos por tramo de −47,50, −212 y −2.113,03 USD.

**H3+H4** deja 5.689 frente a 5.322 de V27 H1. Las diferencias por periodo son +30, +353 y −16. De los 367 USD, 225 se consiguen con el núcleo y 142 corresponden a los bloques adicionales. Añadir H4 a H3 evita una sola pérdida de 109 USD. Error absoluto 151,38 frente a 152,37 sobre 70 intentos. Con rescate suma una compra por 17 USD. Esta variante deja 38, −157 y 5.825 frente a 34, −510 y 5.841 de V27 H1+H2. Solo tres compras en 2019–21 frente a ocho. No se programó un contraste simultáneo directo del máximo retrospectivo con V27. Congelar una hipótesis para medición futura y evitar interpretar el máximo como una mejora confirmada.

## Reproducción y límites

Resultados de libros internos de LEAN con cero órdenes nativas. Una unidad por pata, compra al ask siguiente, cierre al bid disponible según V26. Un dólar por pata y sentido. Estrés duplica comisión y resta media horquilla adicional al entrar y salir. No acredita fills, simultaneidad ni capacidad de escalar. Suma sin capitalización de tres cuentas independientes de 10.000 USD. Drawdown máximo por tramo sobre saldos cerrados. Efectivo al 0 %. Histórico reutilizado sin validación prospectiva.

Banda por tramo sobre 57 contrastes estresados, máximo absoluto centrado de 30.000 remuestreos mensuales, sin corrección entre versiones. En pares.csv lower es el límite inferior y drop retira la mejor jornada del diferencial. En contrastes.csv esas dos columnas muestran mínimos entre tramos. En predictivo.csv mae solo para las 16 combinaciones sobre muestra común. En cobertura.csv e es minuto relativo de ejecución prevista, ty 1 call, 2 put, 4 doble. En pares.csv both se aplica solo al contraste entre modelos con datos completos, no a las referencias originales.

42 pruebas locales. El lector verifica hashes, IDs, finalización y nueve métricas de los dos controles contra cada periodo de V27. Ejecutar python -B analizar.py con HIST, ANT y DYN por separado, después python -B agregar.py y python -B informe.py. Los archivos *.id.json conservan las identidades de código y protocolo. No se requiere relanzar los backtests para consultar los agregados.

## Totales y enlaces a QC

"""
out=s+read(p/'tablas.md')
assert all(js(t+'.id.json')['backtestId'] in out for t in ['HIST','ANT','DYN'])
assert all((p/f).exists() for f in re.findall(r'\]\((?!https)([^)]+)\)',out))
(p/'INFORME.md').write_text(out,encoding='utf8')
print(len(out))

