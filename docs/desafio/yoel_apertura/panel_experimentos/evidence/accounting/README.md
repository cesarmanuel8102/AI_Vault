# Auditoría y sensibilidad contable del panel

## Resultado ejecutado

La auditoría independiente reconcilió **8 carteras, 164 operaciones y 400 eventos** del commit remoto `8bd3474df8bedb62048de0ca12ddc55a54c5e508`. El control amplio de 2026 contiene 143 operaciones. El verificador original `ampliacion_en_curso/verificar_publicacion.py` también terminó correctamente.

Se verificaron las cantidades de entrada, los flujos de cada operación incluyendo las acciones recibidas/entregadas, las comisiones, los inventarios finales, las ganadoras, el peor resultado y las métricas de los recibos QC. Las ocho carteras coinciden exactamente con el neto publicado, sin diferencias de redondeo en este conjunto.

Los 400 eventos se dividen en 392 de opciones (multiplicador 100) y 8 de acciones (multiplicador 1). Hay cotizaciones al enviar la orden para 392 eventos. Los ocho restantes son cinco vencimientos y tres entregas de acciones; sus flujos se conservan y no se les atribuye una horquilla inventada. Las entregas tienen un flujo bruto agregado de +79.900 USD, que forma parte de la contabilidad de ejercicio: **no es beneficio**. Las posteriores liquidaciones de acciones están incluidas en el resultado de cada opción de origen.

## Atribución reproducida

| Cartera | Referencia al medio + eventos conservados | Horquilla conocida | Diferencia adicional de ejecución | Comisiones | Neto USD |
|---|---:|---:|---:|---:|---:|
| Amplia, enero 2020 | -4.111,00 | 4.915,00 | 716,21 | 279,35 | -10.021,56 |
| Amplia, 2026 | 1.127,50 | 94.430,50 | 3.736,92 | 1.894,10 | -98.934,02 |
| Top-1 acciones, 2020–2025 | -2.715,00 | 7.225,00 | 254,95 | 29,90 | -10.224,85 |
| Top-1 acciones, 2026 | 7.200,00 | 4.800,00 | 217,50 | 19,50 | 2.163,00 |
| Top-1 seis ETF, 2026 | 978,00 | 66,00 | 130,14 | 15,60 | 766,26 |

Las otras tres carteras no tienen operaciones y su resultado es cero. La primera columna no es una ejecución alcanzable al punto medio: mantiene todas las decisiones originales, y en los eventos sin bid/ask conserva su flujo de ejercicio original. La diferencia adicional de ejecución se calcula frente al lado cotizado correspondiente, sin descontar las comisiones otra vez.

## Simulación propia realizada

Se ejecutaron **32 escenarios contables**: ocho carteras por cuatro valores del único parámetro `spread_factor`. Para cada evento con bid/ask, el coste observado es `abs(cantidad) × multiplicador × (ask − bid) / 2`. El ajuste al efectivo es `−(factor − 1) × coste`. El factor 1 reproduce el neto original; las comisiones y las diferencias de ejecución permanecen fijas. Los precios originales se conservan en el registro, y no se presentan cotizaciones contrafactuales como si hubieran ocurrido.

| Cartera | Horquilla ×0,75 | ×1,00 | ×1,25 | ×1,50 |
|---|---:|---:|---:|---:|
| Amplia, enero 2020 | -8.792,81 | -10.021,56 | -11.250,31 | -12.479,06 |
| Amplia, 2026 | -75.326,395 | -98.934,020 | -122.541,645 | -146.149,270 |
| Top-1 acciones, 2020–2025 | -8.418,60 | -10.224,85 | -12.031,10 | -13.837,35 |
| Top-1 acciones, 2026 | 3.363,00 | 2.163,00 | 963,00 | -237,00 |
| Top-1 seis ETF, 2026 | 782,76 | 766,26 | 749,76 | 733,26 |

Se conservan tres decimales cuando el ajuste produce fracciones de centavo. `scenarios.csv` conserva toda la precisión decimal.

**Esta simulación no vuelve a ejecutar la estrategia.** No recalcula señales, selección, entradas, salidas, tamaño, capital disponible o liquidaciones por margen. Por ello, las cifras inferiores a −100.000 USD en la cuenta amplia son estrés contable sobre cantidades congeladas, y no demuestran que esa trayectoria pudiera operarse con el capital inicial. La mejora de una regla de liquidez necesita su propio backtest con las decisiones y el capital recalculados.

Los 127 de 143 spreads de entrada mayores del 10% y la mediana de 38,2353% se verificaron contra los eventos publicados. Respaldan estudiar una condición de liquidez, pero no demuestran que un umbral del 10% vaya a ser rentable. Ese umbral ya fue observado en estos datos y debe tratarse como exploratorio.

## Reproducir

Desde la raíz del repositorio:

```bash
python docs/desafio/yoel_apertura/ampliacion_en_curso/verificar_publicacion.py
python -m unittest discover -s docs/desafio/yoel_apertura/panel_experimentos -p test_accounting.py -v
python docs/desafio/yoel_apertura/panel_experimentos/accounting.py
```

Se observaron primero 11 fallos por implementación ausente y después 11 pruebas correctas. Incluyen multiplicador incorrecto, cotización cruzada/faltante, importe no finito, evento duplicado, cobertura de acciones ausente, compensación engañosa entre operaciones, conservación de ejercicios y cambio de identidad al alterar los bytes de entrada.

`audit.json` contiene la conciliación por cartera y operación. `fill_ledger.csv` conserva los 400 eventos y su atribución, con componentes desconocidos vacíos. `scenarios.csv` contiene los 32 escenarios. `manifest.json` vincula los cuatro archivos fuente, el código y los tres artefactos calculados mediante SHA-256. El commit remoto solo se asigna si coinciden exactamente los cuatro archivos de entrada; una normalización de saltos de línea ya invalida esa identidad aunque la aritmética permanezca igual.

Los resultados anteriores sobre `cca30ce1` no se han sobrescrito. Esta versión incorpora la conciliación nueva de ejercicios y acciones; por ello corrige también la sensibilidad de enero de 2020.
