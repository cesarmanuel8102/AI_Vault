# Comité adversarial previo V12

**A · Agotamiento previo.** Usar exclusivamente cierres y volúmenes formados hasta t. Orientar retornos por +1 para call, −1 para put y signo del retorno previo de 15 minutos para strangle.

Cuatro variables continuas:

1. Desaceleración, retorno orientado de los cinco minutos anteriores menos el de los últimos cinco.
2. Retroceso desde el extremo favorable de los últimos 15 minutos, en pb.
3. Ineficiencia, uno menos desplazamiento absoluto dividido por suma de desplazamientos absolutos de 15 minutos.
4. Divergencia de volumen, desaceleración multiplicada por logaritmo del cociente de volúmenes de ambos tramos, últimos sobre anteriores.

Denominadores nulos, valor neutro. Sin veto automático.

**Objeción a D.** Anclar los tres horizontes al EV de +60 introduce desajuste temporal. Exigir control sin ancla. En V11, prolongar tres posiciones sacrificó 1.358 USD.

**B · Duración condicionada al catalizador.** Reutilizar Tiingo NVDA deduplicado de V11, con retraso mínimo de 15 minutos. Congelar cuatro variables en t:

1. Logaritmo de uno más titulares entre 15 y 60 minutos.
2. Igual conteo entre 60 minutos exclusivos y 24 horas.
3. Presencia de titulares de resultados según vocabulario V11 en 24 horas.
4. Presencia de titulares sectoriales según vocabulario V11 en 24 horas.

Sin actividad verificable en siete días, conservar modelo sin B. Excluir filings por cobertura histórica desigual.

**Objeción a D.** Anclar todos los horizontes al EV de 60 minutos puede confundir duración informativa con deterioro temporal de la prima. Exigir control idéntico sin B y medir mejora marginal del MAE por horizonte y neto estresado frente a ambas bases.

**C · Presión de continuación.** Usar exclusivamente barras reales cerradas en t. Definir orientación d=+1 para call, −1 para put y signo del retorno previo de quince minutos para strangle, cero si empate.

1. Impulso relativo: d × (retorno NVDA − retorno SMH) de quince minutos.
2. Persistencia: d × promedio de signos de los últimos quince retornos.
3. Presión de volumen: d × suma de volumen firmado por retorno de minuto dividida por volumen total de quince minutos.
4. Aceleración: d × diferencia entre retorno de los últimos cinco minutos y los cinco anteriores.

Estandarizar únicamente con entrenamiento. Sin volumen, presión cero.

**Objeción a D.** El EV de V5-B corresponde a 60 minutos. Anclar igualmente +16 y +90 puede confundir presión predictiva con corrección sistemática del horizonte. Exigir control ridge sin C por horizonte.

**D — Valor económico restante.** Cuatro variables observables en t, agregadas por estructura y expresadas en USD:

1. Valor extrínseco al medio menos valor intrínseco.
2. Coste temporal hasta cada horizonte, revalorando con spot e IV constantes.
3. Vega monetaria ante un punto porcentual adicional de IV.
4. Horquilla completa más comisiones de ida y vuelta.

**Regla.** Para cada horizonte, entrenar ridge sobre neto realizado menos EV V5-B original de 60 minutos. Añadir exclusivamente el residuo previsto, evitando descontar costes dos veces. Elegir máximo positivo entre horizontes compatibles y efectivo. Sin cobertura, mantener +60 original.

**Objeción a C.** La presión de continuación puede anticipar correctamente el desplazamiento y perder dinero por deterioro temporal y contracción de IV.

**Falsación.** Exigir menor MAE económico y mejora estresada frente a ambas bases.

## Juez

**Fallo vinculante V12.** Aprobar dieciséis políticas ancladas por universo, V5-B y V10-C, conservando candidatas y contratos originales. Decidir exclusivamente en t entre +16, +60, +90 y efectivo.

- **A.** Eliminar desaceleración y su interacción para evitar duplicidad con C. Conservar retroceso, ineficiencia y logaritmo del cociente de volúmenes consecutivos de cinco minutos.
- **B.** Cuatro variables Tiingo propuestas. Sin cobertura verificable, aplicar modelo equivalente sin B.
- **C.** Mantener impulso relativo, persistencia, presión de volumen y aceleración. Orientación común según panel.
- **D.** Extrínseco, vega, fricción y deterioro temporal **específico de cada horizonte**, con spot e IV constantes. No descontar costes nuevamente.

Entrenar tres ridge independientes, λ=0,1, intercepto libre, indicadores put/strangle, prima, IV y tiempo restante comunes. Estandarización histórica. Ocho trimestres anteriores, mínimo cien ejemplos con tres salidas puntuales. Sin cobertura, conservar +60.

Objetivo anclado: neto realizado menos EV original de +60. Directo: neto realizado. Controles anclado y directo sin factores, directo ABCD y horizontes fijos. Elegir máximo positivo, desempate +60, +16, +90.

Exigir mejora del MAE por horizonte y neto estresado incremental ajustado sobre ambas bases, resistencia sin mejor día, riesgo no agravado y confirmación inédita.
