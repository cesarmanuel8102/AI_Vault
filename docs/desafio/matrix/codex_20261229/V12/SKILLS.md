# Uso posible de los kits instalados con Matrix

Revisión del 29/12/2026. Los dos entornos aislados del laboratorio contienen diez módulos cada uno. El registro de instalación de 23/11/2026 identifica trader-skill 5189e79 y day-trader-skill 3d0f4ef. En el paquete de Day1, advisory_skill_priors.py expone un resumen consultivo no vinculante y autonomous_research.py lo ofrece al agente. Esto por sí solo no demuestra que haya cambiado una decisión. V12 no carga esos scripts, hooks ni servidores. Ningún neto de la corrida se puede atribuir a estos kits. ECC ayuda en desarrollo y revisión del código.

## Propuesta pendiente, sin alterar V12

| Prioridad | Módulos | Hipótesis comprobable | Comprobación de valor |
|---|---|---|---|
| 1 | trader-scanner, trader-entry | El cierre de barra más allá del rango inicial de 15 min con volumen confirmatorio mejora la elección entre oportunidades simultáneas. | Comparar ranking inalterado, señal sola y ranking más señal en los mismos instantes, separar calls y puts. |
| 2 | trader-timemachine | En el mismo activo, el recorrido anterior tras la señal discrimina los casos que cubren la prima y la fricción. | Hasta 60 sesiones anteriores sin incluir la fecha evaluada, contratos y bid de salida observables. Separar muestra escasa y días sin contrato. Comparar también con el historial de la familia para evitar falsa precisión. |
| 3 | trader-risk, trader-budget, trader-exit | El riesgo monetario y la liquidez determinan cuándo un segundo contrato paga su coste y cuándo conviene invalidar. | Medir por prima total, peor operación, drawdown y pérdida por deslizamiento. Separar veto, cantidad y salida. Una orden de acciones con stop no modela la pérdida de una opción. |
| 4 | trader-news, trader-analyst | Un catalizador fechado permite diferenciar ruptura con información nueva de movimiento común de mercado. | Usar únicamente publicaciones disponibles antes de la señal. Sin fecha comprobable, excluir el dato. Comparar también con un control por volatilidad y hora. |

**Compatibilidad.** La versión instalada de trader-entry es alcista. El caso bajista para puts requeriría una hipótesis explícita y prueba aparte. Las barras gratuitas del módulo no sustituyen al bid/ask histórico de cada opción. El presupuesto de day-trader se diseñó para acciones enteras y una plantilla de orden de Alpaca. No deben enviarse sus órdenes al broker. No activar scripts ni añadir modelos por ciclo para hacer estas pruebas.

**Evaluación independiente.** Congelar señales, hipótesis y costes antes de incorporar una nueva variable. Registrar qué decisión habría cambiado, contra qué alternativa, cuánto deja neto a capital equivalente y cuántas ganadoras elimina. Controlar las oportunidades sin compra como contrafactuales, nunca como beneficio de cartera. Rechazar si solo mejora la tasa de acierto o si la diferencia desaparece al retirar el principal ticker o bajo estrés de costes. Cualquier prueba sobre años ya usados sigue siendo exploratoria.
