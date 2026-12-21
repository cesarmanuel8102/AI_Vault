# VWAP — auditoría, diagnóstico y relevo prospectivo del 20 de diciembre

## Resultado económico disponible

Se aplicó el [prerregistro de Muse](PREREGISTRO_VWAP_SHADOW.md), publicado en `87dd79b`, al diagnóstico histórico del 2 de enero al 18 de diciembre de 2026. Las 243 sesiones de cada ETF aportaron sus 18.918 barras esperadas. Se observaron 30 señales en 28 días (13 SPY y 17 IWM). La apertura de la siguiente barra y la apertura 60 minutos después son proxies de precio medio. El retorno direccional medio fue −9,39 pb. Se emparejaron 16 señales en 14 días: señal menos control **−5,96 pb**, frente a la predicción previa de al menos +5 pb. IC descriptivo del 90 % por bloques del día del evento: [−26,80; +13,65] pb. El tamaño, el solapamiento posible de días de controles y la selección de la familia limitan su interpretación.

| Brazo diagnóstico, USD 10.000 hipotéticos por evento | Evidencia | Resultado |
|---|---|---|
| ETF largo | 17 operaciones con precios de barra: componente direccional −219,00 USD, cruce modelado 33,33 USD y comisiones 34,00 USD | Subtotal **−286,33 USD** (−16,84 por largo), con costos dobles **−353,65 USD** (−20,80 por largo). Antes del devengo de BIL del saldo residual. |
| ETF corto | 13 señales sin préstamo verificable en la entrada | La regla asigna efectivo. Importe histórico indeterminado sin yield archivado en E. |
| Vertical | Sin archivo histórico con la primera NBBO por pata y por evento requerido por el protocolo | Neto indeterminado. Las barras de QC utilizadas en la auditoría no sustituyen ese archivo. |
| Efectivo BIL | Falta la serie histórica de yield SEC de 30 días conocida en cada E | Neto indeterminado. El primer yield prospectivo se archivó localmente el 20 de diciembre. |

Los subtotales suman mediciones independientes, no una trayectoria compuesta de una cuenta. Ningún dato del diagnóstico se ha pasado al registro prospectivo. La comparación íntegra de los tres brazos queda pendiente. El histórico no apoya elevar la estrategia a PAPER ni prueba que su esperanza futura sea negativa.

[Motor, cobertura y reproducción del diagnóstico](diagnostico_senal/README.md). El comando `python diagnostico_senal/desglose.py RUTA_PRIVADA/registros.jsonl` reconstruye el subtotal largo y el intervalo pareado a partir de sus salidas privadas.

## Dónde se perdió dinero en las operaciones anteriores

El [backtest diagnóstico reproducible de QC](auditoria_qc/README.md) terminó con 0 órdenes. Cinco operaciones independientes, 4.923 minutos completos y ocho salidas permitieron contrastar la ejecución simulada de casos y controles. Los datos de los dos stops son:

| Caso | Variación del vertical de mid a mid | Cruce de entrada | Cruce de salida | Comisiones | Neto observado en v2 |
|---|---:|---:|---:|---:|---:|
| SPY | −936,00 | −8,00 | −8,00 | −5,20 | **−957,20** |
| IWM | −26,00 | −24,00 | −1.142,00 | −10,40 | **−1.202,40** |

En SPY el cruce del stop se produjo entre la última barra de la tarde y la primera de la mañana. En IWM el ancho bid/ask de la call corta llegó a 105,25 veces su mediana anterior durante la posición. La descomposición toma el mid como referencia contable; con una horquilla excepcional, ese propio mid es incierto. La simultaneidad y el tamaño efectivo del combo dentro del minuto permanecen sin verificar. Se conserva íntegra la pérdida original. [Contraste independiente del subyacente](auditoria_qc/CONTRASTE_INDEPENDIENTE.md) · [Resolución disponible](auditoria_qc/CAPACIDAD_NBBO.md).

## Captura prospectiva en Windows

Inicio previsto: lunes 21 de diciembre de 2026. A este corte hay **cero eventos prospectivos**. No se distribuyen barras, NBBO ni tenencias de cuentas. El primer corte con resultados reales requiere la sesión del mercado y cotizaciones recibidas y archivadas correctamente.

La tarea local de observación `Codex-Muse-VWAP-Shadow` está programada a las 09:20 ET de lunes a viernes hasta la revisión de seis meses, inclusive el 21 de junio de 2027. El calendario XNYS resuelve festivos y cierres anticipados. El programa usa el usuario interactivo de Windows, el intérprete aislado y el puerto PAPER 4002, sin llamadas al modelo ni órdenes. El equipo debe estar operativo con sesión de usuario iniciada. En la comprobación dominical, el horario de la próxima sesión pasó y la ejecución fuera de sesión devolvió 0; el puerto PAPER no estaba en escucha. La prueba de captura con cotizaciones reales sigue pendiente.

`codigo/jornada.py --private-dir RUTA_PRIVADA` refresca el yield del emisor y ejecuta el recorder; los resultados locales acumulados se guardan bajo `informes/`. Un día de captura perdida queda en cobertura como incompleto/desconocido, incluso si Windows no llegó a lanzar el observador. [Reglas de importes y atribución](ECONOMIA.md). La ausencia de un dato de mercado no se convierte en un retorno cero.
