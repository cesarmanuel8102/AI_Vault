# Comité — errores de la Matrix + lógica de frontera, loops y arquitectura a nuestra escala (2026-12-24)

Orden de Csar: someter al comité las dos cosas —(1) la revisión experta de
errores de lógica/matemática de la Matrix
(`docs/desafio/matrix/REVISION_EXPERTA_MATRIX_2026-12-24.md`, SHA 5e822c65) y
(2) cómo enfrentaría un modelo de frontera este problema sin pensar en
recursos—, incluir pensamiento en loops hasta demostrar algo, y definir cómo
usar los recorridos disponibles para montar el modelo con esa lógica a nuestra
escala. Comité expandido: proponente, escéptico, market maker, quant,
riesgo, ejecución, microestructura, auditor, juez.

## 1. Lo sometido, en una página

**Errores (revisión experta, verificada desde CSV).** La Matrix es buen
instrumento de registro y mala base hoy para afirmar pesos. La matemática
sostiene «no hay patrón demostrado» (R² fuera de muestra −0,10, modelo peor
que la media) y no sostiene «manda theta» como peso medido: correlación de
theta/prima −0,31 con signo contrario a la lectura publicada, Spearman
−0,075, cambio de signo a +0,13 sin la celda 0, sin supervivencia a
multiplicidad, importancia de permutación sobre modelo inválido. Rotación
determinista confunde celda con DTE (r=0,90) y con calendario; griegas
redundantes entre sí; celda ordinal sin sentido; salida TP/stop trunca el
objetivo; truncamiento de log no aleatorio (68 completas = solo ene–jun
2026); n=68 con 15 variables, un tercio del mínimo del comité; registro de
976 heterogéneo con duplicados y faltantes (prima 60 %, spread 90 %): es
inventario, no muestra; skew y pagador constantes, peso inestimable.

**Lógica de frontera.** Reformular: no predecir el mercado, encontrar flujo
de dinero obligado —quién paga, por qué está obligado, cuánto paga neto de
fricción— y cobrarlo repetidamente con riesgo definido. Mundo point-in-time
completo con contrafactuales; hipótesis por mecanismo con pagador nombrado,
predicción cuantificada y criterio de muerte antes de medir, medidas una vez
y descartadas sin retocar, multiplicidad corregida; separar aprender
(shadow) de operar (ejecutor determinista solo con evidencia prospectiva);
capital por evidencia e incertidumbre, tamaño cero para lo no demostrado;
aceptar el no: si ningún mecanismo paga neto, la solución es la cartera
diversificada con control de caída (85/15+BIL) y seguir midiendo.

## 2. Discusión

**Proponente.** Las dos piezas encajan: la revisión dice por qué la Matrix
aún no demuestra pesos; la lógica de frontera dice qué debe demostrar y en
qué orden. El error no fue construir la Matrix, fue leer un peso donde solo
había asociación confundida. Corregido el diseño —captura sin truncar,
factorial aleatorizado o contrafactual de todas las celdas, variables
primitivas, descomposición por griega— la Matrix pasa de inventario a sensor
del sistema de loops.

**Escéptico.** Cuidado con convertir «lógica de frontera» en retórica que
justifique girar para siempre. Cada loop que no demuestra consume el recurso
escaso, que no es cómputo: es atención de Csar y nodos QC. Sin presupuesto de
hipótesis cerrado por familia y regla de parada escrita, el loop es minería
con vocabulario serio. Además: la mayoría de mecanismos con pagador ya
medidos en casa pagaron cero neto; la prior honesta es que el siguiente
también.

**Market maker.** El pagador tiene que ser alguien obligado a cruzar el
spread contra ti: coberturas de dealers, rebalanceos forzados, demanda de
protección, liquidación de vencimientos. Si tu contraparte puede esperar,
no paga. Y el spread que cobras en el backtest tiene que existir en NBBO
real a tu tamaño; LEAN no prueba eso.

**Quant.** El diseño correcto es el de la revisión: variables primitivas
(moneyness, DTE, IV, skew, pendiente, VIX, régimen, spread %), griegas solo
para descomponer P&L por revaluación, walk-forward con varios cortes,
intervalos por bootstrap en bloques de sesión, leave-one-cell-out obligatorio
para cualquier peso afirmado, corrección de multiplicidad declarada antes.
Un peso sin intervalo y sin estabilidad entre ventanas es ruido con nombre.

**Riesgo.** Capital por evidencia significa también: ningún loop toca paper
sin cruzar puerta (85 % eventos / estándar operativo 0,85 cartera), riesgo
por operación ≤2 % con salida parcial real (≥2 unidades) o sin parcial
declarada, y muerte automática al cumplir criterio, sin renegociar.

**Ejecución.** Separar aprender de operar ya está hecho en casa: shadow LLM
sin órdenes, ejecutor paper determinista con salvaguardas, Day1 intacto. Lo
que falta no es arquitectura, es captura prospectiva completa: cadena con
griegas/IV en el instante de decidir vía IBKR solo lectura, y en QC captura
en Object Store sin truncar log.

**Microestructura.** Sin fuente fiable de signo de gamma/flujo, ese loop no
corre: se aparca, no se simula con open interest disfrazado. Igual para
cualquier variable que no se pueda capturar point-in-time: fuera del esquema
o declarada ausente, nunca imputada en silencio.

**Auditor.** Todo loop deja rastro reproducible: prerregistro con hash antes
de medir, código y CSV en rama, reconstrucción desde clon limpio, diferencias
sin explicar visibles, valoración ausente nunca retorno cero. La revisión
experta misma es el ejemplo: corrigió una lectura publicada verificando
desde los CSV. Ese paso —auditoría independiente antes de afirmar— debe ser
parte fija del loop, no excepción.

## 3. Pensamiento en loops hasta demostrar algo

Un loop es: **hipótesis por mecanismo → prerregistro → conteo sin mirar P&L →
medición una vez → auditoría independiente → veredicto → siguiente hipótesis
solo si el veredicto abre una pregunta nueva de mecanismo**.

Reglas que hacen que un loop demuestre y no solo gire:

1. **Presupuesto de hipótesis por familia, cerrado antes.** Ejemplo vigente:
   3 por tanda. Agotado el presupuesto sin cruzar puerta, la familia se
   cierra o se aparca con condición de reapertura escrita (capital, fuente
   de datos, evidencia externa nueva). Reabrir sin condición cumplida está
   prohibido: eso es girar.
2. **Cada hipótesis nace con pagador, predicción cuantificada y criterio de
   muerte.** Sin pagador nombrado no entra al loop. La predicción se escribe
   antes; acertar la dirección del veredicto cuenta, no solo el resultado.
3. **Conteo antes que dinero.** Mínimo ≥12 señales ejecutables en ventana de
   acercamiento (2026) para medir dinero; por debajo, inoperable sin
   veredicto y sin retocar filtros para cruzar.
4. **Medir una vez, descartar sin retocar.** Retocar tras ver el resultado
   crea una hipótesis nueva que consume presupuesto y exige ventana no usada.
5. **Multiplicidad corregida y declarada.** Con k hipótesis examinadas, el
   umbral se endurece (Bonferroni o FDR declarado). El mejor de k sin
   corrección no demuestra nada.
6. **Auditoría antes de afirmar.** Ningún peso, P o esperanza se comunica
   como resultado sin verificación independiente desde datos primarios.
   La corrección de «manda theta» es la prueba de por qué.
7. **Demostrar tiene definición previa.** Eventos: puerta 85 % (media
   posterior ≥0,85, límite inferior IC90 ≥0,75, n≥30, esperanza neta >0
   base y ×2). Cartera: estándar operativo P≥0,85 base y ×2, esperanza
   positiva, Sharpe neto ≥0,8; validación/excelencia P>0,90. Shadow:
   prospectivo con n y criterio de muerte/adopción escritos. Todo lo demás
   es «promete / no promete», no demostración.
8. **Regla de parada global.** Si un ciclo completo de loops sobre las
   familias con pagador identificado no produce nada que cruce puerta, la
   conclusión es el no: se opera lo demostrado (85/15+BIL), los shadows
   siguen midiendo, y la exploración se reduce a hipótesis que traiga Csar
   o evidencia externa nueva. Girar sin pregunta nueva de mecanismo está
   prohibido por diseño.
9. **El loop aprende del veredicto, no del P&L.** Lo que se registra para la
   siguiente vuelta es qué mecanismo falló y por qué —fricción, tamaño,
   frecuencia, pagador ausente, dato inalcanzable—, en la Matrix con captura
   completa. Así cada vuelta reduce el espacio de búsqueda en vez de
   recorrerlo otra vez.

## 4. Arquitectura a nuestra escala: qué loop corre dónde

| Recorrido disponible | Loop que corre ahí | Cadencia | Puerta / salida |
|---|---|---|---|
| Agentes web (YouTube, foros, papers, competencias) | Generación de hipótesis por mecanismo; descarte de lo ya falsificado en casa | Bajo demanda de Csar o al abrir familia | Solo entra a medición con pagador + predicción + criterio de muerte |
| Comité expandido | Juicio previo: probar / aparcar / descartar; auditoría de lecturas | Por idea que Csar nombre o tanda | Sin veredicto del juez no se mide; sin auditoría no se afirma |
| QC laboratorio web | Medición histórica con cadenas reales; poblar Matrix con captura en Object Store | Una corrida por hipótesis; tests de Csar con prioridad | Conteo ≥12 antes que dinero; descarte sin retocar; nada a paper sin cruzar puerta |
| Matrix (registro + esquema) | Sensor: variables en el instante de decidir, contrafactual no-entrar, descomposición por griega, pesos con intervalos | Cada operación de cada loop | ≥250 ops de una familia con captura completa antes de hablar de pesos |
| IBKR solo lectura + shadows (LLM, VWAP, JAAA, small-value) | Medición prospectiva sin órdenes; captura NBBO/cadena en vivo | Shadow LLM 30 min en mercado; sello VWAP diario; shadows mensuales | Criterios de muerte/adopción escritos; LLM nunca opera |
| IBKR paper (ejecutor determinista) | Operar solo lo demostrado: 85/15+BIL; gate-crossing QC según autorización de Csar | Rebalanceo mensual; señal 31-dic, primera orden 4-ene | Salvaguardas en código; nunca dinero real |
| Rama `muse/desafio-sistema-aprende-opera` | Memoria del sistema: prerregistros, resultados, auditorías para Codex | Cada finalización, con link y SHA | Escaneo limpio; nunca main; Day1 intacto |
| Cron / checks armados | Disciplina sin depender de memoria: señal, rebalanceo, registro shadows, sello sesión | Según calendario armado | Fallo operativo se registra en serie económica, no se borra |

**Qué falta.** (a) Captura QC sin truncar (Object Store o partición) y skew
real; (b) capturador IBKR de cadena con griegas/IV en instante de decisión,
verificado en vivo; (c) una clase con pagador identificado dentro de la
Matrix para que el campo pagador tenga varianza; (d) n≥250 de una familia
con captura completa; (e) fuente fiable de signo gamma/flujo si ese loop se
quiere correr.

**Qué no se puede a nuestra escala.** Mundo point-in-time completo tipo
frontera (flujo firmado, posicionamiento por tipo de inversor, NBBO con
profundidad histórica); miles de hipótesis en paralelo (un nodo QC efectivo,
2 sesiones de código); capital para estructuras de seis cifras (risk
reversal aparcado); latencia de market maker. La lógica se monta igual, con
presupuestos pequeños y puertas duras: eso no es una versión pobre del
modelo de frontera, es el mismo modelo con el presupuesto declarado.

## 5. Veredicto del juez

1. **Se aceptan las dos piezas como doctrina del sistema:** la revisión
   experta como estándar de auditoría (ninguna afirmación sin verificación
   desde datos primarios) y la lógica de frontera como diseño de loops.
2. **La Matrix se corrige antes de volver a poblar:** captura sin truncar,
   diseño factorial aleatorizado o contrafactual de todas las celdas,
   variables primitivas, descomposición por griega, clase con pagador.
   Poblar más con el diseño actual solo produce más inventario.
3. **Loops con presupuesto y parada:** máximo 3 hipótesis por familia,
   conteo antes que dinero, multiplicidad corregida, demostración definida
   por puertas vigentes. Sin pregunta nueva de mecanismo, no hay vuelta.
4. **Lo demostrado se opera, lo demás mide:** 85/15+BIL a paper el 4-ene;
   shadows JAAA/small-value/VWAP/LLM siguen su protocolo; nada nuevo a paper
   sin cruzar puerta.
5. **Primer loop concreto bajo esta doctrina:** corregir captura Matrix en
   QC (Object Store + skew real + contrafactual de celdas) y correr una
   familia con pagador identificado en shadow de medición hasta n suficiente
   o criterio de muerte. Expectativa escrita: ~20 % de que produzca una
   regla con esperanza positiva fuera de muestra; <3 % de cruzar la puerta
   del 85 %. Si falla, se registra el porqué y el espacio de búsqueda se
   reduce; no se retoca.

La diferencia entre girar y demostrar no es velocidad: es que cada vuelta
tiene pagador, presupuesto, criterio de muerte y auditoría. Con eso, incluso
el no es un resultado.
