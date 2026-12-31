**Sin fallo invalidante en H1.** Residuo por pata correctamente calculado con IV previa, ajuste temporal y multiplicador 100. La etiqueta respeta la continuación V26 desde el minuto siguiente.

**Limitación material:** `mf_signals_psummary.py:26` incluye H1 frente al puente, pero omite H1 aislada frente a V27-H1 (1 contra 16) en la banda simultánea. Además, el error predictivo exige cobertura conjunta de los 16 modelos, pudiendo excluir estados evaluables para H1.

**H4 sin error invalidante evidente.** El signo de continuación, los empates, las magnitudes condicionadas y el mínimo de 20 ventanas distintas por signo son coherentes. No detecté anticipación.

**Riesgo de ejecución.** `multi()` lanza `ArithmeticError` tras 24 iteraciones sin convergencia, pudiendo abortar todo QC ante clases escasas. Comprobar convergencia y estabilidad numérica.

**Limitación.** El error predictivo común excluye estados posteriores al cierre heredado. La comparación con intervención única resulta esencial para evaluar decisiones recurrentes.

**Sin fallo invalidante evidente en H2.** `retrace()` utiliza exclusivamente bids observados desde la compra efectiva, conserva el último máximo y normaliza correctamente por prima. `labels()` excluye la decisión actual al reconstruir la continuación V26. El entrenamiento respeta trimestres anteriores y peso unitario por ventana.

**Limitación material.** El error predictivo común se mide únicamente hasta la primera salida V26, aunque la política repetida puede seguir decidiendo después. Comparar ejecución repetida contra intervención única para detectar deterioro fuera de esos estados.

**Sin fuga temporal ni fallo invalidante evidente.** H3 respeta ocho trimestres anteriores, mínimo de 100 ventanas por régimen, ponderación unitaria y retorno al modelo común.

**Limitación material.** `local[mask]` marca disponibilidad del especialista antes de comprobar variables válidas. Puede sobreestimar su utilización efectiva. Además, `common` exige pronósticos de las 16 variantes simultáneamente, restringiendo la comparación por disponibilidad de factores ajenos a H3. Recomiendo contabilizar predicciones locales efectivas y errores sobre intersecciones específicas de cada par marginal.
