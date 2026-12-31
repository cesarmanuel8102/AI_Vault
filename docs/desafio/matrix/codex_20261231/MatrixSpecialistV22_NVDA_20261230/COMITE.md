# Comité previo V22

**Objeción.** Maximizar neto previsto en USD favorece contratos con mayor prima, delta o convexidad. Un contrato por pata y techo de 1.000 USD no igualan riesgo. Además, elegir retrospectivamente entre strikes con cotización futura válida introduce selección anticipada.

**Control.** Congelar candidatos al origen, mismo vencimiento, sentido y número de patas. Seleccionar exclusivamente con información disponible entonces. Si falla la ejecución elegida, efectivo sin sustitución. Comparar contra contrato original con idénticos horarios y costes. Reportar diferencial monetario, rendimiento sobre prima, exposición delta/gamma, pérdida máxima, cobertura y concentración. Exigir ventaja bajo estrés sin mejor día y sin deterioro del drawdown.

**Objeción.** Entrenar exclusivamente con compras ejecutables en ambos minutos condiciona la muestra a liquidez futura. Elegir +6 puede parecer ventajoso porque desaparecen operaciones difíciles.

**Control.** Congelar contrato y horario al origen, sin consultar cotizaciones posteriores. Si falla la compra elegida, permanecer en efectivo, sin sustitución. Entrenar el diferencial económico entre políticas incluyendo efectivo cero cuando corresponda, sin imputar precios. Comparar contra +1 y +6 fijos sobre todas las señales admitidas. Descomponer por ambas ejecutables, solo +1, solo +6 y ninguna. Medir separadamente ahorro de prima, oportunidad perdida y cobertura. Exigir ventaja estresada robusta también entre compras emparejadas.

**Objeción.** V21-H3 ahorró 578 USD en perdedoras y sacrificó 4.448 en ganadoras. Ridge en dólares puede quedar dominado por pocos extremos. Cambiar strike también modifica el instante del retroceso y confunde selección con salida.

**Control.** Detectar el primer retroceso sobre el contrato efectivamente elegido. Predecir bid siguiente menos bid +60, neto de costes diferenciales. Vender únicamente si es positivo. Sin cobertura, conservar +60. Comparar cada política con idéntico contrato y entrada manteniendo +60. Exigir mejora estresada sin mejor día, DD no superior y estabilidad temporal. Reportar pérdidas evitadas, ganancias sacrificadas y peor 5 % de diferenciales.

**Objeción.** V21 redujo 72,18% el error de curvatura y sacrificó $3.560 operando su residuo. Multiplicar interacciones por régimen con 94 operaciones recientes favorece sobreajuste. Además, seleccionar contratos usando ejecutabilidad futura introduce anticipación.

**Control.** Congelar escenarios, regularización y alternativas elegibles al decidir. Comparar los ocho subconjuntos de decisiones con idénticas ventanas, conservando rechazos y efectivo. Atribuir mediante diferencias marginales pareadas sobre todas las combinaciones. Exigir que las interacciones superen al modelo aditivo en error y PnL estresado, con intervalos simultáneos por bloques mensuales, resistencia sin mejor día y réplica temporal. Separar cobertura de rentabilidad.

## Juez

**Autorizar V22 como ensayo retrospectivo.** Congelar candidatos, escenarios y regularización antes de medir. Aprobar diferenciales USD propuestos, efectivo ante entrada fallida, retroceso propio y ocho combinaciones. Sin cobertura, conservar referencia.

**Objeción principal.** Las interacciones pueden memorizar extremos y favorecer contratos de mayor riesgo. Comparar también rendimiento por prima, exposición y pérdidas extremas.

**Rechazo.** Exigir que los cruces superen al modelo aditivo en error predictivo y beneficio estresado, con intervalos simultáneos del 95 % por bloques mensuales. Exigir superioridad frente a horarios fijos, resistencia sin mejor jornada, drawdown no agravado y réplica temporal. Separar mejora económica de cambios de cobertura.
