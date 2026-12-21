# Salidas en bloques para el primer rebote de Yoel

Seis ETF, USD 100.000 por cuenta, 1-ene-2025 a 25-oct-2026. Tres nuevos backtests LEAN en el proyecto 41354110 y un control en 41352862. En los cuatro hubo 29 posiciones con contrato, precio y hora de entrada coincidentes, en 21 fechas. Los tamaños dependen del capital de cada cuenta. Todas cerraron en cero. Muestra histórica ya examinada.

## Reglas y costes

TP10 y primer control de fallo al minuto 15, tal como en el algoritmo archivado. Las variantes sustituyen únicamente la venta total cuando se alcanza TP10. El remanente tiene objetivo de +20 % sobre la prima original de entrada, mantiene el control de fallo y se liquida al cierre programado si sigue abierto. Las cantidades son enteras, con venta total cuando el primer bloque agota la posición.

En el brazo mitad se vende la mitad redondeada hacia arriba. En los otros dos se calcula la menor cantidad que podría cubrir el débito inicial y las comisiones, o esa cifra más el 5 % de dicho débito. El cálculo usa el bid, la estimación de slippage y el modelo de comisiones de LEAN. Se reserva el mayor entre USD 2 y USD 1,30 por contrato restante. Se verifica la caja antes y después de cada fill y al final se contrasta la reserva con la comisión efectiva de la venta final. El slippage queda incorporado en los propios fills. En las 26 ventas parciales de los dos brazos de recuperación se confirmó el objetivo y la comisión final nunca excedió la reserva. El riesgo anterior a la primera venta permanece.

| Regla | Neto USD | Ganadoras | DD máximo | Peor posición neta USD | Principal cubierto al primer bloque |
|---|---:|---:|---:|---:|---:|
| Control, venta total | +11.774,77 | 26/29 | 9,6 % | −8.233,93 | Salida completa |
| Vender la mitad | +826,06 | 21/29 | 12,2 % | −7.763,42 | 0/26 |
| Recuperar débito y costes | +10.142,56 | 26/29 | 9,4 % | −7.998,67 | 26/26 |
| Recuperar débito, costes y 5 % | +11.282,46 | 26/29 | 9,6 % | −8.233,93 | 26/26, incluido el 5 % |

La cantidad inicial de cada operación se verifica sumando las unidades de los fills asignados por LEAN a cada cierre. A cantidades propias del brazo y valorando la alternativa de venderlo todo al primer precio de salida del control y la comisión observada de USD 1,30 por contrato ida y vuelta, los incrementos estimados son −10.677,21, −1.706,10 y −464,17 USD, respectivamente. El resultado por cuenta incluye la capitalización. Estos dos efectos no se suman.

## Debate

Riesgo distinguió recuperar el desembolso después de tocar TP10 de la pérdida sufrida antes de llegar. Ejecución exigió verificar el crédito de caja realizado, contratos enteros, reserva y saldo final. Salidas defendió asegurar el 5 % y retener una cantidad pequeña; al conocer que seis reversiones superaron el beneficio de veinte prolongaciones en el brazo que recuperaba el débito, reconoció que reducir el remanente reduce su peso, sin mejorar su selección. Estadística objetó que el punto de comparación es vender ese mismo remanente al precio ejecutado de TP10 y exigió agrupar fills por posición.

Para repetir la conciliación desde esta carpeta se pueden ejecutar conciliar.py, atribucion.py e igual_tamano.py. Los JSON por brazo contienen las métricas de QC y las operaciones. Los CSV generados agrupan los cierres por contrato y hora de entrada. Los datos describen fills simulados sujetos al modelo de mercado y no acreditan disponibilidad de tamaño en el bid real.

[Control](https://www.quantconnect.com/project/41352862/b053a74005689a4e8b52575382d782eb) · [Mitad](https://www.quantconnect.com/project/41354110/ceca0893d0b150f5b52d704b37f84544) · [Principal](https://www.quantconnect.com/project/41354110/181f6d306496b377b390c70b4c0ba44d) · [Principal más 5 %](https://www.quantconnect.com/project/41354110/f20b2691f338ed6e174425da22a30e7b).


## Fallo del juez independiente

Conservar la liquidación completa a TP10 con control al minuto 15. Ninguna de las tres variantes mejora conjuntamente el neto y el promedio del peor 10 % de las sesiones. Rechazar su avance a seguimiento prospectivo bajo estas reglas. Recuperar la prima más un 5 % fue ejecutable en la simulación y mantuvo la cola del control, pero redujo el neto en USD 492,31. El resultado futuro de otras reglas permanece abierto.
