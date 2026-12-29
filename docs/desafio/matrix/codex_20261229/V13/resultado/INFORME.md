# Matrix V13 · 0DTE y tres métodos de day-trader-skill

29 de diciembre de 2026 · QC LEAN · 749 sesiones de evaluación 2024–24/12/2026 · 10.000 USD por cartera, máximo un contrato y una entrada diaria. Efectivo sin remuneración = 0 USD. Todos los importes son acumulados simulados, sin anualizar.

**La combinación no supera el contraste predefinido de neto y estrés.** En la cartera principal SEM hubo 178 compras y 178 salidas. El neto fue -813 USD, peor operación -262 USD, saldo final $9,187.00 USD. La mejora frente al ranking sin skills fue -1,879 USD con NVDA y -1,098 USD sin NVDA.

## Qué se integró

S detecta configuraciones técnicas en 21 cierres anteriores. E exige una vela cerrada de cinco minutos más allá del rango de apertura de 15 minutos con volumen ≥1,5×. M consulta hasta 60 sesiones previas, con mínimo de cinco precedentes, resultado de la opción tras costes y balance de objetivos frente a invalidaciones del subyacente. Si faltan precedentes propios, consulta otros símbolos de la familia. Las puts usan una adaptación bajista. Ver protocolo para la definición exacta y el modo de entrenamiento. La ejecución conserva 10:31 ET para decidir y 10:32 para validar y comprar, con la salida histórica H3. Sin abrir conexiones a brokers, descargar datos de Yahoo o invocar otro modelo.

A es el ranking V12A por V11 relativa, a un contrato. Cada letra anticipa el ranking por un voto, con desempate por A. V11R filtra V4 por expectativa positiva. El prefijo f significa filtrar solo la entrada de V4 y exigir todas las letras indicadas. min2 y min3 exigen dos o tres votos al ganador de SEM. El resto de controles se detalla en PROTOCOLO.md. Sin NVDA se excluyen también los días de elección original NVDA. Los ETF pueden conservar exposición indirecta.

Solo SEM con NVDA envió órdenes al simulador. Las otras carteras se calcularon en el mismo algoritmo con el ask de compra y primer bid admisible de salida. Un dólar por lado. Estrés añade otros dos dólares y media horquilla por lado. Son cotizaciones de minuto, sin garantía de ejecución real. Las alternativas sobre listas simultáneas se evalúan por separado, nunca se suman. El drawdown es de cierres en USD. Los guiones indican que no hubo operaciones medibles.

## Con NVDA

203 días con elección, 629 candidatas de las que 530 revalidan. La confirmación E quedó sin dato en 0. Para M hubo 426 con muestra propia, 86 con respaldo por familia y 117 sin base suficiente.

| Regla | Op. | Positivas | Acierto | Neto | Peor | DD | Estrés |
|---|---:|---:|---:|---:|---:|---:|---:|
| V4 | 163 | 71 | 43.6% | +1,070 | -204 | -582 | +301.5 |
| V11R | 65 | 31 | 47.7% | +716 | -194 | -676 | +394.5 |
| A | 168 | 70 | 41.7% | +1,066 | -262 | -1,477 | -53.5 |
| S | 170 | 66 | 38.8% | -89 | -262 | -1,104 | -1,172.5 |
| E | 166 | 69 | 41.6% | +1,174 | -262 | -1,726 | +63.5 |
| SE | 165 | 65 | 39.4% | -100 | -262 | -1,079 | -1,133.5 |
| M | 184 | 77 | 41.8% | -171 | -262 | -1,671 | -1,261.5 |
| SM | 182 | 74 | 40.7% | -987 | -262 | -1,594 | -2,054.5 |
| EM | 181 | 74 | 40.9% | -555 | -262 | -2,017 | -1,628 |
| SEM | 178 | 72 | 40.4% | -813 | -262 | -1,524 | -1,870 |
| fS | 42 | 21 | 50.0% | +1,117 | -153 | -301 | +913 |
| fE | 22 | 10 | 45.5% | +327 | -182 | -394 | +222 |
| fSE | 7 | 4 | 57.1% | +231 | -116 | -134 | +197 |
| fM | 37 | 16 | 43.2% | +139 | -204 | -584 | -36 |
| fSM | 7 | 2 | 28.6% | +74 | -60 | -84 | +44 |
| fEM | 0 | 0 | — | +0 | — | +0 | +0 |
| fSEM | 0 | 0 | — | +0 | — | +0 | +0 |
| min2 | 50 | 19 | 38.0% | -864 | -229 | -981 | -1,130.5 |
| min3 | 1 | 0 | 0.0% | -85 | -85 | -85 | -89 |
| fORB | 137 | 60 | 43.8% | +829 | -204 | -726 | +167 |
| fPropio | 33 | 14 | 42.4% | +244 | -182 | -485 | +98.5 |
| fFamilia | 22 | 11 | 50.0% | +118 | -204 | -226 | +5 |

Frente a A, SEM modifica 83 días con ejecución en algún brazo. Suma -1,879 USD, intervalo histórico del 95 % [-4,731.1, +875], y -1,816.5 USD de diferencia bajo estrés. Al retirar el mejor diferencial diario quedan -2,094 USD. Incorpora 28 aciertos y 49 pérdidas, sacrifica 26 aciertos y evita 41 pérdidas.

Frente a V4, SEM modifica 117 días con ejecución en algún brazo. Suma -1,883 USD, intervalo histórico del 95 % [-4,559.0, +992.0], y -2,171.5 USD de diferencia bajo estrés. Al retirar el mejor diferencial diario quedan -2,517 USD. Incorpora 37 aciertos y 67 pérdidas, sacrifica 36 aciertos y evita 53 pérdidas.

Frente a V11R, SEM modifica 137 días con ejecución en algún brazo. Suma -1,529 USD, intervalo histórico del 95 % [-4,396.1, +1,424], y -2,264.5 USD de diferencia bajo estrés. Al retirar el mejor diferencial diario quedan -2,202 USD. Incorpora 50 aciertos y 83 pérdidas, sacrifica 9 aciertos y evita 11 pérdidas.

Entre 552 pares de alternativas con netos distintos en 159 días, el orden correcto medio por día pasa de 50.7% con A a 49.4% con SEM. El AUC global de resultado neto positivo pasa de 0.516 con el pronóstico de A a 0.493 solo con el número de votos, sin desempate. Son dos preguntas distintas.

Reparto descriptivo del cambio frente a A por contribución marginal media en los seis órdenes de incorporación (Shapley). S -819.3 USD, E +28.2 USD, M -1,087.8 USD. Incluye interacciones y no prueba causalidad futura.

A por año, 2024 +266, 2025 -144, 2026 +944. Por lado, call +2,909 (58), put -1,843 (110). Mayor contribución de TSLA con +297 USD, resto +769 USD.

SEM por año, 2024 -567, 2025 +670, 2026 -916. Por lado, call +176 (72), put -989 (106). Mayor contribución de ORCL con +297 USD, resto -1,110 USD.

## Sin NVDA

144 días con elección, 337 candidatas de las que 265 revalidan. La confirmación E quedó sin dato en 0. Para M hubo 178 con muestra propia, 52 con respaldo por familia y 107 sin base suficiente.

| Regla | Op. | Positivas | Acierto | Neto | Peor | DD | Estrés |
|---|---:|---:|---:|---:|---:|---:|---:|
| V4 | 104 | 41 | 39.4% | -169 | -204 | -698 | -707 |
| V11R | 59 | 27 | 45.8% | +327 | -194 | -884 | +38 |
| A | 115 | 46 | 40.0% | -1,084 | -220 | -1,540 | -1,750 |
| S | 118 | 43 | 36.4% | -1,715 | -220 | -1,804 | -2,381.5 |
| E | 113 | 47 | 41.6% | -697 | -220 | -1,368 | -1,357.5 |
| SE | 115 | 44 | 38.3% | -1,391 | -220 | -1,480 | -2,033 |
| M | 122 | 45 | 36.9% | -1,861 | -220 | -2,035 | -2,590 |
| SM | 124 | 42 | 33.9% | -2,842 | -220 | -2,931 | -3,541.5 |
| EM | 118 | 46 | 39.0% | -1,440 | -220 | -1,614 | -2,142 |
| SEM | 118 | 42 | 35.6% | -2,182 | -220 | -2,271 | -2,847.5 |
| fS | 28 | 13 | 46.4% | +648 | -153 | -205 | +496.5 |
| fE | 20 | 10 | 50.0% | +371 | -182 | -376 | +272 |
| fSE | 6 | 4 | 66.7% | +249 | -116 | -116 | +218 |
| fM | 10 | 3 | 30.0% | -434 | -204 | -637 | -499.5 |
| fSM | 2 | 1 | 50.0% | +112 | -22 | -22 | +98.5 |
| fEM | 0 | 0 | — | +0 | — | +0 | +0 |
| fSEM | 0 | 0 | — | +0 | — | +0 | +0 |
| min2 | 22 | 8 | 36.4% | -357 | -220 | -619 | -482 |
| min3 | 1 | 0 | 0.0% | -85 | -85 | -85 | -89 |
| fORB | 93 | 38 | 40.9% | -31 | -204 | -832 | -521.5 |
| fPropio | 7 | 2 | 28.6% | -224 | -182 | -433 | -266 |
| fFamilia | 6 | 1 | 16.7% | -441 | -204 | -441 | -479.5 |

Frente a A, SEM modifica 36 días con ejecución en algún brazo. Suma -1,098 USD, intervalo histórico del 95 % [-2,617, +313.0], y -1,097.5 USD de diferencia bajo estrés. Al retirar el mejor diferencial diario quedan -1,365 USD. Incorpora 8 aciertos y 21 pérdidas, sacrifica 12 aciertos y evita 15 pérdidas.

Frente a V4, SEM modifica 65 días con ejecución en algún brazo. Suma -2,013 USD, intervalo histórico del 95 % [-3,571.0, -442], y -2,140.5 USD de diferencia bajo estrés. Al retirar el mejor diferencial diario quedan -2,341 USD. Incorpora 15 aciertos y 42 pérdidas, sacrifica 14 aciertos y evita 30 pérdidas.

Frente a V11R, SEM modifica 82 días con ejecución en algún brazo. Suma -2,509 USD, intervalo histórico del 95 % [-4,380.0, -565], y -2,885.5 USD de diferencia bajo estrés. Al retirar el mejor diferencial diario quedan -2,837 USD. Incorpora 22 aciertos y 54 pérdidas, sacrifica 7 aciertos y evita 11 pérdidas.

Entre 176 pares de alternativas con netos distintos en 86 días, el orden correcto medio por día pasa de 51.3% con A a 44.6% con SEM. El AUC global de resultado neto positivo pasa de 0.574 con el pronóstico de A a 0.517 solo con el número de votos, sin desempate. Son dos preguntas distintas.

Reparto descriptivo del cambio frente a A por contribución marginal media en los seis órdenes de incorporación (Shapley). S -736.8 USD, E +473.2 USD, M -834.3 USD. Incluye interacciones y no prueba causalidad futura.

A por año, 2024 -500, 2025 -866, 2026 +282. Por lado, call -310 (42), put -774 (73). Mayor contribución de MSFT con +218 USD, resto -1,302 USD.

SEM por año, 2024 -965, 2025 -521, 2026 -696. Por lado, call -1,024 (41), put -1,158 (77). Mayor contribución de MSFT con +129 USD, resto -2,311 USD.

## Hallazgo secundario · conservar el ticker de V4 y aplicar S como filtro

fS conserva 42 de 163 operaciones de V4. Entre ellas hay 21 positivas y 21 negativas. Las 121 descartadas suman −47 USD en conjunto, con 71 pérdidas evitadas y 50 ganadoras sacrificadas. Las compras, salidas y flujos de las 42 se contrastaron con las órdenes nativas originales de V4 en prueba_filtro_all.csv. El filtro deja +1.117 USD, +913 USD con estrés y +648 USD sin NVDA (+496,50 USD con estrés). A diferencia de usar S para elegir el ticker, el filtro conserva siempre la selección original o permanece en efectivo.

La diferencia de +47 USD frente a V4 tiene intervalo histórico del 95 % de −1.850 a +2.027 USD. En 2024 dejó +87 USD, en 2025 +1.019 y en 2026 +11. Bajo estrés, 2026 cae a −73,50. Las puts explican +985 y las calls +132. No es evidencia suficiente para adoptar la regla. Mantenerla congelada para una comparación futura y separada contra V4 y V11R, sin ajustar por año o activo.

## Alcance y reproducción

Se comparan días emparejados. Los intervalos remuestrean los mismos 36 meses con reemplazo, incluidos los meses sin compras, 20.000 réplicas, semilla 122913. Son descriptivos sobre años reutilizados. Las variantes secundarias son exploratorias y hay selección múltiple. Ningún máximo aislado valida rentabilidad futura. Un día excluido o sin compra aporta cero a la cartera en efectivo. Una oferta que no revalida carece de etiqueta económica.

Las 629 candidatas se concilian contra el archivo de V12, incluida su validación, pronóstico y neto H3. Se verifican las estadísticas de 22 reglas en dos universos. Las órdenes nativas se concilian por contrato, cantidad, fecha, precio, comisión, saldo y posición final. La verificación local usa datos derivados y órdenes guardadas. Recalcular velas y características desde origen requiere datos de QC y LEAN. La versión del protocolo queda enlazada al ID por SHA-256 3ef259c7ca9adde8cf8960904ffe0ad044746e31c0ea02d6b27047bd2f481051.

[V13](https://www.quantconnect.com/project/41881048/76682cd702540f5f5df94376694dcf55) · [V12](https://www.quantconnect.com/project/41880107/5f9ec0985d697afe9368a14a39d4257f) · [V11](https://www.quantconnect.com/project/41879202/866397697494a1a5e0259543d8cbbcfd) · [V4](https://www.quantconnect.com/project/41828835/10e00a8cf0e5a1dc6f7facffa6051cd3)

Descomprimir y ejecutar desde la raíz con Python 3.11, numpy y pandas. Ejecutar en orden verificar.py, test13.py, auditar.py, analisis.py, reporte.py. La ruta de resultados contiene los CSV de cartera, predicción, atribución, cambios, ofertas, movimientos y operaciones. Las diferencias de redondeo de presentación no se aplican al registro de órdenes.
