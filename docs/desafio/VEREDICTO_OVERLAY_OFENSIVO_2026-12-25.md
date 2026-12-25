# Veredicto overlay ofensivo 2026 — 2026-12-25

Prerregistro: `PREREGISTRO_OVERLAY_OFENSIVO_2026-12-25.md` (specs congeladas).
Protocolo Csar: conteo 2026 sin mirar dinero, dinero solo con ≥12 ejecutables,
ventana larga solo si promete en 2026, descartar sin retocar. Ejecución pasiva
modelada (mid −25 % del medio-spread), costes USD 1,30/pata y escenario ×2,
sizing riesgo USD 200/op con factor escala. Captura por agregados derivados en
Object Store, sin logs por operación.

## Resultados 2026

| Ruta | Conteo ejecutables | Cerradas | Media pasiva USD/op | Media ×2 | Win | Total escalado USD | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---|
| VRP condicional | 65 | 10 | +7,43 | +4,83 | 60 % | +19,74 | Promete débil: a ventana larga |
| Term/eventos | 14 | 7 | −26,46 | −29,06 | 71 % | −49,76 | Muerta sin retocar |
| Earnings IV crush | 104 | 40 | −21,62 | −26,82 | 22,5 % | −395,26 | Muerta sin retocar |
| Skew relativo | 10 | — | — | — | — | — | Inoperable (<12), sin veredicto de dinero |

## Lectura por ruta

- **VRP condicional:** única con esperanza neta positiva base y ×2, como
  exigía el criterio. Pero n=10 cerradas no valida nada: win 60 % está lejos
  de la puerta del 85 % (que además pide n≥30) y el total escalado
  (+USD 19,74 sobre USD 10.000) es económicamente ínfimo. Promete lo justo
  para la ventana larga con la spec intacta; nada a paper.
- **Term/eventos:** win 71 % con esperanza −26,46/−29,06 USD/op: el patrón
  clásico de venta de cola, aciertos frecuentes que no pagan las pérdidas.
  Esperanza ×2 ≤ 0: muere sin retocar, según criterio prerregistrado.
- **Earnings IV crush:** n=40, esperanza −21,62/−26,82, win 22,5 %,
  −USD 395,26 escalado. El proxy por term structure no captura pagador
  cobrable a este tamaño y fricción. Muerta sin retocar.
- **Skew relativo:** 10 ejecutables < 12 del guardarraíl de Csar:
  inoperable en 2026, sin medir dinero y sin retocar filtros para forzar n.

## Conclusión

El overlay ofensivo **no suma todavía** sobre el 85/15+BIL: tres rutas fuera
por criterio y una, VRP, apenas positiva con n pequeño. Ninguna cruza la
puerta del 85 % ni el estándar operativo; nada va a paper por esta prueba.

**Siguiente paso único:** ventana larga solo para VRP condicional, spec
congelada tal cual (SPY put spread δ0,25, DTE 28–35, IV30−RV20 ≥0,04,
VIX 14–32, salida +10 sesiones), misma captura Object Store y mismos
criterios de muerte (esperanza ×2 ≤ 0 o correlación adversa >0,40 con los
meses malos del 85/15). Si la ventana larga no confirma esperanza positiva
con n suficiente, VRP muere también y el overlay se cierra sin retocar.
