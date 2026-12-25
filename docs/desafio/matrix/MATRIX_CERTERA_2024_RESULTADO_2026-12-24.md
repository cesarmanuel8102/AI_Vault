# Matrix certera 2024 — resultado (2026-12-24)

QC proyecto 41609854, bloques 20241-20244. Hipótesis única
prerregistrada: vender put spread SPY solo si score
[VIX≥18,85]+[IV≥0,1739]+[crédito/ancho≥0,195] ≥2, umbrales
terciles 2025, ventana 2024 no usada.

## Captura: truncada, conteo prerregistrado no cumplido

FIN por bloque: sesiones 61/63/64/64 = 252; ejecutadas reales
0/1/11/15 = 27; líneas M3 emitidas 427/441/448/448 = 1.764
(=252×7 exacto). Pero cada log descargado topó ~103 KB y solo
conserva 333/330/333/336 = 1.332 líneas (75 %), entradas
2024-01-02→03-11, 04-01→06-06, 07-01→09-06, 10-01→12-06.
Falta el tramo final de cada trimestre, no aleatorio. Todo lo
siguiente es sobre lo capturado; no es el 2024 completo y no
habilita veredicto final de paso/muerte. Re-correr con logs
partidos por mes cerraría la captura sin cambiar la hipótesis.

## Primario en lo capturado (put elegible cerrado)

| Grupo | n | bruto USD/op | neto base | neto ×2 | win neto |
|---|---:|---:|---:|---:|---:|
| regla=1 | 97 | +71,69 | +69,09 | +66,49 | 85,6 % |
| regla=0 | 646 | −0,56 | −3,16 | −5,76 | 63,3 % |
| todos | 743 | +8,87 | +6,27 | +3,67 | 66,2 % |

Bootstrap bloques de semana regla=1: IC95 % [+32,96, +98,87],
P(media>0)=1,000 en lo capturado, pero solo 11 semanas y 33
días con regla=1, concentrados ago-nov (ago +116,69/op n=28;
nov +136,65 n=12). Ejecutadas reales año completo según QC:
27 ops, neto total +USD 1.520, fees USD 108, media +56,30/op,
coherente con la muestra capturada. n=27 ejecutadas declarado:
no valida, no cruza puerta 85 % (win capturado 85,6 % sobre
episodios contrafactuales solapados, no operaciones reales).

## Pareado mismo día: la regla elige días, no celdas

En 15 días con celdas elegibles regla=1 y regla=0 el mismo día,
media regla=1 menos regla=0 = −16,83 USD/op, positivo solo
20 % de días. Es decir: dentro del día, las celdas que la regla
marca no son mejores; el grueso de la ventaja viene de qué días
dispara (timing de régimen: vende tras caídas con VIX/IV altos
que luego revierten), no de selección de celda. Contra el
criterio prerregistrado literal («superar a regla=0 pareada»)
esto no pasa; contra regla=0 global sí, por +72,25/op. La
ambigüedad de pareo queda declarada, no resuelta a posteriori
a favor.

## Contraste pagador: call espejo

Call elegible regla=1: n=21, neto −112,55/op. Call elegible
todos: n=170, −45,91/op. Pareado put−call mismo día/celda
elegible: n=126, +61,63/op; con regla=1 n=22, +159,32/op;
regla=0 n=104, +40,97/op. La regla no funciona igual en call:
es consistente con pagador de protección / skew de puts, no
con volatilidad genérica. Caveat: el espejo call en 2024
alcista vendía contra la tendencia; parte del contraste es
dirección del año, no solo pagador.

## Descomposición por griegas: rota por unidades, corregida a mano

Componentes M3 regla=1 tal como salieron: delta +90,34,
gamma −34,01, theta +4.991,41, vega −0,02, residuo −4.976,03
USD/op. Theta y residuo son artefacto: theta_net ya viene en
USD/día/contrato y el código multiplicó ×100; vega quedó
~100× pequeña. Corregido theta/100 = +49,91 y vega×100 =
−2,08: delta +90,34, gamma −34,01, theta +49,91, vega −2,08,
suma +104,16 contra bruto +71,69, residuo corregido −32,47.
Lectura: ganó por delta (rebote del subyacente tras vender en
caída) y theta, pagó gamma; no fue cosecha vega/IV-crush.
La descomposición M3 no se usa tal cual en adelante sin
corregir unidades y revalidar residuo.

## Veredicto

No muerta y no validada. En lo capturado cumple esperanza
>0 base y ×2 con margen y el contraste de pagador apoya el
mecanismo, pero (1) falta 25 % de líneas por truncamiento,
(2) el pareado mismo día es negativo, (3) n ejecutado=27 y
concentrado en un régimen. Siguiente paso honesto, sin tocar
umbrales: re-correr 2024 con logs mensuales para captura
completa y, si se sostiene, shadow prospectivo IBKR con la
regla congelada. Nada a paper.
