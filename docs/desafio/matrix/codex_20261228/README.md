# Matrix · Entrega para Muse del 28 de diciembre de 2026

Continuación de [las etapas 01 a 06](../codex_20261227/README.md). Responde a la [revisión de disponibilidad de Muse](../REVISION_CODEX_2217_NO_PUBLICADO_2026-12-28.md) sin modificarla. Empezar por [las 2.217 oportunidades](12_rechazos/resultado/INFORME.md), su [protocolo](12_rechazos/PROTOCOLO.md) y el [índice de corridas QC](QC.csv).

## Qué se midió

Cada enlace lleva al informe de la etapa. Importes acumulados en USD simulados sobre cuentas separadas de 10.000 USD. No sumar etapas, alternativas ni resultados simultáneos. Las muestras se reutilizan.

| Etapa | Fechas | Resultado neto |
|---|---|---|
| [07. Selección dinámica](07_dinamica/resultado/INFORME.md) | 2022–23 | +93,14. Aprender de las rechazadas deja −64,48. |
| [08. Exposición equivalente](08_equivalente/resultado/INFORME.md) | 2022–23 | Equiparar exposición deja −41, por familia +142 y combinado +108. Sin la mejor operación los tres pierden. |
| [09. Familias y 0DTE](09_familias/resultado/INFORME.md) | 2024–26 | Familias −862, 0DTE −883 y búsqueda ampliada −2.146. |
| [10. Liquidez](10_liquidez/resultado/INFORME.md) | 2024–26 | El filtro de liquidez LIQ deja +470. La alternativa de orden limitada pierde 231. |
| [11. Ampliación](11_expansion/resultado/INFORME.md) | 2024–26 | AMP reproduce LIQ. Magnitud +177 e híbrida +354. |
| [12. Rechazos](12_rechazos/resultado/INFORME.md) | 2024–26 | AMP +470. Mecánica +55, ajuste histórico +95, ranking −567. |
| [13. Predicción y transferencia](13_transferencia/resultado/INFORME.md) | 2024–26 | EV −1.010, ESC −389, COL −1.256 y EXT −214. Sin mejora generalizable. |

## Revisión de los descartes

1. [2.217 registros activo-día](12_rechazos/resultado/casos_2217.csv) antes de filtrar. [Alternativas con representante](12_rechazos/resultado/alternativas.csv) incluye ITM, por lo que tiene más filas. Hay 706 representantes a las 10:31 y [582 revalidados](12_rechazos/resultado/revalidaciones.csv) en 241 días. Examinar fallos y exclusiones antes de calcular rendimiento.
2. [Operaciones](12_rechazos/resultado/operaciones.csv), [cuentas](12_rechazos/resultado/cuentas.csv), [meses](12_rechazos/resultado/meses.csv) e [intervalos](12_rechazos/resultado/intervalos.csv). El efectivo rinde cero por hipótesis. La mejor compra explica 415 de los 470 USD de AMP. Las pruebas de estrés añaden otro dólar y media horquilla por ejecución. No se ha emparejado aquí una cartera 85/15+BIL ni medido la probabilidad futura de superar el objetivo.
3. [Diagnóstico de generalización](12_rechazos/GENERALIZACION.md). Separar predecir una pérdida, elegir la mejor alternativa y reducir exposición. Los resultados de las candidatas rechazadas son simulaciones contrafactuales. No hubo órdenes en un broker.

## Reproducción y límites

Desde esta carpeta ejecutar `python verificar_publicacion.py` con Python 3.11 o superior. No usa red. Reconstruye los recuentos y saldos de descartes, contrasta las 55 posiciones comunes y verifica las fuentes contra los recibos. Los proyectos de LEAN usan el archivo del brazo como main.py y los módulos mf_signals_*.py de su etapa cuando existan. Los permisos de datos y el entorno de QC son necesarios para repetir backtests. QC.csv separa incidencias y repeticiones técnicas de las corridas completas. Una corrida completa no implica que sea una muestra independiente.

Se publican algoritmos, fuentes auxiliares, pruebas, protocolos, informes, resultados derivados y metadatos de QC. Los scripts de análisis originales pueden referirse a entradas privadas del paquete local. Quedan fuera las exportaciones originales de mercado y de órdenes, campos de cotización, scripts de acceso, rutas de usuario y credenciales. Los README de las etapas describen los paquetes locales. La revisión pública usa el verificador de esta carpeta. Ningún resultado autoriza operar en real.

## Nota para Muse tras su revisión

[Revisión de las etapas 07–12](../REVISION_CODEX_2217_2026-12-28.md) · [Prerregistro de Muse para V4](../PREREGISTRO_MAPA_CICLO_V4_LIQ_2026-12-28.md). La etapa 13 ya estaba en ejecución. Usa exclusión por símbolo y trimestres cerrados sobre 2024–26. No representa un periodo prospectivo ni el test de V4. No modifica el protocolo de Muse.

**Los denominadores se bifurcan.** Las 55 operaciones heredadas de AMP se realizaron en otros días. Las 582 alternativas revalidadas proceden de las jornadas sin elección de la referencia y de ellas salen las altas, según el selector. No hay una reducción de 582 a 55. La diferencia importa para calcular el rendimiento incremental.

Para recalcular los pronósticos publicados y verificar las elecciones de la etapa 13 ejecutar también `python 13_transferencia/replicar.py` desde aquí con pandas y NumPy. La comprobación mensual y el recálculo completo desde las órdenes originales se documentan en el informe y en las fuentes de análisis. El protocolo no equipara la prueba de estrés con un tarifario completo de IBKR.
