# Mapa ciclo Matrix v2 — diagnóstico conteos bajos y versión nueva (2026-12-27)

## Diagnóstico causa-efecto (conteo 2026 v1, dinero nunca visto)

Sesiones 247. postshock intentadas 2 / ejecutables 2; skewsat 8/6;
pin 10/7; liquidez 17/0. Mínimo 12.

1. **postshock: muere en la señal, no en la guarda.** 2/2 ejecutables:
   la conjunción VIXmáx5 ≥24 + giro 10 % + IV−RV ≥0,03 casi no ocurrió
   en 2026. Causa: umbral absoluto 24 en un año sin shock grande; la
   fase «ruptura/saturación» no se dio. No es fricción.
2. **skewsat: señal rara, guarda sana.** 6/8 ejecutables; skew ≥0,05
   girando ocurrió 8 veces en SPY solo.
3. **pin: techo de calendario.** Ventana 2-4 días al tercer viernes =
   máximo ~12 ventanas/año antes de guardas y sin solapar; 7 ejecutables
   es estructural, no mala suerte.
4. **liquidez: muere en la guarda.** 17 intentadas, 0 ejecutables: la
   conjunción crédito cruzado ≥8 % del ancho (≥USD 0,40) + horquilla
   ≤50 % del crédito + horquilla ≥0,12 es casi vacía a δ0,16. El
   split exacto por motivo quedó en el JSON Object Store v1
   (`reasons`) sin leer; v2 lo resuelve con embudo por filtro.
5. **Diseño común:** un solo símbolo (SPY), evaluación 10:30 única y
   sin solapar suprimen ocurrencias del mismo mecanismo/pagador.

Clave metodológica: el conteo fue ciego (sin campos de dinero), así que
rediseñar por conteo no contamina el dinero — pero v2 es **hipótesis
nueva**, no hereda evidencia v1, y no habrá v2.1 si vuelve a fallar.

## V2 prerregistrada (una corrida, congelada antes de dinero)

Cambios solo donde hay mecanismo, no donde conviene al conteo:

- **Universo SPY/QQQ/IWM**, mismo pagador por ruta. n efectivo =
  **fechas-cluster** con ≥1 ejecutable (correlación declarada; el
  conteo nominal no infla evidencia). Dinero solo si cluster ≥12.
- **postshock relativo con suelo:** VIXmáx5 ≥20 y ≥1,25× mediana VIX
  20d, giro ≤90 % del máximo, IV−RV ≥0,03. Mecanismo: shock es
  relativo al régimen; suelo 20 evita shock trivial en calma.
- **pinsem semanal** (mecanismo distinto declarado, no «el mismo pin»):
  2-4 días al viernes semanal, VIX ≤20, RV20 ≤0,18, condor δ0,16.
- **liquidez sin horquilla mínima:** se retira ≥0,12 (contradictoria con
  ≤50 % del crédito); quedan crédito ≥8 % ancho y horquilla ≤50 %
  crédito. Muerte si solo gana en pasivo supuesto.
- **skewsat igual** que v1 salvo universo.
- **Embudo por filtro** en el JSON: supervivientes por etapa
  (evaluadas→señal→estructura→NBBO→crédito→horquilla), reasons,
  ejecutables por símbolo y fechas-cluster.

Común intacto: entrada 10:30 ET, sin solapar por símbolo, riesgo
USD 100/op, tarifa USD 1,30/pata base y ×2, pasivo mid−25 %
medio-spread vs cruzado NBBO, salidas v1.

## Comité

- Escéptico: minería de denominador declarada; ≥12 nominal 55 %,
  ≥12 cluster con fill pesimista 30 %, esperanza >0 base y ×2 20 %,
  puerta 85 % 5-8 %. Condición: una corrida, cluster, sin v2.1.
- Proponente: P(≥12) postshock 45 %, skewsat 40 %, pinsem 88 %,
  liquidez 45 %; al menos una ~93 %; alguna cruza puerta ~8 %.
  Síntesis adoptada: conteo nominal probable, cluster y puerta
  improbables (escéptico 30 % / 5-8 %); v2 promete denominador,
  no dinero.

## Muerte sin retocar

Cluster <12 → inoperable y se cierra el mapa como descubridor (queda
sensor). Esperanza ×2 ≤0 o cruzada base ≤0 → muerta. Solo pasivo → muerta.

## BT listo para correr

`hidden_files/qc_lab/mapa_ciclo_matrix_v2_qc.py` (compila): proyecto
QC `MAPA_CICLO_MATRIX` (41756590) o nuevo, subir como `main.py`,
4 corridas `fase=conteo` 2026 rutas postshock/skewsat/pinsem/liquidez,
sin descargar logs; dinero solo rutas con cluster ≥12, leer JSON
`mapa_ciclo_v2_<ruta>_conteo_2026.json` en Research.
