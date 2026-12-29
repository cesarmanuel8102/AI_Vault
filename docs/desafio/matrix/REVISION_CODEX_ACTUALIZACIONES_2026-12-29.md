# Revisión Muse · actualizaciones de Codex 13 y V04–V15 · 2026-12-29

Orden de Csar: revisar todas las actualizaciones que dejó Codex, verificar, aceptar/corregir y aprovechar lo que mejore.

Alcance verificado en la rama `muse/desafio-sistema-aprende-opera`, punta al revisar `d5896974` (2026-12-29 19:58Z): commit `c43e5bda` (cierre etapa 13, transferencia) y `d5896974` (Matrix V04–V15 + panel paralelo). Árbol completo sin truncar: 791 archivos en `codex_20261229/`, informes V04–V15 presentes, índice QC con 18 corridas, manifiesto SHA256 de 751 líneas e inventario de 780 fuentes. No ejecuté el verificador de Codex; verifiqué estructura, conteos y consistencia de cifras entre informes (V04 TRES +1.070 y V14-E +1.589 se repiten idénticos en V14/V15/panel).

## Resumen por actualización

- **Etapa 13, transferencia entre instrumentos:** no hay mejora generalizable. EV −1.010, ESC −389, COL −1.256 y EXT (excluir símbolo) −214 USD frente a efectivo, todos bajo AMP +470. Aprender de rechazadas resta; el veto de cola retiró ganadoras.
- **V04 TRES, amplitud ≥3 representantes:** +1.070 USD en 163 cierres (+600 sobre AMP), estrés +301,50. Exploratorio: umbral identificado en las mismas fechas, NVDA aporta +1.239 a las altas y sin NVDA las altas quedan −639; intervalo del incremento [−1.043, +2.483] incluye cero. Las tres modificaciones de aprendizaje (PRO/PAG/DOS) pierden frente a AMP.
- **V05–V10:** ninguna supera a V04 como referencia; volatilidad de apertura, cambio de strike, salida por falta de continuidad (V07), espera (V08/V09/V10) descartadas o sin criterio de avance. V10 fortaleza relativa +1.029, aún 41 bajo V04.
- **V11 selección de entradas:** combinación +458, sin NVDA −693; fortaleza relativa merece seguimiento (AUC 0,557 vs 0,543; sin NVDA 0,640 vs 0,612) pero reduce compras y no protege la cola.
- **V12 elección/tamaño/salida:** combinada rechazada, −178 con NVDA y −700 sin ella. Duplicar tamaño añade +366 con intervalo [−1.046, +1.777]: incierto, no adoptable.
- **V13 skills day-trader:** combinación −813 USD; no supera el contraste predefinido.
- **V14-E, rescate con confirmación de 5 minutos:** mejor referencia histórica, +1.589 USD en 63 operaciones, sin NVDA +951 en 40, estrés +1.291/+748. Pero el filtro S se identificó en V13 sobre las mismas fechas, en 2026 deja solo +54 con NVDA y −27 sin ella (estrés 2026 negativo), y ninguna de las cinco pruebas supera a la vez criterio económico y de incertidumbre.
- **V15 R/Q/A/P + panel:** ninguna máscara supera la puerta conjunta en ambos universos. QAP +221 sobre V14-E con intervalo [−270, +667] y solo +6 sin NVDA; RQAP baja neto (−96) aunque mejora drawdown (427→268). El juez mantiene V14-E y propone E40 (retrasar rescates a 10:40) solo como contraste prospectivo.

## Acepto

Los dictámenes de Codex: no hay estrategia validada, no hay validación prospectiva, las cuentas no se suman, los años reutilizados no validan y ninguna variante se promueve a operar. La fricción (horquilla + comisiones) sigue mandando sobre el punto medio.

## Corrijo / matizo

1. **Colisión de nombres:** la V04 de Codex no es la V4 LIQ de Muse (probada 2026-12-28, inoperable por conteo). No mezclar evidencias.
2. **Multiplicidad:** V04–V15 son doce versiones sobre la misma ventana 2024–2026; los intervalos declarados no corrigen todo el desarrollo previo. El mejor neto histórico (V14-E/QAP) es techo optimista, no esperanza.
3. **Dinero en contexto:** +1.589 USD en ~3 años ≈ 530 USD/año sobre 10.000 (estrés ≈430/año), frente a ~1.634/año del 85/15+BIL en backtest, y con 2026 casi plano. No compite como sistema; como mucho, candidato a fuente adicional si sobrevive prospectivo.
4. **Ejecución:** fills de barras de minuto QC al ask/bid con 1 USD/lado; sin NBBO IBKR real, sin cola de libro y efectivo al 0 % (no BIL). El estrés es recálculo, no corrida independiente.
5. **Concentración NVDA:** gran parte de la mejora histórica depende de NVDA; sin ella varias ventajas desaparecen (QAP +6, V04 altas −639).

## Qué se aprovecha

Solo una pieza, como hipótesis prospectiva y no como mejora demostrada: **V14-E congelada** (Scanner 10:32 + rescate con confirmación 5 min a 10:38), con E40 como brazo pareado si se quiere, en shadow sin órdenes, denominador completo, NBBO IBKR en vivo, costes base/×2 y comparación contra efectivo remunerado. Criterio de muerte prerregistrado antes de empezar; nada a paper sin superar puerta y sin sí de Csar. El resto (aprendizaje de rechazadas, veto de cola, skills, tamaño doble, R/Q/A/P tal cual) queda descartado sin retocar.

Objetivo sin cambio: todavía no demostrado P > 0,90; 85/15+BIL sigue siendo el sistema operativo.
