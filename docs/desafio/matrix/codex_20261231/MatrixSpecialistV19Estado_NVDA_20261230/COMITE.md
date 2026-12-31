**H1 · Continuación dinámica.** Desde +6 para ambas compras, decidir cada minuto con beneficio liquidable, pendiente del bid desde compra y retroceso desde máximo observado, normalizados por prima inicial. Ridge trimestral λ=0,1, ocho trimestres anteriores. Inducción hacia atrás agrupando minutos en bloques de quince, con tiempo restante como variable. Etiqueta: diferencial entre liquidación futura bajo política aprendida y venta al siguiente bid. Generar continuaciones históricas mediante validación temporal interna. Mantener solo con diferencial positivo. Sin cobertura, +60.

Tope +120 o último minuto operable anterior al cierre. Bloquear nuevas compras si persiste inventario.

**Objeción.** Entrenar contra máximos futuros sobrevalora esperar.

**Falsación.** Exigir mejora estresada ajustada frente a +60 y V19 fija, sin mayor drawdown ni concentración.

**H3.** Desde la compra hasta +89, decidir cada minuto y liquidar como máximo en +90. Entrenar trimestralmente hacia atrás con ocho trimestres previos, ridge λ=0,1 por bloques de cinco minutos, incluyendo tiempo restante. Objetivo diferencial entre bid de salida según política posterior y bid siguiente, dividido por prima inicial. Vender si predicción ≤0. Generar continuaciones mediante validación temporal cruzada.

AMD y AVGO con idéntica estructura, DTE y reloj, estandarización individual y peso igual por activo. Exigir 100 ventanas independientes por fuente.

**Objeción.** Agrupar minutos infla artificialmente la muestra.

**Falsación.** H3 debe superar NVDA sola y +60 en neto estresado, cobertura común y réplica histórica. Remuestrear meses conjuntamente. Máximo exclusivamente diagnóstico.

**H2 · Persistencia económica.** Desde +16 hasta +89, evaluar cada minuto delta por desplazamiento de quince minutos, media gamma por desplazamiento cuadrático, vega por cambio de IV y theta por minuto, normalizados por prima inicial. Mantener contratos originales.

Entrenar trimestralmente ridge por bloques de quince minutos restantes, mediante inducción hacia atrás. Objetivo: diferencia entre liquidación bajo continuidad aprendida y bid del minuto siguiente, descontando costes. Usar predicciones históricas cruzadas temporalmente para construir etiquetas. Igual peso por ventana. Vender si diferencia prevista ≤0. Tope +90; sin cobertura, +60.

**Objeción.** Aprender contra máximos futuros exagera capacidad ejecutable.

**Falsación.** Exigir mejora estresada frente a +60, +90 y núcleo sin H2, resistente a jornadas extremas y replicada temporalmente.

**H4 — Agotamiento causal.** Desde +15 hasta +89, calcular cada minuto retroceso del bid conjunto desde su máximo observado tras comprar, minutos desde ese máximo y desaceleración del subyacente orientado en dos tramos consecutivos de cinco minutos.

Entrenar trimestralmente ridge por bloques de cinco minutos, mediante inducción hacia atrás desde +90. Objetivo: diferencial neto entre continuar según política posterior y liquidar al minuto siguiente, normalizado por prima inicial. Igual peso por ventana. Vender al primer diferencial no positivo. Sin cobertura, mantener hasta +60 o liquidar si ya pasó.

**Objeción.** Entrenar contra el máximo futuro sobreestima oportunidades ejecutables.

**Falsación.** Exigir mejora marginal estresada frente a +60, sin mejor jornada ni mayor drawdown. Auditar ganancias devueltas y salidas prematuras.

**Fallo vinculante.** Apruebo ampliación independiente de V19 fija. Principal H1+H3, 16 subconjuntos, ambas compras separadas, todas las posiciones. Evaluar +16…+89. Liquidar al siguiente bid si diferencial previsto ≤0. Tope +90. Sin modelo, mantener hasta +60 o liquidar al siguiente bid si pasó.

Ridge trimestral agrupada λ=0,1, minutos restantes, ocho trimestres anteriores, mínimo 100 ventanas por activo, peso unitario por ventana. H1 conserva retroceso exclusivamente. H3 pondera activos elegibles equitativamente.

**Etiquetas.** Reconstruir en sombra el primer aviso estrictamente posterior mediante políticas históricas congeladas, incluso tras ventas simuladas. Sin aviso, aplicar vencimiento operativo. Prohibido entrenar contra máximos.

**Objeción.** Aprender de políticas históricas cambiantes introduce dependencia y objetivos inestables.

**Falsación.** Exigir mejora estresada simultánea al 95 % frente a +60, +90 y V19 fija, resistente sin mejor jornada, sin agravar drawdown y con transferencia temporal. Registrar ganancias sacrificadas y compras bloqueadas.

Sí, H1 incluye beneficio, pendiente y retroceso, mientras que H4 incorpora únicamente edad del pico y desaceleración para evitar duplicar el retroceso.
