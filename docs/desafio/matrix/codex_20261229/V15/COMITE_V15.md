# Matrix V15 · audiencia adversarial del 29/12/2026

## Fallo

Priorizar la estabilidad del Scanner de V4 y después contrastar la calidad del movimiento junto con el adelanto. Dejar el retroceso de prima para el final. V14-E continúa como referencia experimental. Esta audiencia no ejecutó V15 en QC ni cambió parámetros, órdenes o despliegues.

## Evidencia y contraargumentos

Cifras en USD netos simulados de [V14 en QC](https://www.quantconnect.com/project/41881844/0afc402abfe24f0196c726af96c63729). El libro de E es nativo. El análisis excluyendo NVDA y el control de un minuto adicional son carteras paralelas de LEAN. El año 2026 termina el 24 de diciembre.

| Componente | 2024 | 2025 | 2026 | Cambio 2026 menos 2025 |
|---|---:|---:|---:|---:|
| S calls | −54 | +44 | +142 | +98 |
| S puts | +141 | +975 | −131 | −1.106 |
| Total Scanner S | +87 | +1.019 | +11 | −1.008 |
| Rescates E adicionales | +269 | +160 | +43 | −117 |
| Total V14-E | +356 | +1.179 | +54 | −1.125 |

Averroes, estadística, situó el 89,6 % de la caída en S. Al retirar NVDA, la contribución de S a la caída baja a 421 de 678 USD (62,1 %). El resultado de las puts de S sin NVDA cambia de +433 en 8 casos a −134 en 7. En 2025 cinco puts de NVDA y tres de SPY aportaron 889 USD. En 2026 hubo dos de NVDA y ninguna de SPY, por un total de +3 USD. Cambiaron la composición y la frecuencia. No queda identificada una causa de mercado ni se justifica vetar puts.

Harvey, defensa cuantitativa, defendió adelantar la compra. Las 21 confirmadas tardías habrían dado +685 a las 10:32 frente a +472 a las 10:38. Faraday, ejecución, objetó que a las 10:32 era imposible conocer las confirmaciones. Sin NVDA la comparación cambia de +294 a +303. La defensa aceptó relegar el adelanto e incluir los falsos positivos.

Faraday también identificó selección adversa potencial en el retroceso. Las 21 primas compradas un minuto después ahorran 143 USD en conjunto, pero las salidas empeoran 135 USD. Los 14 contratos que se abarataron pasan de +54 a +85 netos, mientras los siete restantes aportaban +418 a las 10:38. Sin NVDA la demora pasa de +303 a +275 netos en 12 compras. Esta clasificación usa el ask posterior y no acredita fills de una orden limitada.

## Resolución de Locke, juez

1. Régimen y sentido. Definir antes del siguiente ensayo una única medida continua, por ejemplo volatilidad de SPY de las veinte sesiones cerradas anteriores, y contrastar su interacción con call o put. Separar entradas de S y rescates adicionales, frecuencia, rendimiento por operación, prima, fricción y composición. No elegir el año, ticker o lado ganador al ver los resultados.
2. Calidad. Comparar ventanas de tres y cinco minutos, cada una con y sin eficiencia direccional mínima de 0,5. Propuesta de medida, cambio firmado de apertura a cierre dividido por suma de desplazamientos absolutos al cierre de cada minuto desde la apertura. Si el recorrido es cero, sin confirmación. Es un umbral experimental. No mide liquidez de la opción.
3. Adelanto. Conservar la señal E de V14 a cinco minutos. La alternativa E3 usa tres minutos cerrados tras las 10:32, avance respecto a la apertura y la referencia y volumen mínimo de tres quintas partes del promedio de las tres velas de cinco minutos previas. Señal a las 10:35, ejecución desde las 10:36. Comparar también E3 congelada y ejecutada a las 10:38 y esperas incondicionales a cada hora. Contar las 121 rechazadas en el diagnóstico histórico, incluidas las que nunca confirmaron. No utilizar el resultado de E5 para permitir E3.
4. Retroceso. Exigir precio límite y caducidad definidos de antemano. Cotización de venta ejecutable y tamaño disponible, sin inferir fill de mínimos de vela. Registrar el efectivo ante fallos, ganancias omitidas y pérdidas evitadas. Comparar contra E5 y espera equivalente.

Las pruebas de ejecución mantendrían un contrato, doble revalidación de precio y liquidez, ask de compra y bid de venta, H3 recalculado tras entrar y techo de las 11:32. Antes de financiar una nueva prueba fijar contrastes y corrección conjunta. Para promover una variante exigir mejora neta en base y estrés frente a controles, con y sin NVDA, límite inferior simultáneo del 95 % positivo por bloques mensuales y drawdown máximo no superior. La reutilización histórica es exploratoria. Una muestra insuficiente implica seguir sin validación.

## Reproducción local

Ejecutar `python -B audiencia.py` con Python 3 desde esta carpeta. Por defecto usa el directorio hermano MatrixV14_20261229. Se puede indicar otra raíz V14 como primer argumento. Verifica los 63 archivos del manifiesto original y concilia los flujos de E con sus órdenes. Genera descomposicion.csv, ticker.csv, pares.csv y latencia.csv. Los controles proceden de los registros ya existentes.
