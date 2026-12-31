## A
**Sin fallo material evidente en A.** Gamma, theta, multiplicador, segundo momento y costes son dimensionalmente coherentes. Exige EV positivo con IV prevista, desempata correctamente y congela selección antes de ejecutar en t+1. No detecté anticipación.

**Limitación de auditoría.** `mf_signals_v7.py:46–53,92–99` registra el estado del strike original y estadísticas de estructuras ejecutadas, pero omite alternativas descartadas y el detalle del ganador cuya entrada falla. Esto impide reconstruir completamente la selección y cuantificar el sesgo hacia primas pequeñas. Exigiría conservar esos candidatos.

## B
**Sin fallo material en B.** `mf_signals_v7.py:9–12,67` implementa correctamente ambos retornos logarítmicos, desigualdades estrictas y confirmación del strangle. Decide en t, ejecuta en t+1 y no utiliza información futura.

**Limitaciones.** La conservación ante siete cierres incompletos resulta inalcanzable porque `V7.py:102–105` exige previamente 31 cierres consecutivos. Es coherente con V5-B, pero impide evaluar esa contingencia. Además, `stats():126` abortará si alguna candidata carece de etiqueta completa posterior, aunque su operación económica pueda cerrarse correctamente.

## C
**Sin fallo material evidente en C.** Vencimientos por días naturales, selección en t−2, revalidación ATM en t, EV con IV constante, desempate, entrada t+1 y cierre conjunto respetan el protocolo. No detecto anticipación.

**Limitación de auditoría.** `mf_signals_v7.py:91–100` conserva el candidato elegido únicamente si ejecuta. Ante rechazo registra el motivo, pero pierde vencimiento y valoración seleccionados, dificultando atribuir sesgo de ejecución por banda.

**Sesgo económico.** Maximizar EV/desembolso favorece primas pequeñas. Exigir contraste con los cuatro controles mecánicos y operaciones conjuntamente ejecutables.

## D
**Sin fallo material aparente en D.** `persist()` utiliza exclusivamente cierres reales hasta +59, orienta correctamente los tres retornos y exige aceleración estricta. La extensión requiere beneficio liquidable neto positivo y +90 anterior al cierre. Sin cotizaciones válidas en +59 conserva +60. No detecto anticipación.

**Limitación de auditoría.** El registro conserva las salidas ordinarias y extendidas, pero omite los tres retornos y el beneficio observado en +59. Impide verificar independientemente cada activación. Las puntas minutales tampoco garantizan ejecución conjunta real.

## Resolución previa a la prueba
Se añaden candidatos por strike con disponibilidad, prima y valoraciones redondeadas a cinco decimales para auditoría. Se registra el elegido incluso ante fallos de entrada. Al evaluar +59 se conservan los cuatro cierres, la elegibilidad temporal y el beneficio liquidable de las estructuras con cotización, cuando haya brazo D. Una ausencia de etiqueta predictiva no elimina una operación económica. Se mantiene la exigencia de barras completas de V5-B.
