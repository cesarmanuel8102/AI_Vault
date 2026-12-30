# Panel Yoel: investigación reproducible

> For agentic workers: ejecutar tareas acotadas y revisar el conjunto antes de publicar. La autorización de César para avanzar ya está dada; no se necesita una nueva aprobación del plan.

**Goal:** convertir el mandato del panel en experimentos ejecutables, comprobar la nueva contabilidad y correr lo que permitan los datos y accesos reales.

**Architecture:** laboratorio de investigación separado en `docs/desafio/yoel_apertura/panel_experimentos/`. Las fuentes existentes permanecen intactas. Código puro verificable localmente; generadores de variantes QC fijados a las fuentes exactas; ejecutor con recibos y reanudación; recolección IBKR de solo datos.

**Tech Stack:** Python estándar, unittest, LEAN/QC mediante cliente existente cuando haya autenticación, ib_insync ya utilizado por el propietario en Windows.

**Spec:** mandato de César en conversación: captura, pérdidas y ampliación; parámetros de uno en uno, resultados auditables y discusión adversarial. Base remota `8bd3474df8bedb62048de0ca12ddc55a54c5e508`, árbol `db6de458e079de583bd1f795b95f746e1e28feea`. La copia Git local es una instantánea parcial obtenida con el conector autorizado; no equivale a la historia remota.

**Global Constraints:** no órdenes ni cambios de servicios Day1; no modificar aprobaciones ni mandatos; preservar resultados negativos; separar pruebas funcionales, sensibilidad de costes y backtest económico; no usar datos futuros; no sobreescribir experimentos ajenos ni borrar Object Store; no presentar una prueba sin ejecución como resultado.

**Review Focus:** multiplicadores de opciones/acciones y ejercicios; causalidad de TP neto; paridad de parámetros predeterminados; ranking con corte 09:25; umbrales exploratorios; reanudación sin duplicar corridas; incertidumbre de timestamps y datos.

## Tareas

- [x] Fijar fuentes actuales con verificación de bytes contra GitHub y crear worktree aislado.
- [x] Auditar 143 entradas y todos los portfolios publicados; actualizar sensibilidad manteniendo ejercicios y acciones.
- [x] Implementar PER-01 (retirar condición direccional solo en M5) y CAP-01 (TP por liquidación neta estimada), con control intacto y pruebas.
- [x] Implementar selección top-k y filtro de spread como experimentos separados; conservar top-1 y corte causal.
- [x] Preparar runner QC acotado, manifiestos, registros, exportador QC y capturador IBKR.
- [x] Ejecutar pruebas locales y auditorías; intentar la vía QC y registrar su bloqueo concreto.
- [x] Revisar código y evidencia entre especialistas; corregir problemas materiales.
- [x] Preparar entrega en rama aislada, resultados, Mermaid y bloqueos precisos; publicación vinculada al PR de esta entrega.
- [ ] Ejecutar los backtests económicos nuevos: requiere entorno QC autenticado y datos/recursos disponibles.
- [ ] Conciliar controles nuevos fill por fill con procedencia QC; interpretar candidatas y probar interacciones posteriores.

## Matriz mínima

| ID | Única variación | Control |
|---|---|---|
| PER-01 | `m5_requires_underlying_adverse`: true → false | M5, pérdida bid -25%, resto idéntico |
| CAP-01 | `tp_basis`: gross_bid → net_liquidation_estimate | TP 10%, misma ejecución y señales |
| SEL-02 | `rank_k`: 1 → 2 | mismo universo, scoring y corte 09:25 |
| LIQ-01 | `max_entry_spread_pct`: desactivado → 0.10 | mismo favorito; rechazo deja efectivo |

CAP-01 requiere estimador explícito de comisiones/slippage y trazas; SEL-02 requiere nuevo ranking ordenado antes de simular. El umbral LIQ-01 se registra como exploratorio porque el 10% ya se observó en el estudio publicado.

## Estado al iniciar

El sandbox ejecuta Python. No tiene acceso verificado a la red Tailscale de Windows ni motor LEAN local instalado. Los datos IBKR ya recibidos aquí son de QQQ y no bastan para reconstruir las opciones históricas 2020–2026. La compilación y los backtests QC se declararán pendientes si no se obtiene una sesión autenticada.
