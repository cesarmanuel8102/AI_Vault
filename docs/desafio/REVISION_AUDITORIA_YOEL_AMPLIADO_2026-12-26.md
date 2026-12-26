# Revisión de la auditoría/cierre Yoel ampliado — 2026-12-26

Orden de Csar: revisar el resultado publicado en el repo. Lo único nuevo tras el prompt auditor de hoy es el commit `9d95d0eb` («Cierra Yoel 0DTE ampliado con 1.751 sesiones, tramos ETF y exclusiones por familia»), sobre `f63d20f8`. No hay archivo de auditoría del objetivo ni otra rama actualizada hoy; esta revisión trata ese cierre como el resultado a auditar y lo declara así, sin inventar un informe que no está.

## Hallazgos (evidencia del propio cierre)

- Universo ampliado, 1.751 sesiones (1.508 en 2020–2025 + 243 en 2026): la cartera base pierde casi todo en ambas ventanas y familias: grandes acciones −99.640 USD (2020–2025) y −98.934 USD (2026); ETF −99.637 y −98.784 USD, sobre 100.000 USD por ventana.
- El primer puesto del ranking por familia dejó fuera 199 de las 200 operaciones rentables de los controles amplios. El líder operó 2+2 veces en ventana larga perdiendo −10.225/−10.792 USD, y en 2026 una sola vez: AAOI, +2.163 USD, que explica toda su ganancia.
- Fricción medida: 619 de 753 compras (82 %) tenían (ask−bid)/ask >10 % al enviar, es decir, cruzar la horquilla costaba más que el TP del 10 % antes de empezar.
- La guarda spread ≤5 % no rescata la familia: −34.075 USD en 2020–2025; su 2026 positivo (+3.899 USD, 9 ops) se invierte en la variante alterna (−5.510 USD, 10 ops): fragilidad de una operación, no edge.

## Qué acepto

- La familia Yoel direccional 0DTE queda cerrada con denominador completo, no por muestra pequeña: 753 compras, dos universos, dos ventanas. Sin retocar.
- El ranking de las 09:25 no selecciona ganadoras; en esta implementación anti-selecciona o, como mínimo, no aporta. Perder menos operando 2 veces es inactividad, no habilidad.
- La causa mecánica principal está medida, no opinada: comprar prima 0DTE pagando horquillas >10 % contra un TP del 10 % es esperanza negativa por construcción en la mayoría de entradas.

## Qué corrijo o matizo, con evidencia

- «199 de 200 ganadoras excluidas» no es dinero recuperable: el propio informe lo declara y cambiar de cartera altera efectivo, tamaño y señales. Es diagnóstico del ranking, no una cartera alternativa.
- Las cifras son a 100.000 USD con 10 % por entrada; a los 10.000 USD de medición de Csar la fricción relativa y la indivisibilidad de contratos serían peores, no mejores. Nada de esto se extrapola a favor.
- Límites declarados que comparto: pertenencia ETF con retraso de hasta 3 días en 380 sesiones, efectivo sin remunerar y ventanas que reinician capital. Ninguno cambia el signo: las pérdidas son del 99 % del capital.
- Esto no audita el objetivo completo (85/15+BIL, Matrix, ELON, shadows): audita y cierra una familia. El objetivo sigue sin cumplirse por la razón ya medida: la base P 0,894/0,881 no cruza 0,90 y el overlay que debía sumar murió en ventana larga.

## Causa raíz para el objetivo

Se ha gastado esfuerzo en comprar dirección con prima cara y horquilla ancha, sin pagador identificado que financie la esperanza. Cuando el coste de entrar supera el objetivo de beneficio, ninguna selección posterior lo arregla. La lección generalizable: guarda de fricción antes que señal — si spread/TP no deja esperanza, no se mide dinero.

## Próximos pasos

1. Yoel cerrado definitivamente; no reabrir sin mecanismo nuevo y pagador nombrado.
2. Lo vivo sigue: 85/15+BIL a paper (señal 31-dic, órdenes 4-ene), shadow ELON SPCX desde el 28-dic sin órdenes, shadows JAAA/small-value/VWAP, Matrix como sensor.
3. Toda familia nueva de opciones entra solo con pagador, guarda spread<TP y conteo 2026 ≥12 antes de dinero, como ya rige.
4. Si el auditor externo entrega informe del objetivo, se revisa contra esta misma evidencia; hoy no consta en el repo.
