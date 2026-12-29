# Comité total adversarial: todo el desarrollo contra el objetivo

Fecha: 2026-12-29. Orden de Csar: «Necesito que el comité haga un análisis total y adversarial». Este documento sustituye en dureza al comité de evolución del mismo día: aquel resumía; este ataca. Roles expandidos: proponente, escéptico, quant/estadístico, market maker, microestructura, riesgo/ruina, ejecución/broker, auditor de datos, economista del pagador, ingeniero de sistemas, seguridad, abogado del diablo del objetivo y juez. La Matrix queda en el centro como modelo del pensamiento causa-efecto de Csar, pero también queda sometida a juicio: estar en el centro no la exime de falsación.

## Veredicto del juez, sin anestesia

El desarrollo ha producido un excelente sistema de **descartar** y un sistema operativo razonable (85/15+BIL). No ha producido evidencia de un sistema que **aprenda y gane** en datos nuevos. Confundir ambas cosas es el riesgo principal del proyecto: llevamos semanas acumulando infraestructura, denominadores y veredictos correctos sobre familias muertas, y eso se siente como progreso hacia el objetivo, cuando en términos de edge demostrado el marcador sigue casi donde estaba el 17-dic: una fuente (tendencia multiactivo + BTC) elegida a posteriori, sin cruzar P > 0,90, y cero fuentes nuevas validadas.

Probabilidades revisadas a la baja tras el ataque, 12 meses:

- Objetivo completo (P > 0,90 neto y ×2, con el aprendizaje aportando de forma demostrable): **~6 %** con plan ofensivo concentrado, **~3 %** en pasivo. El ~10 % del comité anterior era optimista porque sumaba valores esperados correlacionados y trataba ELON y el overlay como casi independientes.
- 85/15+BIL gana neto en paper el próximo año: **~70 %** (no 75–80 %: el bootstrap 0,89 hereda era BTC y selección de componentes; la probabilidad futura calibrada es menor).
- Al menos una fuente nueva añade ≥ USD 400/año demostrados sobre 85/15+BIL: **~10 %**.
- ELON confirma esperanza ×2 > 0 tras 60 ops: **~30 %**; que cruce puerta 85 %: **<3 %**.
- V14-E confirma esperanza > 0 prospectiva: **~20 %**; puerta: **<3 %**.
- La Matrix descubre una regla operable que cruce puerta: **~5–8 %**; que su valor real siga siendo descartar: **~75 %**.
- Que el proyecto, tal como va, genere más documentos que evidencia nueva en el próximo trimestre: **~55 %** si no se concentra. Esta es la probabilidad que hay que bajar.

## Ataque por roles

### 1. Abogado del diablo del objetivo: el objetivo está mal especificado y eso nos protege de fallar

«Aprende y opera con ganancias sostenidas, P > 0,90» mezcla tres cosas distintas: (a) una política fija gana (85/15 puede cumplirlo sin aprender nada), (b) el aprendizaje mejora la política (nunca medido pareado contra la misma política sin aprender, en datos nuevos), y (c) un bootstrap histórico supera 0,90 (estadística de remuestreo, no probabilidad futura). Mientras (b) no tenga su propio experimento prerregistrado —misma política, con y sin actualización, mismo capital, datos posteriores al congelamiento— podemos «alcanzar el objetivo» en el papel sin que el aprendizaje haya aportado un dólar. La auditoría del 26-dic ya lo dijo (TODAVÍA NO); el comité ataca más: sin ese experimento, el objetivo es **infalsable en su parte central**, y un objetivo infalsable convierte cualquier resultado en narrativa de progreso.

Además, USD 10.000 es capital de medición: incluso el éxito completo vale ~USD 1.600/año históricos. El coste en tiempo, tokens, QC (USD 60/mes) y atención de Csar ya supera probablemente el valor esperado del primer año. Eso no invalida el desafío —es investigación—, pero obliga a decirlo: hoy esto es un laboratorio que cuesta dinero, no una máquina que lo gana. Probabilidad de que el laboratorio se pague a sí mismo en 12 meses sobre USD 10.000: **<10 %**.

### 2. Quant/estadístico: la multiplicidad se ha comido la evidencia

Contemos la búsqueda documentada: 5 estrategias iniciales, panel rondas 1–20, tandas QC, Hive (~25 familias, multiplicidad 35–262 corridas por familia), Yoel/Cardona, overlay 4 rutas, mapa del ciclo v1/v2 (4 rutas × versiones), guardas, LIQ, ELON 42 símbolos, Codex 6 etapas + 2.217 oportunidades + V04–V15 (doce versiones sobre la misma ventana). Con cientos de hipótesis efectivas, que la mejor superviviente muestre P 0,89 o +0,028R ×2 es **lo esperado por azar**, no una sorpresa que exija edge. Ninguna cifra del proyecto lleva corrección formal por multiplicidad; todas las P son nominales. La P «honesta» del 85/15 tras corregir por búsqueda sería materialmente menor que 0,8937 — el comité estima **0,75–0,85** como rango defendible, y ni siquiera eso es probabilidad futura.

El bootstrap por bloques asume que el pasado es intercambiable con el futuro por bloques. Con BTC en la ventana, un solo régimen (adopción cripto) domina el resultado; remuestrear bloques de ese régimen no crea los regímenes que no ocurrieron. Sharpe 1,37 histórico con DD −14,9 % es, a priori, un resultado de cola para una estrategia pública y simple; la explicación parsimoniosa es selección + régimen, no descubrimiento.

### 3. Escéptico: el 85/15 es tendencia empaquetada, y la tendencia se degrada

TSMOM multiactivo es literatura pública desde hace una década. Si pagara Sharpe 1,37 neto de forma persistente a este tamaño, sería arbitrado o ya lo fue. La evidencia de degradación post-publicación en factores es amplia. Nuestro backtest no puede distinguir «edge real» de «ventana amable». El sleeve BTC flat en el arranque (señal 31-dic casi seguro flat) significa que el paper inicial ni siquiera prueba la pata que más aportó históricamente: probaremos sobre todo BIL y una cesta ETF al ~19 % invertido. Un año de paper así puede salir positivo por el carry de BIL sin decir casi nada del sistema. Riesgo: declarar victoria por el cupón.

### 4. Market maker y microestructura: en opciones, nosotros somos el pagador

Todas las mediciones de opciones convergen: la horquilla más comisiones supera la señal. En las 582 alternativas de Codex: +412 a punto medio, −2.262 por cruzar puntas, −1.164 de comisiones. Es decir, incluso si la Matrix ordenara perfectamente, el peaje se come el acierto. La restricción «solo opciones en lo adelante» (decisión de Csar, respetada) nos confina justo al mercado donde nuestra desventaja estructural es máxima a USD 10.000: sin flujo, sin tamaño, sin colocación, pagando horquilla completa contra profesionales que cotizan. El comité no pide revocarla; pide reconocer su precio: reduce la probabilidad del objetivo quizá a la mitad frente a explorar donde la fricción es de 1–5 pb. Cada familia de opciones nueva debe responder antes de medirse: ¿por qué el market maker nos va a regalar más que la horquilla esta vez?

### 5. Economista del pagador: casi ninguna ruta nombra un pagador que pierda sistemáticamente

Repaso brutal: VRP/seguro caro —el coberturista paga, sí, pero el precio ya incluye la prima media; cobrarla exige soportar la cola que en 2020/2022 nos dejó −36,91/−70,58 USD/op—. Term/earnings/skew: sin pagador identificado, solo patrones de IV. Mapa del ciclo: pagadores narrados (saturación, pin, liquidez) que al medir perdieron o no existieron en conteo. V14-E: pagador desconocido, filtro elegido en las mismas fechas; si no sabemos quién paga, lo probable es que pague el azar de la muestra. ELON: el pagador sería el flujo de apertura que persigue rupturas en un símbolo concreto y joven (SPCX); ese flujo puede desaparecer cuando el símbolo madure o cambie su base de accionistas. JAAA: prima de crédito real, pequeña, con cola de crédito. Small-value cubierto: prima académica degradándose y fee de préstamo sin observar. Solo dos pagadores son sólidos y aburridos: la prima de tendencia/riesgo del 85/15 y el carry. Todo lo demás es, hoy, hipótesis de pagador.

### 6. Riesgo/ruina: las guardas que vetan todo revelan el problema, no lo resuelven

Prima, cola y LIQ: tres guardas importadas, tres denominadores muertos (0 ejecutables; cluster máximo 7). La lectura adversarial no es «las guardas son malas», es: **las señales que encontramos solo existen donde la ejecución es mala**. Cuando exigimos ejecutabilidad real, no queda señal. Eso es la firma clásica de edge aparente = fricción mal medida. A la inversa, operar sin guardas ya demostró perder (−475,52 V2; −99 % Yoel). Estamos entre perder operando y no operar al filtrar. Salir de ahí exige una señal que nazca ejecutable, no otro filtro.

Ruina: a USD 10.000 con riesgo 0,5 %/op en ELON y overlay definido, la ruina es baja; el riesgo real no es ruina, es **muerte lenta por fricción y por dilución**: años de shadows que nunca llegan a n suficiente para decidir. ELON a 60 ops puede tardar meses si hay días sin ruptura; V14-E y small-value a 12 meses; JAAA a 12. El calendario es un coste y el objetivo tiene fecha implícita.

### 7. Ejecución/broker: el paper todavía no ha ejecutado nada

Salvaguardas probadas en seco 13/13, señal el 31, primer rebalanceo el 4-ene: todo correcto y todo **sin una sola orden real paper ejecutada por el ejecutor nuevo**. Fraccionarias no disponibles: SPY/QQQ en cero, desviación ~USD 315 por pata; a este capital, la granularidad de acciones enteras ya distorsiona la cartera objetivo. BTC sin camino Paxos verificado: si la señal gira a largo, el ejecutor bloquea todo —fail-closed correcto, pero significa que el sistema completo aún no es operable tal como fue diseñado—. Gateway depende de la sesión de Csar en Windows: cada sello fallido es denominador perdido, y ya hubo 31 fallos de ciclos y capture_failure en VWAP. La infraestructura es buena para lo que es; no es autónoma, y el objetivo dice «sistema que aprende y opera».

### 8. Auditor de datos: denominador completo es una aspiración con agujeros declarados

A favor: registro append-only, capture_failure nunca cero, correcciones públicas (73→84 barras VWAP, +73,63 contrafactual, overlay ≠ spec del comité). En contra: shadow LLM 44/59 ciclos en fallback y contraste degenerado (HOLD siempre: un shadow que nunca discrepa no mide aprendizaje, mide obediencia); NBBO de ELON ausente en el primer sello y corregido append-only; fee de préstamo sin observación en ELON y small-value; fills QC sin slippage en la evidencia ELON histórica; verificadores de Codex sin ejecutar por falta de autorización expresa. Cada agujero está declarado, lo cual es honesto, pero la suma significa que varias cifras clave son **cotas optimistas**, no mediciones cerradas.

### 9. Ingeniero de sistemas y seguridad: duplicación y una bomba sin desactivar

Muse y Codex construyen en paralelo sobre la misma ventana (Matrix V2/V3/V04–V15, guardas, LIQ): dos agentes, un solo dataset histórico, multiplicidad compartida y riesgo de que cada uno «confirme» al otro con los mismos datos. La coordinación por rama funciona, pero el coste de revisión cruzada crece y la evidencia no. Y lo indefendible: credenciales `dev_admin` reales y una API key de QC siguen expuestas en repo público desde hace semanas, con rotación pendiente en el Windows de Csar. Un comité adversarial que no ponga esto primero en riesgo operativo estaría mintiendo: probabilidad de explotación no es cero y el impacto supera cualquier edge en discusión. **Gate zero sigue abierto.**

### 10. Proponente, obligado a responder: qué sobrevive al ataque

Sobrevive: (1) el método —prerregistro, conteo antes que dinero, descarte sin retocar, denominador completo— es genuinamente mejor que el estándar de la industria retail y ya evitó pérdidas reales (Yoel −99 % nunca tocó capital); (2) 85/15+BIL como suelo operativo con P nominal 0,89 y Sharpe histórico alto, aunque degradado; (3) ELON como única señal con esperanza ×2 positiva histórica y shadow prospectivo corriendo con NBBO real; (4) la Matrix como sensor que registra fase, pagador y ejecutabilidad —su valor demostrado es vetar, y vetar bien vale dinero—; (5) dos shadows de cartera (JAAA, small-value) con pagador real aunque pequeño. No sobrevive: la idea de que más versiones, más guardas o más comités acercan el 0,90. Lo que acerca el 0,90 es una fuente nueva ejecutable con pagador, medida en datos que aún no existen. Todo lo demás es preparación, y la preparación ya está hecha.

## La Matrix, juzgada en su propio centro

La Matrix como modelo del pensamiento causa-efecto de Csar tiene un problema de falsación: si todo resultado se explica a posteriori reubicando variables («faltó contemplar X», «la fase era otra»), nunca puede estar equivocada y por tanto nunca puede aprender. Su historial medido: sensor 85 % fiable, predictor 15 %, walk-forward R² −0,029, selector V2 −475,52, certera ni muerta ni validada, V3 inoperable, mapa v2 dinero negativo en 3/3 rutas con conteo. La defensa «las deficiencias se corrigen dentro» solo es válida si cada corrección es una hipótesis nueva con muerte prerregistrada —lo ha sido— y si aceptamos el veredicto cuando muere —se ha aceptado—. El ataque del comité: llevamos ~5 iteraciones de Matrix y la probabilidad de que la siguiente descubra la regla no sube; baja, porque el espacio de señales ejecutables a este capital parece vacío o casi. La Matrix debe pasar de **buscar** a **registrar prospectivamente** (NBBO IBKR en vivo, fase, pagador, saturación, salida) y dejar que los datos nuevos, no otra versión, hablen. Presupuesto de búsqueda histórica de la Matrix: cerrado salvo mecanismo nuevo con pagador nombrado.

## Plan ofensivo concentrado (lo único que sube el ~6 %)

1. **Experimento de aprendizaje pareado, prerregistrado ya.** Misma política 85/15+BIL + ELON shadow; brazo A fijo, brazo B con actualización Matrix (solo vetos/sizing dentro de reglas cerradas). Datos desde el congelamiento. Si B no supera a A neto ×2 en 12 meses, el «aprende» del objetivo queda falsado tal como está implementado. Sin esto, no hay objetivo, hay cartera.
2. **ELON hasta 60 ops o muerte**, sin tocar spec, con fee de préstamo observado. Es la única cola con EV relevante (~USD 200/año esperado, condicional 750–1.100).
3. **Spec exacta del overlay seguro caro (δ10–16, 14–21 DTE), una sola medición bien hecha**: conteo ciego 2026, NBBO real, cluster ≥12 o muerte. Es la última ruta de opciones con pagador claro sin medir fielmente. Si muere, opciones queda cerrado de hecho y habrá que decidir si la restricción «solo opciones» sigue.
4. **V14-E shadow solo si Csar dice sí**, congelada, muerte prerregistrada; coste cero, EV pequeño.
5. **Ejecución 85/15 impecable** (límites, desviación por acciones enteras declarada, camino BTC resuelto antes de que la señal lo exija) y **rotación de credenciales** como gate zero.
6. **Stop-doing explícito**: no más guardas importadas, no más versiones sobre la misma ventana, no más comités sin decisión asociada, no reabrir familias muertas, panel sigue detenido.

## Qué cambiaría el veredicto

- ELON ≥60 ops con esperanza ×2 ≥ +0,08R y slippage real pequeño: P(objetivo) sube a ~15–20 %.
- Overlay spec exacta con cluster ≥12 y esperanza ×2 > 0 en 2026 y ventana larga: sube a ~20–25 %.
- Brazo B (aprendizaje) supera a A pareado en datos nuevos: el objetivo pasa de narrativa a fenómeno; P sube más que con cualquier backtest.
- 85/15 paper 12 meses neto positivo con la pata BTC activa parte del año: confirma suelo, no objetivo.
- Nada de lo anterior en 12 meses: el veredicto honesto será que a USD 10.000, con estas restricciones, el edge accesible es la prima de tendencia/carry y el resto fue fricción; y eso también es un resultado que vale, si se acepta sin retocar.

Conclusión del juez: evolución de método, sí; evolución de edge, no demostrada. Objetivo no alcanzado, ~6 % en 12 meses con concentración total y ~3 % dispersos. El enemigo ya no es la falta de ideas: es la multiplicidad, la fricción y la comodidad de producir análisis en vez de evidencia nueva. La Matrix en el centro, registrando el futuro; el pasado, cerrado.
