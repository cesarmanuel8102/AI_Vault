## Trayectorias, magnitud y duración

**Objeción principal.** Una trayectoria correctamente clasificada puede ser económicamente inútil. Dos movimientos sostenidos de una volatilidad realizada pueden generar resultados opuestos según prima inicial, IV, horquilla y momento del cruce. Clasificar reduce información y multiplica celdas escasas.

**Control previo.** Comparar tres carteras idénticas usando probabilidades históricas, probabilidades pronosticadas y clase futura verdadera como diagnóstico retrospectivo. Estimar pagos exclusivamente con trimestres anteriores, condicionados por estructura y variante. Si incluso conocer la clase aporta poco frente a espera5, rechazar esa representación. Exigir mejora probabilística y monetaria bajo estrés, separando cobertura.

## Relaciones adelantadas y no lineales

**Objeción.** Clasificar correctamente la trayectoria del subyacente puede carecer de valor económico. Dos recorridos de idéntica clase difieren en velocidad, IV, horquilla y momento del retroceso. Además, subdividir por régimen, estructura y clase fragmenta la muestra.

**Control previo.** Comparar tres carteras idénticas usando frecuencias históricas, probabilidades pronosticadas y clase futura verdadera como diagnóstico retrospectivo. Estimar pagos condicionados exclusivamente con trimestres anteriores, incluyendo compras fallidas como efectivo. Medir Brier multiclase, cobertura y neto estresado. Si conocer la clase verdadera tampoco supera espera5, rechazar esta representación antes de atribuir el fracaso al predictor.

## Selección mínima y multiplicidad

**Objeción.** Acertar la trayectoria de NVDA puede carecer de valor económico si la prima ya descuenta el movimiento. Cinco clases, regímenes y alternativas fragmentan la muestra y favorecen especialistas espurios.

**Control previo.** Incorporar un oráculo de clase verdadera que elija acciones exclusivamente mediante pagos históricos anteriores. Si tampoco supera espera5 bajo estrés, cuestionar la traducción económica. Comparar además contra idéntica cartera con probabilidades históricas incondicionales. Seleccionar el modelo mínimo mediante validación cronológica anidada, regla de un error estándar y bandas simultáneas por meses.

## Especialistas, costes y atribución

**Objeción.** Acertar la trayectoria de NVDA puede destruir valor si los especialistas confunden régimen, selección de contratos y disponibilidad. Una misma clase admite primas, volatilidad implícita y pérdidas muy distintas. Fragmentar cinco clases por régimen agrava la escasez.

**Control.** Congelar barreras, regímenes y desempates. Seleccionar especialistas exclusivamente mediante validación cronológica interna, con retorno al global sin soporte suficiente. Comparar probabilidades mediante Brier multiclase y PnL incremental frente al global, manteniendo idéntica valoración por clase. Separar cobertura, exigir estrés, bandas simultáneas mensuales y réplica temporal.

## Juez

**Autorizar V24 como ensayo retrospectivo.** Congelar cinco clases, barreras y cuatro grupos, uniendo prima y liquidez. Selección trimestral por Brier mensual previo y regla de un error estándar. Especialistas sin 100 ventanas regresan al global.

**Prueba decisiva.** Comparar clase verdadera, probabilidades previstas y frecuencias históricas con idénticos pagos anteriores.

Rechazar la representación económica si incluso la clase verdadera falla frente a espera5. Exigir mejora predictiva y monetaria estresada, bandas simultáneas del 95 %, estabilidad temporal y drawdown no agravado.
