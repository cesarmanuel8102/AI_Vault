**H1 sin fuga temporal ni fallo invalidante identificado.** `mf_signals_clock.py:66–70,90–91` reconstruye correctamente pagos +6 incluyendo cruces tempranos y compras fallidas. La elección utiliza exclusivamente probabilidades originales y conserva referencia ante empate o soporte incompleto.

**Limitación material:** `mf_signals_csummary.py:33–41` presenta delta y gamma agregadas por cartera, sin exposición pareada sobre operaciones comunes. Además, `alt` cuenta alternativas elegidas incluso sin ejecución. Esto puede confundir mejora por selección, cambio de riesgo y cobertura. Recomiendo conciliar alternativas elegidas, ejecutadas y exposición diferencial en los ocho contrastes H1.

**H2 conforme, sin fuga temporal detectada.** `clock.py:68–70,91` reconstruye ambas entradas sobre idénticas supervivientes, incluyendo +6 tras cruces posteriores y compras fallidas como efectivo. `plan` utiliza pronósticos disponibles al decidir, anticipa una sola vez y conserva +6 por defecto.

**Limitación de atribución.** Con H3 activo, anticipar puede evitar un veto posterior. El diferencial marginal mezcla ahorro de prima y cambio de participación. `csummary.py:30–35` separa cobertura, pero agrupa vetos y fallos de ejecución. Comprobar ambos por separado y verificar que, en compras comunes con idéntico cierre, el diferencial neto coincide con el ahorro de prima.

**Sin fallo invalidante ni fuga temporal evidente en H3.** `mf_signals_clock.py:53–55` compara el mismo contrato y tabla histórica con probabilidades originales y actuales. Respeta el deterioro estricto y doble negativo. `mf_signals_csummary.py:23–35` comprueba la incompatibilidad con anticipaciones H2 y calcula los ocho contrastes marginales.

**Limitación.** El contador `veto` incluye compras que habrían fallado por liquidez. Además, `changed` excluye operaciones de neto cero con costes estresados. Conviene separar vetos emitidos, ejecutables y económicamente efectivos, verificando que cada diferencial H3 corresponde exclusivamente a la operación contrafactual cancelada.

**Sin fuga temporal material detectada.** H4 entrena exclusivamente con ocho trimestres anteriores, pondera cada ventana por igual y ejecuta al siguiente bid válido. Los precios futuros intervienen únicamente en etiquetas y liquidación.

**Limitación económica.** El ridge aprende también de contratos sin compra ejecutable entre +1 y +6, siempre que tengan valoración final. Puede trasladar patrones de liquidez ajenos a posiciones realizables. Cuantificar esa proporción.

**Atribución.** El contraste contra deterioro sin modelo solo cubre H4 aislada (8 frente a 18). Los ocho marginales permiten evaluar H4, pero no aislar la contribución predictiva del ridge en cada combinación.
