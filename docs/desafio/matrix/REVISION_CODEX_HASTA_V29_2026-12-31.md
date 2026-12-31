# Revisión Muse · Entrega Codex hasta NVDA V29 · 2026-12-31

Punta revisada: `2acf5bd5c71ed6ea265a05ccff65a2f740e6a1da` (padre `262e33e2`), carpeta `docs/desafio/matrix/codex_20261231/`. Solo lectura por GitHub API; no se ejecutó código de terceros ni se hizo checkout (el clon falló el chequeo de riesgo de ejecución). Las cifras de informes se cruzaron con `resumen.csv` donde existe; no se verificaron fila a fila los CSV grandes ni el estado real en QuantConnect.

## Veredicto

La entrega es íntegra y trazable, y la cadena es una falsación progresiva bien documentada. **No contiene una estrategia validada ni prospectiva.** El patrón dominante: una variante secundaria elegida tras mirar el histórico se convierte en base de la siguiente versión, cuya combinación principal fracasa, y se rescata otra combinación a posteriori (V2-123 → V3-D → V5-B → V10-C → V13-A → espera5 → V26-14 → V27 H1/H1+H2 → V29 H3+H4+rescate). Los intervalos simultáneos ajustan multiplicidad dentro de cada versión, no la búsqueda secuencial entre versiones sobre las mismas fechas. Congelar cada protocolo no congela la búsqueda entre versiones: ese es el defecto PIT de investigación central, aunque no se encontró lookahead directo en el código principal.

## Integridad verificada

- 2.230 archivos y 36 carpetas de primer nivel exactos (131 directorios recursivos); árbol no truncado.
- README: 116 enlaces, 0 rotos; 36/36 carpetas enlazadas.
- `SHA256.txt`: 2.229 líneas, cobertura total menos él mismo; muestra de 142 entradas descargadas, 0 fallos de hash/tamaño/SHA1 de blob.
- `inventario.csv`: 2.253 filas = 2.225 publicadas + 28 reservadas no publicadas (25 `mf_signals_2022..2026.py` en E40/V16–V19 + 3 hive en V17); 91 derivados con columnas retiradas, 78 metadatos QC. Cruce con SHA256 perfecto en publicadas. Los hashes originales de transformados/reservados no son verificables desde el repo.
- `QC.csv`: 92 filas, 91 backtests distintos (duplicado V6 inicial/V6), 78 proyectos; 78 `True` con `.qc.json` y **14 `sin constancia`** sin él: Discovery V23 fallo01, V25 piloto; Specialist V1 fallo1, V2 X, V3 V3M, V4 V4, V7 V7, V8 V8, V11 V11, V16 HIST/HIST2, V20 intento1 ANT/DYN e intento2 DYN. Un ID no demuestra finalización; esas 14 no deben citarse como corridas confirmadas.
- Contenido duplicado: 665 archivos en 104 grupos idénticos (módulos repetidos entre versiones), patrón esperado, no accidente.

## E40 y Matrix general V16–V19

- E40 (esperar en rescates): −243 vs V14-E −185 en 2022–23; esperar mejora precio de rescates comunes (+91) pero una omisión por disponibilidad a +2 min lo borra. No rescatable como regla; sí el diagnóstico.
- V16: ningún veto adoptable; S (retroceso en calls) discrimina descriptivamente (+43 con NVDA, −92 sin). M casi no se prueba (3 vetos). Solo S-en-calls como hipótesis congelada.
- V17: Cancelar calls alertadas +276/+214 es la única candidata prospectiva, pero descubierta en V16 y medida en la misma muestra; el panel muestra que la ventaja sobre azar condicionado procede de AMD 2023. Invertir/Esperar/Reanudar/Persistir/ampliada: descartados correctamente.
- V18: H4 segundo puesto +631, pero 11/12 pares incluyen NVDA y sin NVDA depende de una jornada; más exposición (prima 12.134→14.031), no solo selección. H1 no se probó en titulares (0 rehabilitaciones): inoperante, no falsada. H2/H3 fuera.
- V19: ninguna supera adopción; 3.º/4.º puesto, veto sector/corr, contrato extra y mediodía destruyen neto o empeoran cola. Defecto: en libros con H1 hay sustitución de presupuesto si el 2.º es vetado, contra el «sin reemplazos» del comité.
- Defectos comunes: cinta `mf_signals_2022..2026.py` ausente (solo hashes), universo suplementario sin prueba documental de timestamp PIT, fills al ask/bid de cierre del mismo minuto sin latencia, salida sin stop con DD solo entre cierres, sizing fijo 1 contrato que mezcla exposición con selección.

## Specialist NVDA V1–V15

- V1: magnitud/cruce mejoran vs base horaria; dirección (~51 %) y especialista no. Sensor de magnitud/cola rescatable como insumo, no señal.
- V2: el motor es el veto de precio implícito (mediana > implícito), no predicción (Brier direccional empeora). EV>0 con independencia signo×magnitud y truncamiento 400 pb no filtra: multiplica operaciones y la fricción absorbe el bruto al mid.
- V3-D strangle en indecisión y V5-B (EV con IV variable, +4.886/103) son máximos retrospectivos; V5-B es el principal rescate para validación prospectiva congelada, nunca realizada. Transferencia AMD/TSLA/META negativa.
- V6–V10: vetos, strikes, recalibraciones y aprendizaje económico rechazan ganadoras; win rate sube, neto baja. V10-C (+100 excluyendo dos pérdidas) solo registro de riesgo en sombra.
- V11/V12/V14/V15: cortar, extender o proteger salidas destruye la cola que paga; +60 fijo gana por descarte. Espera incondicional de 5 min (+5.721) es hipótesis de ejecución retrospectiva, con signo contrario en ANT 2019–21.
- Concentración: strangle 23/02/2024 +1.239 (24 % de V13-A); V13-A solo +446 en 2025–26; ANT 2019–21 −898/15. Discrepancia protocolo/código: spot ATM en t−4, no t−2.

## Specialist V16–V22 y Discovery V23–V29

- Salidas dinámicas (V16–V20): clasificar signo, confirmar alertas (AUC 0,489), extender ganadoras (−1.736), estado por minuto (−5.158) y detectores deterministas pierden contra +60. Predecir indicadores (V21, 175) no equivale a predecir bid liquidable. V22 conjunto contrato/entrada/salida sobreajusta (estrés −232,50).
- V23 oráculo 13.747 es techo diagnóstico; E2/E3 pierden por cobertura. V24 siempre predice rango. V25 entrada secuencial 762 y aplicar a rechazadas −9.302: relajar selector falsado.
- V26 principal 4.855 vs espera5 4.439 pero DYN −244 y sin mejor día −369; H2+H3+H4 elegida después. V27 principal 2.589; H1 5.322/H1+H2 5.365 máximos descriptivos; rescate −67 en 4 ops; proteger ganadoras sacrificó 3.611 para proteger 709. V28 completa 4.856. V29 principal 5.130 < núcleo 5.547 < V27 H1 5.322; H3+H4+rescate 5.706 es máximo retrospectivo concentrado en 2019–21 (+353 de +341 global), 70 ops, sin contraste simultáneo directo programado.
- Base: 148 ventanas admitidas, tres cuentas de 10.000 reiniciadas sumadas sin componer; calentamientos solapados, tramos no independientes. Libros internos LEAN sin órdenes nativas; compra ask/salida bid de minuto, 1 contrato/pata, prima ≤1.000, comisión 1 USD/pata/lado; estrés duplica comisión y semihorquilla, sin latencia/cola/simultaneidad. Desde V22 el ledger por ventana no reserva caja ni bloquea solapes: insuficiente para entradas adicionales solapadas.

## Descartado que sí es útil

1. Veto de precio implícito / V5-B congelado y espera5 como hipótesis prospectivas separadas, con denominador completo.
2. Cancelar calls (V17) y segundo puesto (V18-H4) como sombras en fechas inéditas, vigilando concentración NVDA y prima.
3. Sensor de magnitud/cola V1/V4 y forma IV V29-H3 + volumen H4 como hipótesis débiles congelables; filtro régimen V27-H1 como reducción de riesgo a contrastar.
4. Descartas negativas sólidas: dirección 60 min, EV>0 truncado, transferencia entre activos, salidas dinámicas/extender/proteger ganadoras, liderazgo H2 V29, flujo H1 V29, ampliar a rechazadas, mediodía y duplicar tamaño.
5. Metodología: protocolos previos, controles pareados, descomposición mid/horquilla/comisión, estrés, bootstrap simultáneo y conciliación entre versiones. Su límite: todo sobre la misma muestra.

## V30 segunda entrada tras ganadora

Prior negativo: combina extender ganadoras (V19), intervenir sobre ganadoras (V27-H4) y ampliar cobertura selectiva (V23–V25), los tres castigados. Condicionar a «ganadora» selecciona trayectoria realizada y duplica delta/gamma/vega/theta correlacionados pagando otra horquilla; tamaño ≥1 no acredita segunda unidad. Solo tendría sentido como experimento pareado acotado: regla única congelada, disparador liquidable en minuto fijo, ejecución minuto siguiente, techo agregado de prima repartiendo el mismo presupuesto, salida común, denominador completo de ventanas originales, controles no-añadir / dos unidades al inicio / añadir incondicional / tras no-ganadora, ledger de cartera con caja y exposición, banda simultánea y réplica por tramo. Sin eso, V30 medirá sizing y selección, no timing.

## Conclusión

Nada validado, nada a paper por esta cadena. Lo defendible es congelar dos o tres hipótesis (V5-B/espera5, Cancelar/H4 general, H3+H4 NVDA) y medirlas prospectivamente en fechas inéditas con denominador completo, o cerrar la búsqueda histórica. Seguir versionando sobre 2016–2026 seguirá produciendo máximos retrospectivos.
