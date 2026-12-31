# Revisión técnica de V12

**A conforme al fallo vinculante.** Implementa retroceso orientado, ineficiencia y logaritmo del cociente de volúmenes. La eliminación de desaceleración e interacción fue deliberada. No detecté fuga temporal ni doble descuento de costes. La elección queda congelada en t.

**Limitación interpretativa.** Sin D, las tres regresiones comparten diseño y muestra. Por linealidad, el ancla EV común se cancela al comparar horizontes, aunque afecta la decisión frente a efectivo.

**Riesgo de selección.** Exigir tres salidas puntuales para entrenar puede excluir episodios ilíquidos adversos. Cuantificar su incidencia antes de atribuir capacidad predictiva.

**B conforme al protocolo.** Las cuatro variables Tiingo respetan el retraso de 15 minutos. El reajuste utiliza únicamente los ocho trimestres anteriores y excluye etiquetas incompletas. Sin cobertura o entrenamiento suficiente, desactiva exclusivamente B. No detecté anticipación ni errores materiales de costes.

**Limitación interpretativa.** `mf_signals_v12.py:49–54` entrena B únicamente con cobertura informativa, mientras su control utiliza toda la muestra. La diferencia mezcla información incremental y composición del entrenamiento. Añadiría un control sin B entrenado sobre idénticas observaciones. La actividad semanal tampoco garantiza cobertura continua ni identifica causalmente un catalizador.

**Sin fallo material en C.** `mf_signals_v12.py:11–23` reproduce las cuatro variables y orientaciones previstas exclusivamente con barras cerradas en t. Entrenamiento trimestral anterior, decisiones congeladas antes de comprar, etiquetas puntuales y contabilización de comisiones y estrés correctos. No detecto fuga temporal.

**Limitación interpretativa.** El EV común anclado a 60 minutos se cancela al comparar horizontes con idéntica matriz de regresores. Su efecto puede concentrarse en decidir efectivo. Separar la contribución de C a seleccionar plazo de la atribuible a descartar entradas. Exigir comparación contra el anclado vacío.

**Sin fallo material aparente en D.** Extrínseco, vega por punto de IV, fricción y pérdida temporal tienen unidades coherentes. El entrenamiento utiliza exclusivamente trimestres anteriores con tres salidas puntuales. La elección se congela antes de ejecutar. No detecto anticipación ni doble contabilización de costes.

**Reserva económica.** Exigir tres cierres puntuales para entrenar selecciona estructuras históricamente más líquidas. Puede sesgar la generalización hacia operaciones con salidas demoradas.

**Interpretación.** El EV común añadido a los tres horizontes se cancela al ordenarlos. Influye directamente en la abstención, mientras la diferenciación temporal depende de los residuos estimados.
