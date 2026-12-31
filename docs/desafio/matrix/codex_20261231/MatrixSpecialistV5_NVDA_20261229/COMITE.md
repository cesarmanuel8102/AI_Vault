**A · Valoración neta ex ante**

**Regla congelada.** Sustituir el veto de magnitud del straddle por EV estrictamente positivo para toda estructura, conservando dirección, elegibilidad y demás filtros. En t, usar `dist(v)` de V2, magnitud truncada a 400 pb y probabilidad direccional vigente. Calibrar IV por pata al medio, carry cero, y revalorizar a t+60 con volatilidad constante. Restar ask observado, media horquilla proyectada de salida y 2 USD por pata. Sin IV válida, abstenerse. Congelar decisión en t, ejecutar en t+1 con revalidación habitual. Nunca condicionar al retorno realizado.

**Objeción principal.** La independencia entre signo y magnitud, la truncación de colas y la IV constante pueden fabricar esperanza positiva precisamente donde existe riesgo de salto o contracción de volatilidad. V3-D ya exige EV positivo al strangle.

**Medición pareada.** Comparar cada política con su gemela sin A. Separar operaciones incorporadas, eliminadas y desplazadas, EV previsto frente a PnL, costes y prima consumida.

**Muerte.** Rechazar si el límite inferior simultáneo del 95 % incremental bajo estrés no supera cero, depende del mejor día, agrava drawdown o carece de confirmación inédita.

**Regla.** `varfit` devuelve volatilidad total σ√T. Normalizar antes de calcular el ratio. Fijar strike ATM y vencimiento al origen. Estimar IV media call/put al medio en t y t+60, con cotizaciones válidas simultáneas. Entrenar trimestralmente ridge estandarizada (λ=0,1) sobre log(IV futura/IV inicial), ocho trimestres completos, mínimo 100 ejemplos. Predictores contemporáneos: IV, minutos restantes, franja, retorno y volatilidad realizada de 30 minutos, horquilla relativa. Sin cobertura, conservar IV constante. Multiplicar la IV inicial de cada pata por el ratio pronosticado, descontar tiempo restante y exigir EV positivo tras ask, comisiones y media horquilla de salida.

**Objeción.** El strike inicialmente ATM puede terminar profundamente ITM/OTM. La inversión de IV pierde estabilidad y excluir cotizaciones futuras inválidas selecciona movimientos benignos. El ratio ATM tampoco representa necesariamente las alas.

**Medición pareada.** Comparar contra idéntico veto con ratio uno. Medir MAE del logaritmo, error de valoración al bid, cobertura y neto estresado.

**Muerte.** Descartar sin mejora predictiva y económica simultánea ajustada por multiplicidad, sin mejor día diferencial o con mayor drawdown.

**Regla C.** En cada origen elegible, congelar acción larga (máximo entero), call/put ATM e ITM adyacente, verticales de débito ATM–OTM y strangle OTM adyacente. Mismo vencimiento próximo, máximo USD 1.000 incluidas comisiones, una estructura, un contrato por pata. Revalorizar a 60 minutos mediante distribución V2 e IV constante por pata. Elegir máximo positivo de beneficio esperado neto dividido por pérdida esperada en el peor 5 % de escenarios (mínimo USD 1). Desempatar por menor desembolso y orden anterior. Efectivo si ninguno cumple.

Ejecutar conjuntamente en t+1, compras al ask, ventas al bid, tamaño suficiente y diferencial ≤10 %. Sin sustitución. Liquidación inversa común.

**Objeción.** La distribución truncada a 400 pb y la IV constante pueden infravalorar riesgo extremo y favorecer artificialmente verticales. El código heredado carece de ITM explícitos.

**Medición pareada.** Ocho contrastes marginales, idénticos pronósticos, reloj y salidas. Separar selección de vehículo, abstención y exposición.

**Muerte.** Rechazar si el incremento estresado carece de significación ajustada, desaparece sin el mejor día, agrava drawdown o falla prospectivamente.

**D — Rescatar por valor económico, no por frecuencia de cola.** Un movimiento inferior a 150 pb puede rentabilizar un strangle barato.

**Regla congelada.** Mantener intactos los strangles admitidos por V4-A. Para los rechazados exclusivamente por A, exigir todos los filtros originales y una segunda valoración independiente del pronóstico. Cada trimestre, construir la distribución empírica de retornos NVDA a 60 minutos de los ocho trimestres anteriores, por horario original, incluyendo todos los orígenes válidos. Aplicar esos retornos al spot actual y revalorizar ambas patas actuales con IV constante. Rescatar únicamente si el valor medio terminal supera el ask conjunto, cuatro comisiones y media horquilla conjunta de salida proyectada, también bajo estrés. Sin calibrar con los 41 casos.

**Objeción.** La distribución histórica incondicional mezcla regímenes y puede sobrevalorar convexidad cuando cambia la volatilidad.

**Medición pareada.** V4-A frente a V4-A+D y V3-D, mismas fechas y capital. Desglosar rescates, pérdidas evitadas, oportunidades bloqueadas y concentración.

**Muerte.** Rechazar si el incremento estresado no supera cero con intervalo simultáneo del 95 %, desaparece sin su mejor día o agrava drawdown.

**Fallo previo vinculante V5.** Apruebo el ensayo retrospectivo, sin autorización de adopción. Dieciséis políticas sobre V3-D, controles V2 y V4-A. Contraste principal ABCD frente a V3-D y efectivo.

- **A.** Sustituye exclusivamente el veto de magnitud por EV neto positivo.
- **B.** Exige EV positivo con IV variable normalizada. Conserva el veto salvo A. Comparar adicionalmente contra ratio unitario.
- **C.** Selecciona máximo EV/ES positivo entre estructuras elegibles, utilizando la IV correspondiente. Sin C, conservar puertas direccionales originales.
- **D.** Aplicar a todo strangle antes de seleccionar. Exigir EV positivo vigente y superar V4-A o rescate histórico estresado con IV constante. Mantener intactos los demás candidatos.

**Objeción decisiva.** Colas truncadas, dependencia signo-magnitud y extrapolación de IV pueden favorecer artificialmente estructuras complejas. Auditar cobertura, calibración, exposición y ejecución simultánea.

Exigir ocho contrastes marginales por regla, intervalos simultáneos mensuales del 95 %, mejora estresada sin mejor día, drawdown no agravado y confirmación inédita. Ningún máximo retrospectivo valida superioridad.
