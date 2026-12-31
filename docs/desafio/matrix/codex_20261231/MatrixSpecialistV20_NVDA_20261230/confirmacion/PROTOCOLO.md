# Matrix Specialist V20 NVDA

## Alcance fijado antes de medir
Reproducir en LEAN las 148 ventanas admitidas de V19 Estado. DYN 2022 al 28 de diciembre de 2026, ANT 2019–2021, HIST abril de 2016 a 2018. Solo transmitir fecha, minuto de la señal, tipo, DTE y strikes. Obtener precios nuevos de QC. Comparar las compras y cierres de referencia con las cintas originales y exigir identidad antes de concluir. Fechas ya vistas. No reentrenar entradas ni atribuir independencia a ventanas conocidas. Separar el 29 de diciembre si están disponibles la información completa y la señal del selector original. El 30 es la sesión en curso al preparar el corte de datos de fin de día. Sin operaciones reales. Un nodo disponible.

## Regla
Dos libros por política de 10.000 USD con una unidad por pata, compras al ask a +1 y +6, máximos de 1.000 USD con comisión inicial. Desde la señal, reloj en minutos de Nueva York. Cada pata con cotización contemporánea positiva, sin cruce, ambos tamaños al menos uno y horquilla de entrada hasta 10 % del medio. Venta conjunta al primer bid válido posterior al aviso. Comisión 1 USD por lado y contrato. Estrés adicional de una comisión y media horquilla por ejecución. Sin reentrada ni solapes, sin inventar precios. Comparar con venta +60, tope +90 y política V19 Estado H1+H3. DD sobre operaciones cerradas. Efectivo cero.

## Avisos
Usar spot para call, spot con signo cambiado para put y distancia absoluta al centro de strikes para strangle. Cotizaciones agregadas de todas las patas. Primera decisión a +16. Horizonte de seguridad +90 o último minuto negociable. Si se retrasa la venta por falta de bid, medir retraso y exigir ejecución antes del cierre. Las señales se comparan con cinco minutos antes.
* Base sin H. Caen estrictamente bid y medio.
* H1. Base y subyacente orientado retrocede.
* H2. De +t−10 a +t−5 suben bid y subyacente orientado. Después se devuelve todo ese avance del subyacente y cae el bid frente a t−5. Solo vende la reversión. Si ambos vuelven a subir es continuación, si empiezan a subir es expansión, lo demás queda como pausa o ausencia de expansión.
* H3. Sube el subyacente orientado, caen bid y medio y la horquilla no aumenta.
* H4. Requiere dos minutos consecutivos con la misma causa, considerando +15 para el primer par. Sola confirma la base. Interrupción o ausencia de datos del detector rompe la pareja.
Unión de H1, H2 y H3 activas. H4 se aplica por detector antes de unir. Ensayar los 16 subconjuntos en cada entrada. Registrar los avisos incluso tras la salida. No se usan máximos futuros para decidir. Estudio posterior descriptivo de los estados antes, durante y después del primer mejor bid entre +17 y el tope, por tipo de instrumento. No calibrar ni seleccionar por los máximos.

## Criterios del juez
Principal H1+H4 con compra +6, demás contrastes exploratorios. Exigir ganancia incremental bajo estrés frente a +60 y +90, banda inferior simultánea positiva al 95 % por máximo desvío absoluto en 30.000 remuestreos de meses incluyendo meses sin operaciones dentro de cada tramo sobre los 16 modelos y dos compras. Exigir resistencia sin mejor día y DD base no mayor. Comprobar signo en ventanas anteriores. Intervalos históricos, separados de evidencia prospectiva. Medir ahorro entre no ganadoras y sacrificio entre ganadoras del control, por hora de venta, sin seleccionar salidas por sus resultados. Sin cambiar hipótesis tras medir.
