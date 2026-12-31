from prep import *
p=Path('resultado')
s="""# NVDA Matrix Specialist V27 · 30 diciembre 2026

**Rechazada la combinación primaria.** El resultado histórico de H1 merece comprobación independiente. H1+H2 es el máximo descriptivo de una búsqueda sobre historia reutilizada. No actualizar la estrategia con ese resultado.

[Comité y prerregistro](../PROTOCOLO.md) · [Revisión de código](../REVISION.md) · [Dictamen](../FALLO.md) · [Resumen](resumen.csv) · [Carteras](carteras.csv) · [Contrastes por periodo](pares.csv) · [Contrastes agregados](contrastes.csv) · [Marginales](marginales.csv) · [Soporte](soporte.csv) · [Errores](error.csv)

## Diseño

Se mantiene V26-14 (H2+H3+H4 de V26, contrato original) como base de todos los cambios. V26-15 es V26 completa con cambio de contrato. Las etiquetas H1 a H4 de las tablas se refieren solo a reglas nuevas. V27 completa es la fila 15. Los modelos comparten 148 ventanas admitidas entre 4.777 amplias, una amplia rechazada sin resolución, sin imputar. Las 16 alternativas se resolvieron juntas en cada tramo. Primero se calcularon H3 y H4 y después los filtros H1 y H2. Los modelos usan los ocho trimestres anteriores como máximo, con ajuste trimestral. Un registro por ventana para ponderar las regresiones. Ninguna validación prospectiva.

## Resultados de los cuatro experimentos

### H3 · Movimiento y sensibilidad

Se añadió aceleración del medio, cambios de precio traducidos en dólares mediante delta y gamma por pata, variación de IV y minutos pendientes. La velocidad ya estaba representada por la variación a cinco minutos. IV y griegas aproximadas con tipos y dividendos cero y reloj de mercado de 252 × 390 minutos, no griegas observadas de un proveedor. H3 altera 40 resultados de 90, mejora 26 por 661 USD y empeora 14 por 1.695. Diferencia de −1.034. Aporta en dos de ocho combinaciones. El error absoluto medio del diferencial de mantener hasta +60 frente a liquidar al siguiente bid pasa de 90,57 a 92,59 USD en 1.190 de 1.386 estados de deterioro durante tenencia común, con 79 ventanas ponderadas por igual. No mide acierto direccional. En error.csv g=2 son las posiciones abiertas comunes y g=0 y 1 son rechazadas y admitidas en todas las variantes de contrato. Dividir errorBase y errorH3 acumulados entre n.

### H4 · Agotamiento

Adelanta 31 cierres frente a V26-14. Diez mejoran por 709 USD y 21 empeoran por 3.611, coste neto 2.902. Ninguno de sus ocho marginales agregados es positivo. El modelo aprendió a comparar con +60, aunque la salida original también podía adelantarse. Ese desajuste es una explicación posible, no una causa probada. H3+H4 mantienen las 90 compras y pierden 2.813 USD relativos. Su diferencia por tramo es −73, +253 y −2.993, respectivamente.

### H1 · Régimen previo

La expansión de volatilidad se define con dos intervalos sucesivos de 15 minutos. El filtro se apoya en el neto histórico de V26-14 por régimen, con contracción a la media. Tiene soporte en 76 de 148 ventanas. Bloquea 21, de las cuales nueve tenían compra efectiva. Evita seis pérdidas por 751 y sacrifica tres ganadoras por 523. Mejora en los ocho marginales agregados, pero el resultado aislado depende de 2019–21. Diferencias respecto de la base de +6, +268 y −46 USD. El control de media conjunta produce 5.141 frente a 5.322 de H1.

### H2 · Rescate

49 de 56 vetos tienen soporte para pronóstico. Recupera cuatro operaciones, tres ganadoras suman 67 y la perdedora resta 134. Sin aplicar el filtro H1, pierde 67 USD relativos. Cuando H1 prevalece, las dos compras recuperadas aportan 43 USD entre ambas. No justifican elegir la combinación a posteriori.

## Decisión y límites

V27 deja 2.589 USD, −2.505 frente a V26-14, −2.266 frente a V26 completa y −1.850 frente a espera5. Frente a la primera, −2.780 en operaciones comunes y +275 por diferencias de cobertura. El mejor neto histórico es H1+H2 con 5.365, de los que 5.841 proceden del periodo reciente. No confundir el resultado acumulado con una cartera continua. Los tres tramos reinician en 10.000 USD y se suman dólares sin componer. DD es la mayor caída de saldos cerrados dentro de un tramo. Efectivo sin remunerar. 

En pares.csv se aplicaron 30.000 remuestreos de meses con meses vacíos y banda máxima absoluta simultánea de 37 contrastes por tramo. lower es el límite inferior de la diferencia estresada y drop retira el día del diferencial más favorable. En contrastes.csv estas dos columnas dan los mínimos entre tramos y no son un intervalo de la suma. Ninguna mejora supera el requisito simultáneo de réplica. Las ocho combinaciones marginales comparten observaciones y no son ocho réplicas.

## Verificación

Simulación en libros internos de LEAN con cero órdenes nativas. Una unidad por pata, entrada al ask siguiente a decisión, salida al bid válido siguiente o desde +60. Un dólar por pata y sentido. Estrés duplica esa comisión y resta media horquilla adicional a entrada y salida. No acredita ejecución simultánea ni deslizamiento real. Las tres corridas reproducen compras, aciertos, neto, estrés, peor pérdida, DD, prima, retrasos y salidas anticipadas de cuatro controles previos. Archivos *.id.json con hashes de protocolo, fuentes e identificadores. 37 pruebas locales. Repetición desde agregados con python -B analizar.py para cada argumento HIST, ANT, DYN, después python -B agregar.py y python -B informe.py. Sin cambios en V26.

## Suma de tramos y enlaces a QC

"""
out=s+read(p/'tablas.md')
assert all(js(t+'.id.json')['backtestId'] in out for t in ['HIST','ANT','DYN'])
assert all((p/f).exists() for f in re.findall(r'\]\((?!https)([^)]+)\)',out))
(p/'INFORME.md').write_text(out,encoding='utf8')
print(len(out))

