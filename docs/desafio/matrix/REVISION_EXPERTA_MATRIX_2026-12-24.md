# Matrix — revisión experta de lógica y matemática (2026-12-24)

Revisión independiente sobre `docs/desafio/matrix/` (SHA 8d3b730e), comité
c976c782, registro de 976 operaciones y pesos sobre 68 completas.
Verificación propia desde `poblar_completas.csv` y `registro_operaciones_v2.csv`.

## Veredicto en una línea

La Matrix es un buen instrumento de registro y una mala base, hoy, para
afirmar pesos: la matemática sostiene "no hay patrón demostrado" y no
sostiene "manda theta" como peso medido. Esa segunda frase es
interpretación económica razonable, no resultado estadístico de esta muestra.

## Lo que la matemática sí sostiene

1. **Modelo completo peor que la media fuera de muestra**: R² OOS = −0,10
   (MSE 0,0906 vs 0,0822). Correcto y es el resultado principal.
2. **Media negativa del vehículo**: neto/prima medio −6,9 % en las 68,
   −USD 5.742 en las 135. Comprar convexidad sin pagador pierde; coherente
   con todo lo medido antes.
3. **Spread pequeño en SPY líquido**: media 1,0 % de prima. Descriptivo válido.
4. **Nada a paper**: correcto con cualquier lectura.

## Lo que no sostiene, con evidencia

### 1. "Manda theta" no sale de estos números

- `theta_sobre_prima` es negativo (−0,02 a −0,65). Su correlación Pearson
  con neto/prima es **−0,31**: es decir, theta más negativo (más decay por
  día) se asocia a *mejor* resultado, lo contrario de la lectura publicada.
- Spearman es **−0,075**: la relación monótona casi no existe. Pearson lo
  arrastran unos pocos TP grandes de la celda 0 (delta 0,30, DTE 5-10,
  theta/prima ≈ −0,46, media de celda +23,7 % con n=8).
- **Sin la celda 0, la correlación cambia de signo: +0,13** (n=60, media
  −10,9 %). Un peso que cambia de signo al quitar 8 de 68 observaciones no
  es un peso: es un artefacto de celda.
- Significancia: t ≈ −2,64, p ≈ 0,01 sin corregir; con 15 correlaciones
  examinadas, Bonferroni exige p < 0,0033. No sobrevive multiplicidad.
- La importancia de permutación de theta (0,026) se mide sobre un modelo
  con R² OOS negativo: permutar una variable de un modelo que predice peor
  que la media no prueba que la variable prediga; prueba que el modelo la
  usa. Importancia sobre modelo inválido no es evidencia.

Conclusión: theta como coste es verdad económica y está demostrada
familia a familia en casa; como *peso estimado por la Matrix* no está
demostrado, y el signo bruto apunta al revés por confusión con la celda.

### 2. Confusión por diseño: rotación determinista

- Celda correlaciona 0,90 con DTE y 0,79 con theta/prima; gamma·spot
  −0,79 con DTE; vega/prima −0,89 con delta. Las griegas son funciones
  deterministas de (spot, strike, DTE, IV): viven en una variedad de baja
  dimensión. Permutar una griega manteniendo las demás crea contratos
  imposibles; la importancia resultante no tiene interpretación causal.
- `celda` entró como variable numérica ordinal 0-8: eso impone que la
  celda 8 es "ocho veces" la 1. Sin sentido; debió ser categórica o salir.
- La rotación fija de 9 celdas con dirección alterna confunde celda con
  día de semana y con calendario: cada celda cae siempre en la misma
  posición del ciclo de 9 sesiones. No es diseño factorial aleatorizado;
  es un calendario. Efectos de celda y efectos de fecha son inseparables.
- Salida TP/stop ±50 % o tiempo mezcla tres regímenes de payoff (6 TP
  media +55 %, 8 stop media −54 %, 54 tiempo media −6,8 %). El objetivo
  neto/prima está truncado por la regla de salida: los pesos miden en
  parte la regla, no la variable.

### 3. Muestra: n, truncamiento y registro heterogéneo

- n=68 completas, p=15 variables, entrenamiento temporal de 34. Diez
  observaciones por variable exigirían 150 solo para entrenar; el comité
  pidió ≥250 con captura completa. Estamos en un tercio del mínimo para
  una sola familia, y la validación es un único corte mitad/mitad sin
  intervalos: el R² OOS −0,10 tiene una incertidumbre enorme no reportada.
- El truncamiento del log no es aleatorio: las 68 completas son las
  **primeras** cronológicamente (2026-01-05 a 2026-06-30). La segunda
  mitad de 2026 no tiene variables. La "validación temporal" valida dentro
  del primer semestre, no sobre el año. Sesgo de selección temporal.
- Skew constante 0,0: variable declarada en el esquema y no capturada.
  Correcto excluirla; incorrecto seguir contándola como cobertura del
  esquema. La Matrix v1 no midió skew, pendiente real ni pagador.
- Pagador constante ("ninguno identificado") en las 68: varianza cero,
  peso inestimable por construcción. El campo obligatorio está bien como
  disciplina; como variable no aporta hasta que haya clases distintas.
- Registro de 976: mezcla familias, subyacentes, ventanas y reglas;
  prima falta en 60 %, spread en 90 %, score en 97 %; neto/prima existe
  solo en 389. Además hay solape: variantes Yoel sobre las mismas
  operaciones cuentan varias veces (263+143+80+68+...). Agrupar eso como
  "976 operaciones" infla n y viola independencia. Es un inventario útil,
  no una muestra estadística.
- Fees imputados USD 2/op uniformes y objetivo neto/prima con prima en
  denominador: heterocedasticidad mecánica (primas pequeñas, retornos
  extremos) que Pearson y MSE castigan mal. Mejor objetivo: neto en USD
  por unidad de riesgo presupuestado, o retorno con winsorización declarada.

### 4. Método de pesos

- Ridge con λ=10 fijo, sin selección ni sensibilidad: con p=15 y n=34 de
  entrenamiento, el resultado depende de λ más que de los datos.
- Estabilidad de signo entre mitades con n=34 por mitad: un signo estable
  en dos muestras pequeñas es débil; theta "estable" en coeficiente ridge
  convive con correlación que cambia de signo sin la celda 0.
- Correlaciones todas contra todas sin corrección de multiplicidad ni
  intervalos: como mapa descriptivo vale; como evidencia, no.
- Sin contrafactual: no se registró qué habría pasado sin entrar o con
  otra celda el mismo día. Sin eso, "peso" es asociación, no efecto.

## Correcciones para nivel serio, en orden

1. **Captura sin truncar**: Object Store o partición por trimestre;
   validar conteo de líneas contra órdenes antes de analizar. Skew real
   (IV put 25Δ − IV call 25Δ) o retirarlo del esquema.
2. **Diseño factorial aleatorizado**: celda asignada al azar cada sesión
   (semilla registrada), dirección aleatoria independiente, para romper
   confusión celda-calendario. Alternativa superior: cada día, registrar
   *todas* las celdas como contrafactuales en shadow y ejecutar una.
3. **Objetivo y descomposición**: P&L descompuesto por griega con
   revaluación (delta·ΔS + ½gamma·ΔS² + theta·Δt + vega·ΔIV + residuo),
   neto en USD y por riesgo; spread cruzado medido, no imputado.
4. **Variables primitivas, no derivadas redundantes**: entrar con
   (moneyness, DTE, IV, skew, pendiente, VIX, régimen, spread %) y dejar
   las griegas para la descomposición, no como predictores simultáneos.
   Celda categórica o fuera.
5. **Validación seria**: walk-forward con varios cortes, intervalos por
   bootstrap en bloques de sesión, corrección de multiplicidad declarada,
   λ elegido por validación interna, Spearman junto a Pearson, y
   sensibilidad a quitar cada celda (leave-one-cell-out) como prueba
   obligatoria de cualquier peso afirmado.
6. **n honesto**: ≥250 operaciones de *una* familia con captura completa
   antes de hablar de pesos; el registro heterogéneo se reporta como
   inventario con duplicados marcados, no como muestra.
7. **Pagador con varianza**: incluir al menos una clase con pagador
   identificado (p. ej. venta definida o flujo forzado en shadow) o
   declarar que la Matrix solo mide compra de convexidad.

## Afirmación final que la matemática permite hoy

"En 68 operaciones SPY de compra de convexidad, primer semestre 2026,
ningún modelo con las variables capturadas predice fuera de muestra mejor
que la media; la pérdida media es coherente con pagar theta y spread sin
pagador. Ningún peso individual está demostrado." Todo lo demás es
hipótesis para la próxima corrida, no resultado.
