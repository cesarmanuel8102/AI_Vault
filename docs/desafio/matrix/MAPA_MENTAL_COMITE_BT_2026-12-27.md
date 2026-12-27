# Mapa mental completo de cómo ganar — comité y BT preparado (2026-12-27)

Idea de Csar: casi todo responde a causa y efecto; los errores vienen de no
contemplarlo todo ni ver las interconexiones. Modelar su pensamiento en la
Matrix, con Muse aportando investigación, algoritmo y procesamiento. El
mercado pone precio a la causa conocida, pero la etapa del ciclo que permite
a todos vender —y su saturación— es aprovechable mientras dura.

## Mapa causa-efecto

```text
CAUSA → PAGADOR → FLUJO FORZADO/CONDUCTUAL → PRECIO E IV LO DESCUENTAN
      → SATURACIÓN OBSERVABLE → DESHACER/REVERSIÓN O CARRY → COBRO
```

Ganar = cobrar a un pagador identificable, antes de que se sature, pagando
menos fricción de lo cobrado. Condiciones necesarias, ninguna suficiente:
pagador que seguiría pagando; causa aún no descontada entera o fase del
ciclo todavía pagando; saturación observable para salir; ejecutabilidad
NBBO con horquilla menor que el beneficio esperado; estructura definida;
salida por regla; costes base y ×2; denominador completo; Matrix registra
fase/pagador/variables/NBBO/griegas/motivo/resultado pareado; muerte
escrita antes de medir. Un peso de variable solo existe fuera de muestra
con intervalo; si incluye cero, «peso no demostrado».

Fases registradas en cada episodio del BT: ruptura (VIX≥30), saturación
(IV30−RV20≥0,04 y VIX cayendo desde máximo 5d), expansión (IV30−RV20≥0,02),
calma (resto).

## Hipótesis prerregistradas, 2026 primero, conteo ciego ≥12

Detalle y specs cerradas en el prerregistro del panel
(`PREREGISTRO_MAPA_CICLO_MATRIX_2026-12-27.md`):

1. **postshock**: coberturistas tardíos tras giro del shock; put spread
   SPY δ−0,16 DTE14-21, salida +5. Mecanismo nuevo frente a VRP muerto:
   solo tras giro, no siempre que IV>RV.
2. **skewsat**: skew δ25 ≥0,05 girando desde máximo 5d; risk reversal
   definido DTE28-35, salida +10.
3. **pin**: lotería/protección corta antes de vencimiento mensual en
   calma; iron condor δ0,16 DTE3-7, salida +2.
4. **liquidez**: impaciencia ajena; put spread δ−0,16 con horquilla
   ancha, ejecución pasiva. El fill pasivo en BT es supuesto: BT acota,
   shadow NBBO decide; si solo gana en pasivo supuesto, muere.

El proponente propuso además dispersión por correlación implícita, gamma
dealer, rebalanceo de ETFs apalancados y pin por OI. No entran en este BT:
OI intradía y signo gamma no son observables fiables en QC/IBKR (objeción
del escéptico aceptada); quedan como ideas a la espera de fuente verificable,
no como celdas a minar.

## Comité ofensivo — conclusión con porcentajes

- Proponente/quant: al menos una familia cruza puerta 85 % **40–45 %**;
  elevar el conjunto a P>0,90 en 12 meses **~30 %** (optimista, supone
  flujo forzado observable).
- Escéptico/market-maker: familia que cruce puertas **10–15 %**; overlay
  que eleve a P>0,90 **5–10 %**; guardas evitan falso positivo **~70 %**.
  Frase: si tu señal es pública y tu BT llena a mid, el market maker ya
  cobró en la prima y en tu fill imaginario.
- Juez/riesgo/ejecución/auditor: candidata a paper por familia **4,2 %**;
  al menos una de cuatro **12–16 %**; validación honesta P>0,90 **5–8 %**;
  Matrix aporta descartando antes que descubriendo **70 %**.

**Síntesis que se adopta:** al menos una ruta cruza la puerta en 12 meses
**~15 %**; alcanzar P>0,90 **5–10 %**; el mapa como filtro que evita
pérdidas **~70 %**. Ofensivo no es bajar la puerta: es probar pagadores
distintos rápido, con muerte temprana y barata.

## BT preparado (sin correr todavía)

Código `mapa_ciclo_matrix_qc.py` (10.947 bytes, compila): proyecto QC
nuevo sugerido `MAPA_CICLO_MATRIX`, parámetros `ruta`/`fase`, 4 corridas
`fase=conteo` 2026 sin descargar logs; dinero solo rutas con ≥12
ejecutables; agregados derivados en Object Store
`mapa_ciclo_<ruta>_<fase>_2026.json`, agregados por fase del ciclo, una
línea FIN, sin órdenes. Secuencia: conteo → dinero 2026 → ventana larga
solo si esperanza ×2>0 y cruzada base>0 → shadow ≥60 ops/6 meses →
puerta 85 % antes de paper. Muere sin retocar si conteo <12 o esperanza
×2 ≤0.

La Matrix queda en el centro corrigiendo sus deficiencias dentro de la
implementación: denominador completo, fase y pagador por episodio,
contrafactual pareado, captura NBBO prospectiva en shadow y ningún peso
inventado.
