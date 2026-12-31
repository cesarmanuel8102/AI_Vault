# NVDA V28 · prerregistro y comité
**Autorizar V28 exploratoria.** Principal H1+H2+H3+H4 sobre V27-H1, contratos y compras idénticos. Evaluar 16 combinaciones, puente ridge y salida heredada.

Δ = bid de continuación V26 desde j+1 menos bid inmediato ejecutable. Vender si Δ previsto es negativo. Etiquetas históricas con políticas entonces vigentes, ignorando la decisión actual.

H1 usará IV previa ajustada temporalmente. H2 incluirá todas las posiciones. H3 exigirá 100 ventanas por régimen, con retorno al modelo común. H4 combinará probabilidades y magnitudes condicionadas, respetando el signo convenido.

**Objeción decisiva.** Reevaluar repetidamente modifica la continuación utilizada como etiqueta. Exigir control de intervención única en la primera discrepancia, retomando después V26.

**Rechazo.** Exigir menor error absoluto común y mejora estresada simultánea frente al puente y referencia, resistencia sin mejor jornada, drawdown no agravado y réplica temporal.

**Objeción.** La sorpresa de prima puede reflejar cambios contemporáneos de IV, horquilla o asincronía, sin anticipar recuperación. El precio medio tampoco es liquidable.

**H1.** Para cada pata, estimar con `varfit` la volatilidad total del medio cinco minutos antes. Revalorar mediante `mark` al spot actual multiplicando aquella volatilidad por √(minutos restantes actuales/minutos restantes anteriores). Residuo en USD = 100 × (medio observado − teórico). Incorporar residuos separados de call y put al ridge puente. Sin cotización válida, conservar control. Etiqueta de continuación según V26 congelada desde el minuto siguiente.

**Falsación.** Exigir menor error absoluto en estados comunes, ventaja estresada frente al puente y V27-H1, ocho marginales, resistencia sin mejor jornada y réplica temporal.

**Objeción.** V27 adelantó 31 cierres, protegió $709 y sacrificó $3.611. Dos ridge sobre partes positiva y negativa con idéntico diseño y regularización reproducen algebraicamente el ridge directo. Esa descomposición carece de aporte independiente.

**H4.** Definir Δ como venta inmediata menos continuación V26 congelada. Estimar probabilidades de Δ positivo, negativo o cero mediante logística multinomial y magnitudes absolutas condicionadas por signo mediante ridge, truncadas en cero. Vender si p₊μ₊−p₋μ₋>0. Penalización 0,1, ocho trimestres anteriores, peso unitario por ventana, mínimo 100 ventanas y 20 por signo no nulo. Sin soporte conservar V26.

**Falsación.** Comparar contra ridge puente y ocho marginales, mismas compras. Exigir menor error monetario, ventaja estresada simultánea, resistencia sin mejor jornada y réplica temporal.

**Objeción.** V27-H4 adelantó 31 cierres, empeoró 21 y sacrificó 2.902 USD netos. Un retroceso profundo puede preceder tanto recuperación como agotamiento.

**H2.** En cada deterioro añadir al ridge tres variables: caída desde el último máximo del bid observado desde la compra, dividida por prima pagada; minutos desde ese máximo; recuperación desde el mínimo posterior al máximo, dividida por prima pagada. Incluir ganadoras y perdedoras. Etiqueta monetaria de continuar con V26 congelada desde j+1 menos vender al siguiente bid. Vender si la predicción es negativa.

**Falsación.** Comparar contra ridge puente y ocho pares sin H2. Exigir mejora predictiva común y económica estresada, resistente al mejor día, replicada temporalmente. Medir ganancias sacrificadas y recuperaciones preservadas.

**Objeción.** V27-H1 ya selecciona por régimen de volatilidad. Reutilizarlo en H3 puede reducir drásticamente el soporte efectivo y confundir especialización con selección histórica.

**Regla.** Congelar el régimen V22 al origen. Ajustar trimestralmente ridge 0,1 independiente por régimen, idénticas variables y etiquetas al modelo común, ocho trimestres anteriores y mínimo 100 ventanas ejecutables con deterioro por régimen. Peso total uno por ventana. Sin soporte, conservar el modelo común. Etiquetar continuación mediante V26 vigente históricamente, ignorando su decisión del minuto actual. Vender ante primer diferencial negativo.

**Falsación.** Comparar ocho marginales contra modelos comunes equivalentes. Exigir menor error en estados compartidos y ventaja estresada simultánea, resistente sin mejor jornada y replicada temporalmente. Informar soporte efectivo por régimen.

## Reglas definitivas

Prevalece el signo del juez en todos los casos. Mismos periodos, libro interno, liquidez y costes V27. H1 y H4 primero dentro de cada ventana. Máscara binaria 1 H1, 2 H2, 4 H3, 8 H4. Cero es puente sin variables adicionales. Salida V27-H1 en 16, V27-H1+H2 en 17, efectivo en 18. Índices 19 a 34 para intervención única de máscaras 0 a 15. Principal 15 sobre V27-H1. Ninguna entrada nueva. Sin soporte o datos, conservar acción heredada salvo H3 sin soporte local que usa modelo común equivalente. No vender anticipadamente por empate. Primer bid válido desde el minuto posterior al aviso. Sin decisión temprana, +60.

Ridge 0,1 y multinomial con penalización L2 0,1 sobre media ponderada, sin penalizar interceptos. Diseño estándar V26, reloj e interacciones, pronósticos por estado de deterioro +11…58. Ventanas amplias de referencia con compra ejecutable simulada antes de veto, peso total uno por ventana. Ocho trimestres anteriores, mínimo 100 ventanas útiles. Magnitudes H4 condicionadas con los pesos de origen renormalizados, 20 ventanas distintas por signo no nulo. Clases ausentes sin masa. Medir error común antes del primer cierre heredado incluido el disparador, solo estados donde todas las variantes predicen. Medir aparte pronósticos aplicables y recurrencia. Etiqueta del minuto actual compara venta siguiente con primera venta que habría producido V26 desde el siguiente minuto o +60. No usar la etiqueta para decidir.

30.000 remuestreos mensuales por tramo. Banda simultánea del 95 % con máximo absoluto sobre 32 marginales, 3 comparaciones de la primaria frente a 0,16,17 y 16 comparaciones de revisión repetida contra intervención única. Base reutilizada y ningún ajuste a la vista de resultados. Rechazar promoción sin réplica en todos los tramos.
Enmienda previa al lanzamiento. Se amplía la banda de 51 a 56 contrastes para incluir puente y cuatro variantes aisladas frente a V27-H1. Conteo de estados de especialista efectivo y errores pareados frente al modelo común equivalente para H3, para las demás variantes frente a desactivar su bit menor. Hasta 60 iteraciones Newton, sin aceptar falta de convergencia.
