# Verificación Matrix — ELON ORB10/SPCX, brazos A y B

Pedido de Csar el 2026-12-24: antes de seguir, usar la Matrix que se estaba
haciendo para ver si los resultados se verifican. Recomputación independiente
desde los logs primarios de QuantConnect (no desde los resúmenes), con las
reglas que dejó la revisión experta de la Matrix: variables primitivas,
Pearson y Spearman, corrección de multiplicidad, estabilidad temporal,
leave-one-out, bootstrap por bloques semanales, contrafactual pareado A/B
mismo día y ningún peso afirmado con n insuficiente. Sin retocar parámetros
ni proponer filtros sobre la misma ventana.

Fuentes: `hidden_files/qc_lab/ELON_ORB10_SPCX_OOS_logs_2026-12-24.txt` y
`ELON_ORB10_SPCX_OPCIONES_logs_2026-12-24.txt`. Script y datos pareados en
`hidden_files/matrix/elon_matrix_verificacion.py`,
`elon_matrix_verificacion.json` y `elon_matrix_pareado.csv`.

## 1. ¿Las cifras se verifican? Sí, al céntimo y al conteo

- 79 operaciones en A y 79 en B, **79/79 pareadas por fecha**, sin duplicados
  ni huérfanas. Lado y hora de entrada coinciden en 79/79; el tipo de salida
  en 78/79.
- Recomputando A desde precios de entrada/salida: diferencia máxima contra
  el log de 0,00005 en bruto y 0,005R (redondeo del log). Compuesto neto
  **+10,75 % en base y +2,35 % con costes ×2**; esperanza **+0,160R / +0,028R**.
  Lo comunicado (+10,8 %, +2,4 %, +0,16R, +0,03R) queda verificado.
- Recomputando B desde fills: PnL **+USD 5.106,10**, ×2 **−USD 10.535,30**,
  esperanza **+0,045R / −0,202R**, fees implícitos USD 1.043,90. Verificado.
- La única discrepancia entre brazos es la ya declarada: 2026-10-15, A sale
  por SL (−1,08R neto) y B por TP (+1,46R, +USD 1.837). Sin esa operación B
  quedaría en +USD 3.269 y +0,027R; el veredicto de B no depende de ella,
  pero su base positiva sí se debilita.
- Mitades por calendario: +5,8 % y +4,7 % compuesto neto en A, como se
  comunicó. Por conteo (39/40): esperanza +0,186R y +0,134R.

## 2. Dirección y aritmética de payoff

- Dirección correcta hasta TP: 39/79 (49,4 %); SL 37; tiempo 3 (2 ganadoras).
  Acierto en P&L neto A: 51,9 %.
- Ganancia media neta A +1,33R, pérdida media −1,11R: el acierto de
  equilibrio neto es 45,3 % en base y **50,7 % en ×2**. El 51,9 % observado
  supera el primero con margen y el segundo por un pelo: ahí vive la
  fragilidad del ×2.
- En B: ganancia media +1,26R, pérdida −1,20R, equilibrio 48,8 % en base
  (acierto 50,6 %) y **54,9 % en ×2** (acierto 46,8 %). No llega.
- Coste medio en A: 0,132R por operación en base sobre una esperanza bruta
  de +0,292R; en ×2 el coste (0,264R) se come ~90 % de la esperanza bruta.
- Pareado A/B: correlación de R 0,90 (Pearson), signo coincidente 76/79,
  diferencia media B−A = **−0,115R por operación**: esa es la fricción de la
  expresión en opciones medida contra su propio contrafactual, no contra
  cero. A gana y B pierde en 2 operaciones (dirección correcta, opción en
  pérdida); lo contrario solo en la discrepancia del 15-oct.

## 3. Estabilidad: qué aguanta y qué no

- **Bootstrap por bloques semanales** (19 semanas, más honesto que el iid
  comunicado): A P(esperanza>0) = **0,86 en base y 0,57 en ×2** (antes
  0,88/0,58); B = **0,60 / 0,15** (antes 0,62/0,09). Ninguna puerta se cruza.
- **Leave-one-out**: la media base de A se mueve entre +0,144R y +0,179R al
  quitar cualquier operación; sin las 5 mejores sigue en +0,075R. La base
  de A no es una operación con suerte. En ×2, sin las 3 mejores ya es
  negativa (−0,025R).
- B en base sin las 3 mejores: −0,032R. Su signo positivo depende de pocas
  operaciones. B en ×2 es negativa quitando cualquier operación
  (rango −0,23R a −0,17R): el descarte de B es robusto, no frágil.
- **Por mes (A, neto base)**: ago −0,4 % (n=10), sep +7,5 % (20),
  oct −3,5 % (17), nov +6,5 % (17), dic +0,6 % (15). Dos meses cargan el
  resultado; octubre lo devuelve en parte. Concentración temporal real,
  típica de n=79 en un solo activo post-IPO.
- Ambos lados de A positivos en base y ×2 (long +0,132R/+0,008R, short
  +0,185R/+0,046R); en B el long es negativo ya en base (−0,027R) y el
  short positivo (+0,112R), pero ambos negativos en ×2. Elegir lado ahora
  sería selección a posteriori.

## 4. Pesos Matrix: ninguno demostrado (como manda el método)

Variables primitivas examinadas: rango %, minuto de entrada, lado, precio,
y en B DTE, delta, prima/spot, spread de entrada/prima y moneyness.
20 variables × 2 coeficientes; con Bonferroni estricto (α=0,00125) solo
sobrevive una correlación, y es mecánica:

- **Rango % vs R neto de A, Spearman +0,39 (p=0,0004), Pearson ~0.** No es
  señal: con rango mayor, el coste fijo en pb pesa menos en R y el TP neto
  se acerca a 1,5R por construcción. De hecho, por mediana de rango, el
  rango bajo ganó más en media (+0,27R vs +0,05R; TP 57,5 % vs 41 %).
  Correlación de rangos y media cuentan historias opuestas: artefacto de
  la métrica R, exactamente el tipo de peso falso que la revisión Matrix
  advirtió. No se convierte en filtro.
- **Minuto de entrada**: Spearman −0,27 en A y B (p≈0,02/0,02), no sobrevive
  multiplicidad. Descriptivo: rupturas ≤09:44 (n=41) +0,32R en A y +0,28R
  en B; después (n=38) −0,01R y −0,21R. Coherente con un mecanismo (ruptura
  temprana = impulso; tardía = rango que ya se movió), pero medido sobre la
  misma ventana que lo sugiere: es hipótesis para el shadow prospectivo,
  no una regla.
- **Spread de entrada/prima en B**: Spearman −0,33 (p=0,003) y contra la
  diferencia B−A −0,35 (p=0,002); no sobrevive el Bonferroni estricto.
  Además está confundido: los días de spread bajo también fueron mejores
  en acciones (+0,36R vs −0,05R), así que el spread marca régimen del día,
  no solo fricción. Peso no demostrado.
- DTE, delta, prima/spot, moneyness y lado: sin correlación que sobreviva.
- **Modelo mitad/mitad** (ridge λ=10, variables primitivas): en A, R² fuera
  de muestra **−0,03** (peor que predecir la media de la primera mitad);
  en B, +0,02. Ningún modelo con estas variables predice la segunda mitad.
  Con n=79 frente al mínimo Matrix de ≥250 por familia, era lo esperado:
  la Matrix aquí verifica y descarta pesos, no los estima.

## 5. Veredicto de la verificación

1. **Las cifras comunicadas se verifican** desde los logs primarios, en
   conteos, totales, compuesto y esperanza, con una sola discrepancia
   entre brazos ya declarada y cuantificada.
2. **La señal en acciones (A) aguanta la verificación en base** —ambas
   mitades, ambos lados, leave-one-out y sin las 5 mejores— pero su ×2 es
   frágil (P=0,57 por bloques; sin las 3 mejores, negativa) y dos meses
   cargan el resultado. Promete, no valida; nada cambia respecto al
   veredicto anterior.
3. **La expresión en opciones (B) queda descartada con más fuerza**: su
   base depende de pocas operaciones y su ×2 es robustamente negativa
   contra su propio contrafactual (−0,115R de fricción media).
4. **Ningún peso Matrix está demostrado.** Quedan dos hipótesis con
   mecanismo para registrar en prospectivo, sin aplicarlas como filtro:
   ruptura temprana mejor que tardía, y spread como marcador de régimen.
   Si se arma el shadow, se registra el minuto de ruptura y el spread de
   la cadena aunque se opere en acciones, para medirlas fuera de muestra.

La decisión pendiente sigue siendo la misma: shadow prospectivo de la
señal en acciones sin órdenes, o cerrar la familia ELON.
