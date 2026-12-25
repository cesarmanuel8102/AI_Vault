# Resultado Object Store — ELON 42/42 y Matrix certera feb–nov 2024 (2026-12-25)

Vía sin cuota de logs: agregados derivados guardados en Object Store de QuantConnect y leídos en Research. Specs y umbrales intactos. Nada a paper, nada a dinero real.

## ELON ORB10 por símbolo: tabla 42 completa

Los 6 símbolos que faltaban (SMH, XLK, XLF, XLE, DIA, GLD) salieron **todos negativos netos**, con esperanza R base negativa en los seis. XLE, el último positivo bruto del Overview (+4,06 %), también pierde neto tras costes.

Con la tabla de 42 completa, en criterio estricto (esperanza %/op y R positivas en base y con costes ×2) **solo SPCX es operable**: +0,160R base / +0,028R ×2, acierto 51,9 % contra equilibrio 40 %, n=79. HOOD gana en %/op pero es −0,098R en ×2. El resto pierde tras costes.

Lectura: multiplicidad declarada (42 símbolos, pooled negativo). Un positivo de 42 es compatible con azar y con régimen post-IPO transitorio; pagador no identificado con obligación. Nada valida, nada cruza la puerta del 85 % ni el estándar operativo, nada va a paper. Queda, si Csar lo decide, el shadow prospectivo en acciones sin órdenes ya prerregistrado (mínimo 60 ops o 6 meses, muerte si esperanza ×2 prospectiva ≤0).

## Matrix certera 2024: feb–nov guardado, diciembre pendiente

Re-corrida mensual vía Object Store: **febrero–noviembre 2024 guardado**; **diciembre falló porque el Object Store está lleno (50 MB)** y no se borró nada. Diciembre queda pendiente de la decisión de Csar sobre liberar espacio; no se borra sin su sí.

Celdas put, elegible y ejecutada, feb–nov:

- **Regla=1:** n=94, media **+73,63 USD/op base / +71,03 ×2**, win 87,2 %.
- **Regla=0 ejecutada:** n=20, media +85,35 USD/op.
- **Pareado mismo día:** negativo en octubre; la regla elige días de régimen, no mejores celdas dentro del día.

### Veredicto por criterio literal

El criterio pre-escrito exigía dos cosas: esperanza regla=1 positiva en base y ×2, **y** superar a regla=0 pareada por día. La primera se cumple con holgura en feb–nov; la segunda **no se cumple** (pareado negativo en octubre y regla=0 ejecutada con media mayor en su muestra pequeña). Por criterio literal, la hipótesis **no pasa tal como fue escrita**, y no se resuelve la ambigüedad a favor a posteriori ni se tocan umbrales.

Estado honesto: **ni muerta ni validada**. La señal de régimen (vender protección solo cuando VIX/IV/crédito dicen que el vendedor cobra caro) muestra esperanza positiva fuerte fuera de la ventana de estimación, pero el contraste pareado dice que el valor está en elegir días, no celdas, y diciembre falta. Siguiente paso sin retocar: completar diciembre cuando Csar decida sobre el espacio del Object Store y, si el cuadro se sostiene, shadow prospectivo. Nada a paper.
