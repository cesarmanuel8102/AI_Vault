## 2 auditoría selector
**Selector:** clasificación admitida/rechazada congelada al origen, sin anticipación aparente. Las compras fallidas computan como efectivo.

**Riesgo material:** `mf_signals_joint.py:148` espera valoración de cierre únicamente para compras ejecutables en +1 o +6. Una compra exclusiva entre +2 y +5 sin bid a +60 puede activar la aserción de `mf_signals_minute.py:117`, aunque exista cotización posterior.

**Limitaciones:** `Sel25` excluye ventanas sin etiqueta, mientras `Money25` conserva las resueltas. Los agregados separan trimestre y horario × estructura × régimen, sin cruzarlos conjuntamente. La población amplia ya supera filtros iniciales.

**Comprobación:** conciliar por cohorte ventanas originales V24, etiquetadas, ejecutables, efectivo y cierres pendientes para los seis minutos. Verificar denominadores antes de atribuir ventaja al selector.

## 1 predicción de cruces raros
**Fallo material de ejecución.** `mf_signals_joint.py:148` espera valoración posterior a +60 únicamente para compras ejecutables +1/+6. Una alternativa comprable solo entre +2 y +5 puede quedar sin cierre y disparar `assert` en `mf_signals_minute.py:117`. Comprobar los seis minutos.

**Ponderación incorrecta.** `minute.py:54` divide por observaciones totales, aunque descarta vectores incompletos. Esas ventanas reciben peso inferior a uno. Normalizar por minutos válidos y verificar el mínimo efectivo de entrenamiento.

**Cruces raros.** Barrera congelada, supervivencia y separación trimestral correctas. Sin anticipación directa detectada. `msummary.py:70` informa calibración agregada, insuficiente para detectar sobreconfianza. Comprobar frecuencias observadas por intervalos de probabilidad y sensibilidad por minuto frente al prior condicionado.

## 3 variables locales y pesos dinámicos
**Dos riesgos materiales.** `mf_signals_minute.py:51–54` asigna `1/len(obs)` a cada vector válido, descartando los ausentes. Una ventana parcialmente observada pesa menos de uno, incumpliendo el protocolo. Normalizar por observaciones válidas y comprobar la suma por ventana.

`mf_signals_joint.py:148` solo espera cierre posterior a +60 cuando existe compra viable +1 o +6. Una compra exclusivamente +2…+5 podría provocar una aserción prematura en `minute.py:117`. Comprobar ese escenario con bid +60 ausente.

**Límite interpretativo.** `Coef25` promedia pendientes del detector de cruce sobre ambas cohortes. No mide contribución económica individual ni pesos de dirección y continuidad. Las interacciones temporales parecen correctamente indexadas, sin anticipación evidente.

## 4 ejecución y jerarquía económica
**Riesgo material.** `mf_signals_joint.step()` espera valoración posterior a +60 únicamente para compras ejecutables en +1/+6. Una compra exclusiva de +2…+5 sin bid a +60 puede provocar `assert` en `minute.finish()` aunque exista cotización posterior. Comprobar expresamente ese caso y ampliar la espera a todas las entradas.

**Desviación.** `fit()` pondera por minutos observados, pero descarta vectores incompletos sin renormalizar. Algunas ventanas pueden pesar menos de uno.

**Atribución.** `msummary` representa V24 como efectivo en rechazadas y carece de control independiente de efectivo en admitidas. Verificar comparaciones por cohorte y separar horario, contrato y cobertura.

La jerarquía probabilística, los costes y la decisión previa al ask siguiente parecen coherentes.
