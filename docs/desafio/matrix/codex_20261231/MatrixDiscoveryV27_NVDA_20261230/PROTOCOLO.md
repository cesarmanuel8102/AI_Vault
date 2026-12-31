# NVDA V27 · protocolo previo a QuantConnect

**Autorizar V27 exploratoria.** Principal H1+H2+H3+H4 sobre V26-14, 16 combinaciones y controles V26-14, V26-15 y espera5. V26-14 procede de selección retrospectiva.

H1 según propuesta, con etiquetas contrafactuales históricas y prioridad absoluta. H2 exclusivamente sobre vetos reconstruidos fuera de muestra, incluyendo compras fallidas.

H3 entrenará todas las variantes V26. Excluir velocidad redundante, anualizar correctamente IV y calcular griegas al inicio del último intervalo.

H4 utilizará contrato original y compra prevista antes del veto, trayectoria posterior efectiva y máximo observable. Modelo independiente. Primera salida válida entre H4 y la política heredada, modificada por H3 cuando corresponda.

**Objeción.** H4 únicamente adelanta ventas, pudiendo destruir convexidad.

**Rechazo.** Exigir mejora estresada frente a controles, límites inferiores simultáneos positivos al 95 %, resistencia sin mejor jornada, drawdown no agravado y réplica temporal. Medir ocho marginales por hipótesis, cobertura y ganancias sacrificadas.

## Debate en orden de prioridad

**Objeción.** V26 ya incorpora cambios de bid, medio y spot. Dividirlos por cinco duplica información y altera la penalización ridge. Además, `varfit` devuelve volatilidad acumulada σ√T. Confundirla con IV atribuiría al mercado el deterioro mecánico del reloj.

**H3.** Conservar disparador +11…+58 y objetivo V26. Añadir aceleración del medio entre dos quinquenios consecutivos, delta×Δspot, ½gamma×Δspot², cambio de IV anualizada y minutos restantes. Calcular griegas al inicio del último quinquenio, por pata, con multiplicador 100. Guardar cotizaciones individuales contemporáneas. Sin datos válidos, recuperar V26.

**Falsación.** Ridge 0,1 trimestral, ocho trimestres previos, peso unitario por ventana. Comparar ocho marginales, error predictivo sobre estados comunes y neto estresado. Rechazar sin mejora resistente al mejor día y réplica temporal.

**Objeción.** Retroceder desde un máximo observable es frecuente incluso en grandes ganadoras. Proteger cualquier plusvalía puede truncar precisamente la convexidad rentable. H3 también puede confundir cambios contemporáneos de griegas con capacidad de anticipación.

**H4.** Entre +11 y +58, exigir beneficio liquidable positivo tras costes, bid inferior al máximo desde la compra efectiva y deterioro conjunto de `state()` V26. Ridge trimestral independiente, λ=0,1, ocho trimestres anteriores, mínimo 100 ventanas amplias, peso unitario por ventana. Variables adicionales: retroceso relativo a prima pagada, edad del máximo y beneficio relativo. Predecir bid +60 menos siguiente bid ejecutable. Si negativo, vender al siguiente bid. Conservar la primera salida entre H4 y la heredada.

**Falsación.** Ocho contrastes marginales emparejados. Separar ganancias protegidas y sacrificadas. Rechazar sin ventaja estresada simultánea, resistente al mejor día y replicada temporalmente.

**H1.** Reutilizar el régimen V22 observable al origen: expansión si la suma de retornos logarítmicos cuadrados de NVDA durante los últimos 15 minutos supera la de los 15 anteriores. Cada trimestre estimar el neto medio histórico de V26-14 por régimen sobre admitidas de ocho trimestres anteriores, incluyendo efectivo, con diez pseudocasos de la media conjunta. Exigir diez ventanas del régimen. Vetar si la estimación es negativa, sin rescate H2. Sin soporte, conservar V26-14.

**Objeción.** Solo 148 admitidas. El filtro puede confundir régimen con periodo y sacrificar grandes ganadoras.

**Control.** Comparar contra veto por media conjunta y ocho pares sin H1. Rechazar sin mejora estresada simultánea, resistente al mejor día y replicada temporalmente. Mantener etiquetas contrafactuales V26-14 incluso en ventanas vetadas.

**Objeción.** V26-14 solo veta compras previstas a +6. Las anticipadas exigen expectativa positiva. Aprender recuperación sobre todas las caídas introduciría una población distinta de los vetos reales.

**H2.** Reconstruir en sombra `plan()[6]` también para candidatas amplias, con modelos vigentes entonces. Conservar exclusivamente vetos históricos. Etiqueta igual al neto contrafactual comprando al ask +6 y aplicando salida V26 original, incluyendo compras fallidas como cero. Cada trimestre ajustar ridge 0,1 sobre ocho trimestres anteriores, mínimo 100 ventanas, usando estructura, deterioro esperado, retorno orientado y horquilla a +5. Rescatar únicamente si predice neto positivo. H1 prevalece.

**Falsación.** Comparar ocho marginales, rescatar todos y mantener veto. Exigir ventaja estresada simultánea, resistente sin mejor jornada y replicada temporalmente. Sin soporte, conservar veto.

## Implementación congelada

Orden H3, H4, H1 y H2 dentro de cada ventana. Bits H3=4, H4=8, H1=1 y H2=2. Control 0 V26-14, 16 V26-15, 17 espera5, 18 sin vetos con anticipación y salida V26, 19 media conjunta negativa con soporte H1, 20 efectivo. Comparar todos en simulación conjunta. V27 primaria 15.

H3 usa dos intervalos consecutivos de cinco minutos. Se aproxima IV con volatilidad total del precio medio dividida por raíz de minutos bursátiles restantes / (252 × 390), tipos y dividendos nulos. Griegas en dólares, variación de IV media entre patas. H4 emplea último máximo ya observado incluido minuto de compra, bid y prima de la estructura. H3 y H4 estiman ventaja de mantener hasta +60 sobre salir desde el siguiente bid. H2 usa reloj fijo +5, ridge sin interacciones con el reloj. Cuando la estimación no existe se conserva la regla heredada. H1 usa solo carteras admitidas V26-14. Costes, liquidez, cobertura con efectivo, sin reintentos, lotes, horizontes y periodos V26 inalterados.

32 contrastes marginales más primaria frente a 0,16,17 y dos controles de mecanismo H2 vs 18 y H1 vs 19. 30.000 remuestreos mensuales por tramo, límite inferior con máximo absoluto simultáneo sobre esos 37 contrastes de neto estresado. Umbrales del juez por tramo. Reportar error absoluto de continuación en estados comunes con peso por ventana. Solo backtesting, sin flujo de órdenes del broker.
