# V19 · Fallo posterior del juez

**Ninguna hipótesis de V19 supera el umbral de adopción.** Frente a V18-H4, la combinación completa pierde 1.168 USD con NVDA y 482 sin ella. Con NVDA, el drawdown aumenta de 340 a 734 USD.

**H1** añade 17 señales y resta 211 USD. **H4** incorpora 50 señales de mediodía y resta 633 USD.

**H3** mantiene las 95 señales y compra 24 contratos adicionales. Pierde 335 USD en ambos universos y duplica la peor pérdida diaria de 168 a 336 USD.

**H2** merece atención exclusivamente por riesgo. Reduce el drawdown de 340 a 284 USD, pero sacrifica 339 USD y, sin NVDA, resulta inoperante.

H1, H3 y H4 empeoran los ocho contrastes marginales en cada universo bajo estrés.

Ningún intervalo ajustado acredita mejora. Mantener V17 como control y V18-H4 en validación prospectiva.

## Explicación de los resultados

El saldo nativo de la combinación completa con NVDA fue 11.143 USD. El cálculo por libros produce los mismos 1.143 USD de beneficio. Ningún subconjunto de V19 superó los 2.311 USD de V18-H4 en ese universo. El mejor resultado sin NVDA empató a 1.276 USD y no cambió ninguna operación.

La combinación con NVDA incorporó 56 entradas por −494 USD, excluyó diez con saldo positivo de 339 USD y añadió 24 contratos por −335 USD en señales comunes. Resultado incremental −1.168 USD. Sin NVDA añadió 32 entradas por −147 USD y los mismos −335 USD en contratos adicionales. Bajo estrés la ganancia total de la combinación quedó en 308 y 174 USD respectivamente. El peor día en ambos universos fue el 05/02/2026 por dos contratos de una put de SPY. El tope de prima no se modificó, pero la prima máxima efectivamente desembolsada pasó de 358 a 707 USD.

## Diagnóstico exploratorio, sin reajuste

- En H1, los terceros puestos aportaron +320 USD en 14 entradas, incluidos 264 USD en una sola. Sin NVDA restaron 137 USD en cinco. El cuarto perdió las tres entradas por 531 USD en conjunto. Sin NVDA quedó una de ellas por −261 USD.
- H2 excluyó cuatro ganadoras y seis perdedoras en la lista original, con un coste neto de 339 USD. Dentro de las decisiones, el rechazo por datos sectoriales incompletos afecta a PLTR. Este ensayo no identifica la correlación como causa aislada de la reducción del drawdown.
- H3 añadió dos calls por +109 USD y 22 puts por −444 USD. Hubo salidas por partes en QQQ el 15/10/2024 y el 20/08/2025. No mejoró la selección de señales. El coste de ampliar una pérdida se hizo especialmente visible en SPY.
- En H4, 27 calls de mediodía aportaron −724 USD, y 23 puts +91 USD. Sin NVDA las 13 calls restaron 99 USD y las 11 puts aportaron 84 USD. Son particiones observadas después de la medición, sin evidencia prospectiva. La prima al mediodía y el modelo de señales de mañana pueden no ser comparables. No se probó ninguna regla nueva tras ver estos resultados.

## Trazabilidad

El registro nodo.log conserva el rechazo previo a la ejecución de la primera carga, por el uso de compresión en los resultados. qc.log registra el control que detectó el archivo pendiente. La versión definitivamente cargada solo emite texto plano. qc2.log contiene la única ejecución QC. Los controles de entrega usan las trazas originales de ../MatrixV18_20261229.

[Informe y 34 carteras](resultado/INFORME.md) · [Comité](COMITE.md) · [Reconciliación](revision.log) · [QC](https://www.quantconnect.com/project/41899183/e6f18362e10c60ffe81ebac9f287f557)

