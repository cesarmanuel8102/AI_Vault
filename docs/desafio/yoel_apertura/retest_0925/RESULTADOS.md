# Retesteo sobre la lista de las 09:25 ET

454 sesiones en la ventana 2025-01-01 a 2026-10-25. Cada combinación parte de 100.000 USD por separado. Efectivo sin intereses. Se reutilizó la selección diaria por gap y volumen disponible a las 09:25 (1 de 6 ETF y 10 de las 50 acciones por capitalización). Primer cruce del máximo/mínimo de las 20 sesiones regulares anteriores con datos suficientes, desde dentro del rango y con barras consecutivas. Una sola señal por símbolo y sesión. El retesteo exige volver a cerrar en el nivel o dentro del rango y recuperar el nivel en una barra posterior. Ambas señales se admiten hasta las 11:00 ET, y la compra requiere un contrato 0DTE cotizado al minuto siguiente. La dirección viene de la ruptura.

10 % del disponible, TP10, delta objetivo 0,70, con filtro de fricción, controles M5/M15 y liquidación iniciada cinco minutos antes del cierre. Tamaño limitado por el mínimo del bid y ask de la barra contemporánea, sin reutilizar profundidad consumida. Modelo de comisiones IB de LEAN y deslizamiento proporcional del 1 % en cada ejecución de mercado de opciones. Los remanentes sin venta se concilian con el vencimiento en LEAN. Se comprueban posición final cero, neto y comisiones por eventos de ejecución contra QC; comparacion.csv y posiciones.csv reproducibles con ordenes.py y atribucion.csv con parear.py.

| Grupo | Variante | Entradas | Neto USD | Peor operación USD | Ganadoras | DD máximo | QC |
|---|---|---:|---:|---:|---:|---:|---|
| ETF | break | 21 | -1291.74 | -4177.42 | 17 | 6.500% | [BT](https://www.quantconnect.com/project/41378695/1224f3f68e350a412b91b45b0912e1b4) |
| ETF | retest | 12 | -13083.64 | -9567.14 | 8 | 16.600% | [BT](https://www.quantconnect.com/project/41378695/bcc9de2eb7748cc8a9a33bb99cf098b7) |
| ETF | efectivo | 0 | 0 | — | — | 0% | Referencia aritmética |
| TOP50 | break | 149 | -83033.32 | -5810.48 | 80 | 84.300% | [BT](https://www.quantconnect.com/project/41378695/e754260cd59191f7e20dcb4e57da74e3) |
| TOP50 | retest | 93 | -73358.62 | -7545.53 | 49 | 74.200% | [BT](https://www.quantconnect.com/project/41378695/4aa2139cfe1acc64e6fd02f302822612) |
| TOP50 | efectivo | 0 | 0 | — | — | 0% | Referencia aritmética |

Es una comparación retrospectiva del mismo período ya empleado para estudiar el screener. Las cuatro carteras evolucionan de forma independiente. La atribución por oportunidades coincidentes incluye diferencias de tamaño por la trayectoria del capital. Un porcentaje alto de TP no garantiza ganancias netas.
