# Prerregistro — Aprendizaje pareado sobre ELON (2026-12-29)

Decisión de Csar (2026-12-29): **no activar V14-E**; concentrar todo el
esfuerzo de investigación en ELON y en el aprendizaje pareado. Este
documento se escribe antes de la primera señal puntuada del experimento.

## Pregunta e hipótesis

¿Aporta el aprendizaje un dólar sobre la misma política sin aprender, en
datos nuevos? Hasta hoy esa parte del objetivo era infalsable: el 85/15+BIL
podía ganar con el aprendizaje aportando cero (comité total adversarial,
2026-12-29).

- **H1:** el brazo que aprende supera al brazo congelado en esperanza neta
  ×2 por oportunidad prospectiva.
- **Predicción registrada de Muse:** probabilidad de que la diferencia
  pareada ×2 sea positiva al cierre primario: **35 %**. El aprendiz solo
  puede saltar señales; con celdas pequeñas, el ruido domina y saltar
  ganadoras cuesta tanto como evitar perdedoras. Si sale positivo con
  n pequeño, se declarará indicio, no validación.

## Brazos: misma política, una sola diferencia

Política base idéntica y congelada en ambos brazos: ELON ORB10 en SPCX tal
como corre el shadow activado el 2026-12-26 (rango 09:30–09:40 ET, una
operación/día long/short, stop OCO hasta 10:25, TP 0,60×R, SL 0,40×R,
cierre 15:30, riesgo 0,5 % de USD 10.000, fill pesimista NBBO, costes
5 pb/lado base y 10 pb/lado ×2, préstamo de shorts registrado).

- **Brazo A (congelado):** toma toda señal ejecutable. Es el shadow ELON
  actual, sin cambios.
- **Brazo B (aprende):** antes de cada señal decide tomar o saltar con la
  regla de abajo. Nunca cambia dirección, entrada, TP, SL ni tamaño; su
  único grado de libertad es saltar. Sin órdenes en ninguno de los dos.

## Regla de aprendizaje (congelada, código adjunto)

Contexto conocido antes de la entrada, causa-efecto declarado: dirección
(long/short) × tamaño del rango (grande/pequeño frente a la mediana de
`rango_pct` de las sesiones prospectivas previas). Cuatro celdas; sin
clasificar hasta acumular 10 rangos previos.

- Estimador por celda: media de R ×2 encogida hacia el prior histórico
  declarado (+0,028R ×2, peso 10 pseudo-observaciones).
- Sin 10 observaciones en la celda: **toma**, idéntico al congelado
  (la exploración es la propia política base).
- Con ≥10: toma solo si la media posterior encogida es > 0.
- Actualización solo con sesiones ya selladas anteriores a la señal;
  ningún dato del día en curso ni del futuro entra en la decisión.
- Implementación: `aprendiz_elon.py` (función pura, probada en sintético
  6/6 antes de la primera señal puntuada). Cambiar celdas, prior, mínimo
  o estimador tras ver resultados = familia nueva con prerregistro nuevo.

## Ventana, denominador y datos nuevos

- **Primera señal puntuada: 2026-12-30.** Las sesiones del 28 y 29-dic ya
  observadas al escribir esto quedan fuera del endpoint primario; solo
  pueden sembrar el historial del aprendiz (declarado, son 2).
- Denominador completo: toda sesión con captura completa cuenta; señal
  ejecutable, no ejecutable (p. ej. short no prestable) y sin ruptura se
  registran por separado. `capture_failure` nunca es cero ni entra como
  oportunidad: se cuenta como fallo de captura y alarga la ventana.
- La decisión del brazo B se sella con la sesión (celda, n, media
  posterior, motivo) antes de puntuar; registro append-only, correcciones
  como línea nueva que reemplaza para conteo, nunca edición.

## Endpoint y criterios (sin retoque posterior)

- **Primario:** diferencia pareada de esperanza ×2 por oportunidad
  ejecutable (B − A) en R y en USD; saltar vale cero y ninguna oportunidad
  sale del denominador. Se reporta también base, peor operación de cada
  brazo, drawdown de la curva pareada y fracción de señales saltadas.
- **Cierre primario:** 60 oportunidades ejecutables puntuadas o 6 meses
  desde el 2026-12-30, lo que llegue primero — el mismo horizonte de
  muerte del shadow ELON. Lectura intermedia a las 30 solo informativa,
  sin cambiar nada.
- **Aprendizaje aporta** solo si al cierre: diferencia ×2 > 0 **y**
  bootstrap por bloques (sesiones) P(diferencia ×2 > 0) ≥ 0,90 **y** peor
  operación de B no peor que la de A. Si no, el aprendizaje tal como está
  especificado no aporta: se descarta sin retocar celdas ni umbrales.
- **Muerte de ELON manda:** si el brazo A muere por su criterio ya
  prerregistrado (esperanza ×2 ≤ 0 a 60 ops/6 meses, slippage que borra el
  ×2 histórico, o shorts no disponibles >20 %), el experimento cierra con
  él y la diferencia pareada se reporta tal cual quede. Un aprendiz que
  «gana» saltando casi todo sobre una señal muerta no valida nada: se
  declarará así, con la fracción saltada delante.
- Nada de esto autoriza paper: ELON a paper sigue exigiendo su puerta
  prospectiva P ≥ 0,85 base y ×2 y decisión de Csar.

## Stop-doing (concentración ordenada por Csar)

Mientras corra este experimento, el esfuerzo de investigación se concentra
en ELON + aprendizaje pareado. Queda detenido, sin reabrir sin orden
expresa de Csar:

1. **V14-E y toda la serie Matrix de Codex como candidata**: no se activa
   shadow V14-E (decisión 2026-12-29); la Matrix sigue solo como registro
   prospectivo/sensor dentro de la captura ELON, sin búsqueda histórica.
2. **Guardas nuevas** (prima, cola, LIQ ya vetaron el denominador): ninguna
   guarda más sobre rutas medidas.
3. **Versiones y retoques** de familias muertas o medidas (mapa de ciclo,
   overlay tal como se midió, ORB QQQ, Yoel/Cardona, VRP/term/earnings).
4. **Comités sin decisión**: ningún comité nuevo salvo que Csar lo pida o
   un cierre (30/60 ops, muerte ELON) exija decidir.
5. **Familias nuevas** de opciones o acciones: ninguna sin mecanismo nuevo
   con pagador verificable y orden de Csar. La medición fiel del overlay
   seguro caro δ10–16 queda diferida por esta concentración, no muerta.
6. **Panel/rondas**: siguen detenidos desde el 2026-12-20.

Lo operativo no se detiene: sellos ELON/VWAP, shadow LLM hasta cerrar su
Etapa A, shadows JAAA y small-value ya armados, señal 85/15 del
2026-12-31 y primer rebalanceo paper del 2027-01-04 si verifica. Eso es
ejecución de lo ya decidido, no investigación nueva.

## Qué se reporta y cuándo

Al sellar cada sesión ELON: resultado A, decisión y resultado B, diferencia
pareada acumulada (n/60). A Csar: cierre intermedio 30, cierre primario o
muerte, lo que ocurra; y cualquier capture_failure repetido. Sin órdenes,
sin dinero real, sin tocar Day1.
