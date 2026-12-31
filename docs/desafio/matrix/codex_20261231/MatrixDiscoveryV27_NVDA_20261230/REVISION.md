**Sin fallo invalidante detectado en H3.** IV anualizada correctamente, delta y gamma calculadas cinco minutos antes, multiplicador 100, entrenamiento trimestral y recuperación de V26 ante datos insuficientes.

**Limitación material:** `mf_signals_motion.py:88–98` agrega errores de continuación sobre todas las variantes y estados, incluso posteriores a la salida, mientras la cartera opera únicamente el contrato original. Una mejora predictiva agregada podría ocultar deterioro en decisiones ejecutables. `mf_signals_osummary.py` tampoco separa cobertura efectiva de H3 y recurso al modelo heredado.

**H4 conforme, sin anticipación directa detectada.** `peak()` utiliza el último máximo observado desde la compra ejecutable, exige plusvalía neta y respeta la primera salida heredada.

**Limitación material.** Entrena contra mantener hasta +60, aunque V26 o H3 podrían vender antes. Aprende un contrafactual distinto del beneficio incremental realmente buscado. Además, `motion.py:121` cuenta avisos H4 incluso en operaciones vetadas o previamente cerradas. Verificar eficacia exclusivamente mediante los ocho pares económicos de `osummary.py`, distinguiendo avisos de adelantos efectivos y ganancias sacrificadas.

**Sin fallo invalidante ni fuga temporal en H1.** `motion.py:36–42,111–119` respeta ocho trimestres anteriores, diez ventanas por régimen, contracción hacia la media conjunta, etiquetas contrafactuales V26-14 y prioridad sobre H2. El control 19 comparte soporte. Los 37 contrastes incluyen los ocho marginales correspondientes.

**Limitación material.** `osummary.py:19` agrega regímenes y vetos, sin distinguir falta de soporte de expectativa favorable. Registrar por trimestre y régimen número elegible, expectativa contraída y vetos sobre compras ejecutables permitiría comprobar si existe evidencia suficiente o mera inactividad.

**Sin fallo invalidante ni fuga temporal detectable.** H2 reconstruye vetos históricos, incluye compras fallidas como cero, conserva la salida V26 y respeta la prioridad de H1.

**Desviación.** `rescue_x()` utiliza retorno orientado normalizado por la barrera, transformación no explicitada en el protocolo.

**Limitación material.** `Count27` agrega disponibilidad del modelo y vetos por separado. No permite distinguir cuántos vetos tenían soporte efectivo de entrenamiento. Registrar esa intersección por trimestre para separar ausencia de evidencia de rechazo predictivo.

Antes de lanzar se añadió soporte por trimestre, error en posiciones abiertas comunes y retorno H2 en log sin normalizar. Alertas y adelantos se distinguen en Pair27.
