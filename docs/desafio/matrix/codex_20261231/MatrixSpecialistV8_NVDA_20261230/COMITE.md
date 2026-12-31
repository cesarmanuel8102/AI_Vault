## A

**A · Recalibración local ex ante**

V7 ya incorpora retornos, volatilidad y volumen relativos. Añadiría únicamente tres descriptores de los últimos 30 minutos, calculados con barras completas al origen.

- Compresión del rango de los últimos 15 minutos respecto a los 15 anteriores.
- Volumen de los últimos cinco minutos dividido por el de los cinco anteriores.
- Imbalance aproximado mediante volumen firmado por el cambio de cierre, dividido por volumen total de 15 minutos.

**Regla.** Estandarizar trimestralmente con ocho trimestres anteriores. Elegir los 30 vecinos euclídeos más próximos del mismo horario con pronósticos históricos estrictamente fuera de muestra. Agrupar retornos firmados en cuatro intervalos delimitados por −150, 0 y +150 pb. Añadir a cada probabilidad V5-B la mitad del residuo medio observado menos pronosticado. Proyectar al simplex y conservar distribución interna. Sin cobertura, mantener V5-B. Recalcular dirección, magnitud y EV antes de seleccionar.

**Objeción.** El volumen firmado no identifica agresores. Vecinos escasos pueden amplificar ruido y duplicar información. Exigir mejora pareada de Brier multinomial y neto estresado.

## B

**B · Agotamiento direccional.** Mantener 10:15, 12:15 y 14:15 ET. V7 compara dos tramos de tres minutos, pero ignora cuánto movimiento precedió a la desaceleración.

**Variables adimensionales.** Sea \(d=+1\) para call y −1 para put, \(r_k\) el retorno logarítmico de k minutos y \(\sigma\) la desviación de los últimos 30 retornos de minuto.

- Extensión \(E=d\,r_{30}/(\sigma\sqrt{30})\).
- Deceleración \(D=d\,(r_6-2r_3)/(\sigma\sqrt6)\).

**Regla.** Cada trimestre ajustar ridge estandarizada λ=0,1 sobre \(E,D,E\times D\), objetivo \(d(y-p)\), con pronósticos históricos fuera de muestra de los ocho trimestres anteriores. Mínimo 100 observaciones direccionales. Corregir \(p\) sumando \(d\) por el residuo previsto. Vetar si pierde su umbral original. Sin invertir, sin modificar strangles. Ante datos insuficientes conservar V5-B.

**Objeción.** V2 ya incorpora retornos y volatilidad. La aparente extensión puede anticipar continuación.

**Descarte.** Exigir mejor Brier y neto estresado marginal ajustado, sin mejor día diferencial ni mayor drawdown.

## C

**Regla C.** V7R.py:120 ya exige mediana prevista superior al movimiento implícito cuando H1 está activo. Repetirlo sería redundante. Sustituir exclusivamente la mediana por la esperanza del retorno absoluto, calculada sumando las 400 probabilidades de supervivencia `v[3:403]`, en pb.

Calcular el movimiento descontado como 10.000 × (call ATM media + put ATM media) / spot × √(60/minutos restantes), siguiendo `mf_signals_econ.py:22`. Admitir únicamente residual estrictamente positivo. Sin par válido, conservar V5-B.

Evaluar antes del veto original sobre todos los orígenes, manteniendo dirección, EV, liquidez, horarios y ejecución congelados.

**Objeción.** La esperanza puede favorecer colas sobreestimadas. El straddle incorpora prima de volatilidad y el escalado ignora discontinuidades nocturnas. Además, H1 ya utiliza esa información.

**Refutación.** Comparar contra V5-B y contra eliminar el veto. Separar operaciones recuperadas y sacrificadas. Rechazar sin mejora incremental ajustada bajo estrés, resistente al mejor día diferencial y sin agravar drawdown.

## D

**D — Maximizar EV absoluto con riesgo emparejado.** V7 (`mf_signals_v7.py:60–64`) maximiza EV/desembolso entre vencimientos, criterio que puede favorecer primas pequeñas. V8 debe aislar la calidad de selección del aumento de exposición.

**Regla.** Mantener horarios, señal, dirección y elegibilidad V5-B. Comparar los strikes y cuatro bandas de vencimiento de V7 con idéntica revaloración de IV. Elegir el mayor EV neto positivo en USD, un contrato por pata. Limitar el desembolso, incluidas comisiones, al menor entre 1.000 USD, saldo y coste contemporáneo de la estructura original. Revalidar ambos presupuestos en t+1, sin sustitución. Desempatar favoreciendo el original.

**Control.** Aplicar EV/desembolso al mismo conjunto restringido. Comparar también V5-B. Separar oportunidades comunes ejecutables, abstenciones y fallos de liquidez. Medir prima, delta monetaria absoluta, gamma, vega y pérdidas extremas.

**Objeción.** Igual prima máxima limita pérdida contractual, pero no iguala sensibilidad ni exposición efectiva. Exigir mejora emparejada bajo estrés sin deterioro de drawdown ni dependencia del mejor día.

## Juez

**Fallo previo vinculante V8.** Admitir dieciséis políticas sobre V5-B, reloj original y ejecución V7. Contraste principal ABCD frente a V5-B y efectivo.

- **A.** Recalibrar con los 50 vecinos históricos más próximos del mismo horario, ocho trimestres previos, variables estandarizadas de compresión, volumen relativo y volumen firmado. Residuos exclusivamente fuera de muestra. Mezcla 50:50 con V5-B.
- **B.** Extensión = retorno de 15 minutos dividido por volatilidad realizada equivalente. Desaceleración = diferencia de retornos consecutivos de cinco minutos, orientada y normalizada. Ajustar probabilidades mediante ridge histórica, sin veto adicional.
- **C.** V7R ya incorpora magnitud implícita. Exigir mediana prevista superior al straddle ATM al ask escalado por √(60/minutos restantes). Contrastar contra precio medio.
- **D.** Maximizar EV neto positivo en USD. Control emparejado con prima y delta nocional dentro de ±10 %, mismo lado, un contrato. Separar cobertura y abstención.

Rechazar sin mejora marginal estresada ajustada al 95 %, resistencia sin mejor día, riesgo no agravado y confirmación inédita.

## Resolución sobre las objeciones

**Aprobado con precisiones vinculantes.** A utilizará residuos fuera de muestra, sin crear soporte artificial. B entrenará únicamente sobre decisiones direccionales ex ante, preservando magnitud condicional y recalculando elegibilidad. C conservará además el control mediana frente al medio para aislar el efecto de la horquilla. D exigirá presupuesto original también al ejecutar, sin sustitución. Evaluar controles emparejados y cobertura completa por separado. Congelar desempates, normalización y tratamiento de faltantes antes de medir.

Prevalecen las reglas numéricas de PROTOCOLO.md.
