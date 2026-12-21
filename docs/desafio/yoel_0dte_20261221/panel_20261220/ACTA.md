# Acta del panel adversarial — Yoel 0DTE en ETF

20 de diciembre de 2026. Cuatro agentes expertos y un quinto agente como juez. Los experimentos son simulaciones, todos con USD 100.000, del 1 de enero de 2025 al 25 de octubre de 2026. Se recuperaron los archivos de la instantánea del control ETF de QuantConnect. Las dos variantes conservaron las entradas, dimensionamiento, salida TP10, costes y cierre de sesión. Las cantidades pueden cambiar al evolucionar el patrimonio. Los 29 contratos y horas de entrada coincidieron y todas las cuentas terminaron planas.

| Variante | Operaciones ganadoras | Neto USD | Peor operación USD | Drawdown | Media de las 46 peores sesiones USD |
|---|---:|---:|---:|---:|---:|
| Control, TP10 y fallo al minuto 15 | 26/29 | +11.774,77 | −8.233,93 | 9,6 % | −392,06 |
| Doble condición a −40 % en cada minuto desde el primero | 21/29 | −12.250,80 | −6.064,41 | 20,2 % | −727,88 |
| Añadir al control una observación al minuto 5, a −25 % | 26/29 | +17.685,17 | −5.053,25 | 5,4 % | −284,33 |

Pérdida de prima medida al bid contra el precio pagado, además de movimiento adverso del subyacente contra la dirección de la opción. En ambos ensayos, el TP tiene prioridad. En el último ensayo se conserva la evaluación original a los 15 minutos. La salida se simula con una orden a mercado. Los 46 peores resultados diarios incluyen las sesiones elegibles sin operación a cero en las 454 simuladas.

## Audiencia

- **Riesgo (Carver).** La comprobación de minuto 5 habría señalado las tres perdedoras en el archivo forense emparejado. Ejecución objetó que el spread de USO equivalía entonces a alrededor del 64 % de la prima pagada. Estadística señaló que una ganadora IWM cayó 24,25 %, a 0,75 puntos del umbral elegido después de estudiar las pérdidas. Tras la réplica, Riesgo retiró la afirmación de que anticipar en general la salida preserve ganadoras y pidió confirmación con datos nuevos.
- **Ejecución (Lorentz).** La simulación permite contrastar reglas. El bid que activa la salida puede diferir de la primera liquidez disponible después de enviar la orden. Solicitó registrar hora, tamaño, parciales, precio y comisiones. En la contrarréplica sugirió reemplazar el control de minuto 15 por el de minuto 5. Ese cambio carece de un backtest en este expediente.
- **Salidas de beneficio (Ptolemy).** En las 29 entradas ETF emparejadas por contrato y hora, estimó el neto aplicando los resultados por contrato de ensayos previos a las cantidades del control. TP30 dio aproximadamente −12.337 USD y trailing desde +15 % con distancia de cinco puntos dio −23.647 USD. Son reconstrucciones de salidas archivadas, no nuevas cuentas ETF simuladas. La salida escalonada selectiva ganó apenas 19,75 USD adicionales en 2025, atribuibles a una operación de QQQ. Tras la réplica, defendió preservar TP10.
- **Validación (Singer).** Las 29 operaciones pertenecen a 21 fechas. El neto atribuible a QQQ fue 11.602,21 USD. El remuestreo descriptivo del control por bloques mensuales dio un intervalo del 95 % de −14.700 a +34.357 USD. Exigió medir con sesiones pareadas, publicar faltantes y evitar optimizar umbrales sobre las pérdidas ya vistas.
- **Juez independiente (Schrodinger).** Antes del expediente fijó como condición de mejora un neto mayor y una pérdida media inferior en el peor 10 % de sesiones, evaluados en una ventana congelada.

## Auditoría de la diferencia

Al añadir el minuto 5 solo cambió la hora de tres salidas. A cantidades normalizadas a la entrada del control y comisiones prorrateadas por contrato, el efecto estimado fue +5.093,55 USD en SPY, −417,90 USD en USO y +694,59 USD en GLD. Total +5.370,24 USD. Al retirar el día más favorable quedó +276,69 USD. El efecto sobre el patrimonio de las cuentas simuladas, incluyendo los cambios posteriores de tamaño, fue +5.910,40 USD.

[Control QC](https://www.quantconnect.com/project/41352862/b053a74005689a4e8b52575382d782eb) · [Vigilancia continua QC](https://www.quantconnect.com/project/41353577/a7b298bff3aa110e851537ad8ba556e1) · [Minuto 5 adicional QC](https://www.quantconnect.com/project/41353605/90034effe8b1f441be0cf0055415d52e). Los scripts colas.py y pares.py recalculan los diagnósticos desde los resultados y las comparaciones por entrada de esta carpeta.

## Fallo y condiciones del juez

Se conserva TP10 y el control al minuto 15. El control continuo queda rechazado. TP30, trailing y la escalonada selectiva quedan archivados. El chequeo adicional al minuto 5 pasa únicamente a ensayo prospectivo. Se acepta la objeción de precio y tamaño ejecutables. No se aprueba reemplazar el minuto 15.

Protocolo propuesto por el juez, pendiente de prerregistro completo y de iniciar captura: primeras 454 sesiones consecutivas tras el registro, una evaluación final, mismos contratos, entradas, cantidades y costos. Salida desde la primera cotización posterior verificable con tamaño disponible y seguimiento del remanente. Los datos ausentes quedan desconocidos; se informará si sus límites cambian la decisión. Antes de iniciar deben fijarse los efectos mínimos de interés y acreditarse potencia conjunta estimada de al menos 80 %. Al cierre se requieren mejoras frente al control en neto total y P&L medio de las 46 peores sesiones; ambos límites inferiores unilaterales al 95 % deben superar cero, con remuestreo pareado por bloques de cinco sesiones. Si algún límite superior es cero o inferior, se rechaza la mejora conjunta; en los demás casos queda inconclusa. No se inició esa ventana ni se desplegaron reglas en Day1.
