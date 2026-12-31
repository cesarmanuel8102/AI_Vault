# NVDA V29 · prerregistro anterior a QC
**Autorizar V29 exploratoria.** Principal H1+H2+H3+H4 sobre V27-H1, 16 combinaciones y ridge núcleo sin variables nuevas. Mantener contrato, minuto de decisión y salida heredada. Etiqueta neta realizada, compras fallidas como efectivo.

Eliminar duplicidades entre H1 y H4. H2 incluirá control de retardos invertidos estrictamente históricos. H3 principal conservará sus cuatro contratos. Extensión independiente únicamente con segundo vencimiento e interés abierto contemporáneo verificables, sin inferirlos de tamaños publicados.

Sin cobertura, aplicar modelo equivalente sin bloque ausente. Sin modelo, conservar referencia.

**Objeción decisiva.** Las dos compras rescatadas son casos conocidos. Reproducir la regla V27-H1+H2 íntegra y atribuirlas separadamente, sin seleccionarlas retrospectivamente.

**Rechazo.** Exigir menor error común, mejora estresada simultánea al 95 % frente al núcleo y referencias, resistencia sin mejor jornada, drawdown no agravado y réplica temporal. Separar ganancias sacrificadas, pérdidas evitadas y cobertura.

## Discusión en orden H2, H4, H1, H3

**Objeción.** SMH y QQQ contienen NVDA. Su movimiento simultáneo puede reflejar reacción común o influencia de NVDA. V25 ya incorpora retornos contemporáneos de ambos.

**H2.** Al decidir en j, calcular retornos logarítmicos de j−10 a j−5 para QQQ, SMH−QQQ, AMD−SMH y AVGO−SMH. Añadir respuesta NVDA de j−5 a j como control común. Orientar por sentido en calls y puts, usar magnitud absoluta en strangles. Ridge 0,1 trimestral, ocho trimestres anteriores, mínimo 100 ventanas, una observación por decisión. Vetar si neto esperado negativo.

**Cobertura.** Exigir barras reales sincronizadas, sin relleno. Sin soporte conservar V27-H1.

**Falsación.** Comparar ocho marginales, modelo sin retardos y desfase inverso. Rechazar sin ventaja estresada, resistencia sin mejor jornada y réplica temporal.

**Objeción.** DYN conserva volumen y cierres NVDA, pero no identifica agresores ni absorción real. V25 ya incorpora volumen 5/15. Duplicarlo distorsionaría la penalización.

**H4.** En el minuto de decisión, añadir cuatro variables sobre barras completas: logaritmo del volumen quinqueminutal respecto a la mediana del mismo horario de veinte sesiones anteriores, cambio logarítmico frente al quinquenio previo, volumen relativo multiplicado por uno menos eficiencia direccional y divergencia entre volumen firmado por cierres y retorno orientado estandarizado. Invertir puts y usar desplazamiento absoluto para strangles.

Ridge trimestral, ocho trimestres anteriores, mínimo 100 ventanas. Vetar únicamente ante neto previsto negativo. Sin datos, conservar referencia.

**Falsación.** Ocho marginales emparejados, compras fallidas como efectivo, cobertura explícita. Rechazar sin ventaja estresada simultánea, resistencia al mejor día y réplica temporal.

**Objeción.** `DYN.py` dispone de tamaños publicados por minuto, sin agresor, cancelaciones ni profundidad. V25 ya incorporaba desequilibrio de tamaños. Reutilizarlo aisladamente difícilmente demuestra información incremental.

**H1.** En el minuto de decisión calcular por pata \(I=(B-A)/(B+A)\), con tamaños bid y ask. Añadir al ridge la media entre patas, su cambio desde el origen y el volumen firmado aproximado de NVDA durante cinco minutos, normalizado por volumen total. Usar exclusivamente barras completas contemporáneas. Entrenar trimestralmente con ocho trimestres previos y mínimo 100 ventanas. Vetar si el neto previsto es negativo.

**Cobertura y falsación.** Sin datos, conservar V27. Informar cobertura por estructura y minuto. Exigir mejora estresada en ocho contrastes marginales, resistente al mejor día y replicada temporalmente.

**Objeción.** `DYN.chain_()` suscribe únicamente el vencimiento de referencia. `quotes_()` recoge precios y tamaños, sin acreditar interés abierto contemporáneo. No inferir estructura temporal ni concentración OI mediante tamaños cotizados.

**H3.** En el minuto de decisión calcular IV anualizada mediante `varfit` sobre medios válidos de los cuatro contratos originales c,p,C,P. Añadir pendiente IV(C)−IV(P), curvatura [IV(C)+IV(P)−IV(c)−IV(p)]/2 y sus cambios respecto al minuto anterior, conservando strikes y vencimiento. Exigir cotizaciones contemporáneas completas en ambos instantes, sin relleno. Sin cobertura, conservar modelo equivalente sin H3.

**Falsación.** Ridge trimestral, ocho trimestres previos, mínimo 100 ventanas completas. Comparar ocho marginales sobre casos comunes, informar cobertura por estructura y exigir menor error y ventaja estresada simultánea, resistente sin mejor jornada y replicada temporalmente.

## Reglas definitivas
V27 H1 y V27 H1+H2 íntegros en 16 y 17. Máscaras 0–15, bits H1=1 H2=2 H3=4 H4=8. Máscara cero ridge núcleo y 15 primaria sobre las oportunidades que V27 H1 intenta comprar. Comparar las 16 también sobre el conjunto con rescates de V27 (índices 24–39). Pruebas separadas 18 H2 con retornos contemporáneos frente a respuesta anterior, 19 H3 con pendiente entre vencimientos, 20 H3 con pendiente y concentración de interés abierto. 21 efectivo. Mantener V26 anticipación y salida, minuto de entrada e instrumento, sin reintentos. Etiqueta neta de compra contrafactual de referencia y salida heredada antes de vetos para amplias y admitidas, incluyendo intentos fallidos como efectivo. Modelo continuo, no operar solo si pronostica pérdida. Sin variables, replegarse al subconjunto observable. Sin 100 ventanas completas o sin núcleo conservar compra original. Extensiones y control invertido vuelven a H3 o núcleo respectivamente. Revisión trimestral con ocho trimestres anteriores, una fila por ventana, ridge 0,1 estandarizado, intercepto libre. Núcleo incluye retorno propio orientado, put y doble, reloj de decisión, horario, régimen, indicador de admisión preseleccionada, prima y horquilla al decidir.

H2 orden temporal retardado como en debate. H4 mediana estricta de 20 sesiones anteriores al mismo minuto, divergencia entre volumen por signo del cambio y retorno sobre norma de movimientos. H1 incluye tamaños cotizados, cambio desde el origen y presión aproximada por cuerpo de vela, distinta del signo cierre a cierre de H4. Absorción y flujo son proxies. H3 IV anualizada en reloj de mercado y cuatro contratos sobre strikes fijos. Extensión añade siguiente banda disponible con par ATM, después HHI de las cuatro referencias con interés abierto sellado en tiempo y disponible en QC. No asumir cobertura. Faltantes sin interpolación.

56 contrastes simultáneos por tramo (32 marginales, primaria frente a núcleo y dos referencias, 16 políticas en rescates vs base, 3 mecanismos y 2 contrastes H2 y H4 vs referencia), bootstrap mensual de 30.000 y máximo absoluto centrado de diferencial estresado. MAE común en compras de referencia y observaciones con bloques completos, mostrar soporte. Neto tras costes V27 y criterio del juez en los tres tramos. Todo exploratorio, histórico reutilizado.
Enmienda anterior a QC. Banda ampliada a 57 incluyendo 20 vs 19. Cobertura y diferencia de error pareadas sin repliegues en marginales y controles de mecanismo. HHI requiere cuatro lecturas positivas de idéntica fecha y hora verificadas en caché sin relleno, antigüedad máxima cinco días naturales. La ausencia en veinte sesiones consecutivas completas limita H4 tras cierres anticipados.
