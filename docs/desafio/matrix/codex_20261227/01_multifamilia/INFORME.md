# Matrix multifamilia · Corte de las nuevas corridas QC

Backtests y reconstrucción de carteras en USD. La selección se simuló localmente sobre cierres de QuantConnect. No representa una cuenta ejecutada en el broker. El período 2024 sirve de entrenamiento. El corte de 2026 termina el 18 de diciembre.

## Conclusión

Matrix perdió 9.270,98 USD. Evitó 716,24 USD de pérdida respecto a aceptar las entradas factibles, pero conservó solo 729,02 USD de los 10.000 iniciales. El efectivo sin intereses ganó la comparación. Los 61 episodios seleccionados incluyen 26 ganadores. El historial de familia se usa como referencia de predicción. El criterio de aceptar toda señal factible es otro comparador, para la cartera.

Se entrenó desde 2024 con cierres conocidos al inicio de cada trimestre y se evaluaron 680 episodios en 2025 y 2026. El error cuadrático medio bajó de 0,18349 a 0,15743. El acierto de signo bajó de 67,79 % a 64,12 %. El error aumentó en 2025 y, al retirar Yoel y volver a entrenar, aumentó un 7,63 % frente al historial de familia. Esa comparación cambia la mezcla de señales y la trayectoria del saldo. No demuestra una mejora predictiva generalizable.

## Predicción fuera de entrenamiento

|Período|Episodios|Mejora del error cuadrático frente a familia|Signo Matrix|Signo familia|
|---|---:|---:|---:|---:|
|2025|179|-9.13%|52.51%|60.34%|
|2026|501|27.55%|68.26%|70.46%|
|total|680|14.20%|64.12%|67.79%|

Intervalo descriptivo del 95 % por remuestreo de 24 meses con observaciones, de 2.99% a 23.92%. No mide la probabilidad de rentabilidad futura. El error se calcula sobre retorno neto por riesgo inicial.

## Simulación sobre 10.000 USD

|Regla|Operaciones|Neto|Peor|Neto sin la mejor|
|---|---:|---:|---:|---:|
|Efectivo sin interés|0|0|—|0|
|Historial de familia|3|-3,487.00|-3,379.00|-3,619.00|
|Media general|0|0.00|—|0.00|
|Matrix|61|-9,270.98|-3,805.12|-9,863.98|
|Aceptar cuando cabe|150|-9,987.22|-3,805.12|-11,507.22|

Se conservan los lotes originales enteros si caben, sin recalcular el 10 % sobre 10.000 USD. Esto puede concentrar casi todo el saldo en una sola operación. El riesgo de asignación y el margen no se verifican con el broker. Los escenarios marcados asignacion_revisar requieren revisión manual. Los cómputos son condicionales a las señales que llegaron a ejecutarse en sus cuentas de origen. No se imputan decisiones ausentes.

## Comprobaciones de dependencia

|Variante|Mejora de error|Operaciones|Neto|Doble comisión y media horquilla extra por lado|
|---|---:|---:|---:|---:|
|principal|14.20%|61|-9,270.98|-9,258.77|
|sin_Yoel|-7.63%|68|-7,323.00|-8,218.50|
|sin_ELON|13.63%|61|-9,270.98|-9,258.77|
|sin_sonda|12.13%|11|-6,583.02|-9,208.30|
|sin_GLD|26.81%|83|-3,331.55|-8,146.64|
|sin_CAL|3.38%|75|-8,836.91|-9,907.01|
|con_M3|11.01%|65|-7,625.57|-9,547.82|

Las variantes de exclusión son pruebas de dependencia. Elegir la mejor con estos datos sería ajustar después de ver los resultados. M3 se trata por separado porque sus umbrales usaron información de 2025.

## Cobertura de los backtests

|Familia|Control|Episodios cerrados con datos|Abiertas|Proyecto y backtest|
|---|---|---:|---:|---|
|F1|OK|21|0|[41711335 / 99ee6b06e83d31949449150a49faefd9](https://www.quantconnect.com/project/41711335/99ee6b06e83d31949449150a49faefd9)|
|F2|OK|34|0|[41712714 / 2198fef26702ee71f36b2b8db5520510](https://www.quantconnect.com/project/41712714/2198fef26702ee71f36b2b8db5520510)|
|F3|OK|17|0|[41714846 / c1da8b5db1a0c5af0de8dd8a148cd7c0](https://www.quantconnect.com/project/41714846/c1da8b5db1a0c5af0de8dd8a148cd7c0)|
|M3|OK|136|0|[41716179 / 8ca7f95486f467a62c67c2b0761afcbe](https://www.quantconnect.com/project/41716179/8ca7f95486f467a62c67c2b0761afcbe)|
|DIR|OK|423|0|[41719843 / 95d3a828fb06e19de8adb8ff4127bf8c](https://www.quantconnect.com/project/41719843/95d3a828fb06e19de8adb8ff4127bf8c)|
|PAN|sin_cierres|0|0|[41723113 / d704b568d4b098ccd03a23339e40f443](https://www.quantconnect.com/project/41723113/d704b568d4b098ccd03a23339e40f443)|
|GLD|OK|21|0|[41723224 / 4551c982750f58f7b58bf527fa1a2290](https://www.quantconnect.com/project/41723224/4551c982750f58f7b58bf527fa1a2290)|
|CAL|OK|27|1|[41723635 / fcbbc48c4d2b39ec28e6ecb39eabc8a1](https://www.quantconnect.com/project/41723635/fcbbc48c4d2b39ec28e6ecb39eabc8a1)|
|ITM|OK|2|0|[41724659 / 6fdcc12bf1dd23fd04e92391b0ce2da1](https://www.quantconnect.com/project/41724659/6fdcc12bf1dd23fd04e92391b0ce2da1)|

YC y YE son las bases de capitalización y ETF de Yoel. ELON es el brazo de opciones de SPCX ya pareado. Se incorporan de sus tablas originales. Los episodios se consolidan por hora y contrato para retirar coincidencias exactas. El detalle de ausentes y diferencias está en [qc.csv](qc.csv). Los episodios abiertos no equivalen a retorno cero.

[Protocolo](PROTOCOLO.md) · Por familia (archivo local «origen.csv») · Predicciones (archivo local «predicciones.csv») · Carteras (archivo local «cartera.csv») · [Resultado por año](economia.csv)


## Verificación de ejecución y limitaciones

Se conciliaron 2.122 órdenes de nueve corridas QC con 681 episodios cerrados y un calendario abierto al corte. PAN no generó órdenes. La cartera se reconstruyó localmente con una posición a la vez y los lotes originales. La conciliación incluye dos correcciones de extracción, sin alterar las estrategias ni el protocolo.

- M3 tuvo dos cierres simultáneos separados por identificador de combo. Quedaron 136 estructuras cerradas, 562 USD brutos, 544 en comisiones y 18 netos. Se reservó para sensibilidad porque sus umbrales utilizaron 2025.
- CAL tuvo dos calendarios solapados con distintos contratos. Se separaron las patas residuales de la estructura posterior. Las 27 operaciones cerradas dieron −2.904 USD brutos y 218 USD de comisiones, contrastados con tradeStatistics de QC. La estructura abierta tenía 4 USD adicionales de comisiones de entrada. La variación total de patrimonio de QC fue −3.157,50 USD. Se excluyó el calendario que quedó abierto del análisis de cierres.
- El calendario SPY del 25 de marzo de 2025 perdió 3.379 USD. QC registró asignación de 100 acciones por 55.000 USD el 21 de abril, liquidación y compra de opciones de cierre que dejó patas residuales hasta el vencimiento. La reserva inicial era de 773 USD. No se acreditó capacidad de financiar esa asignación con el capital del ensayo. Como contraste, retirar CAL y reentrenar aún da −8.836,91 USD.
- La call WDC 0DTE del 23 de enero de 2026 perdió 3.805,125 USD antes del redondeo. Cuatro de nueve contratos vencieron sin valor. Junto con el calendario explica el 77,5 % de la pérdida neta de Matrix. La mayor reserva inicial de una operación alcanzó el 98,46 % del saldo disponible.
- Con comisiones duplicadas y media horquilla adicional en cada lado, la cartera de Matrix hizo 67 operaciones y perdió 9.258,77 USD, frente a 147 y −9.993,94 USD sin filtro. El coste cambia qué lotes caben después. Que el saldo de Matrix resulte ligeramente superior en tensión se explica por el cambio de operaciones. Si se mantienen las 61 operaciones originales solo para calcular fricción, el coste adicional suma 2.550,15 USD y excede el capital restante. Esa última cuenta no es una cartera financiable.
- Se retiraron nueve coincidencias exactas. Se incorporaron 281 operaciones de Yoel y 79 pares de opciones ELON. Las ventanas tienen coberturas distintas y ya habían sido exploradas. La comparación y el intervalo por meses son retrospectivos.

[Conciliación QC](qc.csv) · [Pronósticos y controles](prediccion.csv) · [Incertidumbre](incertidumbre.csv) · [Economía](economia.csv) · Episodios (archivo local «episodios.csv»)
