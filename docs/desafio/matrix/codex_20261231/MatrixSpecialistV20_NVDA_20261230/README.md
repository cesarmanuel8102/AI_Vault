# Matrix Specialist V20 · NVDA

Comenzar por [el informe](resultado/INFORME.md). Las reglas de venta están en [PROTOCOLO.md](PROTOCOLO.md). Consultar el debate previo en [COMITE.md](COMITE.md) y la revisión posterior en [FALLO.md](FALLO.md). Son agentes con roles adversariales, sin independencia estadística. Los cambios técnicos de captura no cambiaron las reglas económicas. La huella SHA-256 del protocolo es 295e917b6c137606a7d736977243021afa7d89186ab41f1bf2d4a6805401d7b7.

## Diseño

Tres proyectos separados reproducen las decisiones de entrada de V19 Estado usando sus fechas y contratos, con valoraciones de ejecución calculadas en QuantConnect. No se adelanta la compra al preparar la suscripción. El diseño condiciona todo al conjunto ya seleccionado. Se compara la salida manteniendo fija la estrategia de entrada. En la carpeta confirmacion se evalúa el selector original desde el calentamiento de 2020 con una sesión adicional para verificar la reconstrucción. No se compra ni se vende en un broker.

Las carteras se contabilizan dentro del algoritmo, sin órdenes nativas de LEAN. Se exige tamaño ≥1 en ambos lados por pata y sellos de fin de barra contemporáneos a la decisión. El precio conjunto combina cierres de barras de un minuto, no garantiza sincronía intraminuto ni ejecución simultánea o prioridad. Los controles +60 y +90 se concilian en las dos entradas por cantidad, ganadoras, neto, peor pérdida, DD y estrés contra los resúmenes de V19. Esta igualdad agregada no es comprobación tick a tick. Los análisis usan la moneda USD. El criterio de doble coste es un escenario de estrés. Las comisiones son supuestos y no extractos del broker.

H1 equivale a deterioro conjunto. H2 activa una salida ante reversión tras expansión y el resto de estados no vende por ese detector. H3 busca divergencia con horquilla estable o menor. H4 es un requisito de persistencia de dos minutos consecutivos por causa. Cuando hay varios detectores se acepta el primero que avisa y cumple H4 si está activa. La etiqueta H1+H2+H3+H4 identifica esta unión con persistencia. No exige señales incompatibles a la vez. Entre +16 y +88 se puede anticipar la salida. Una decisión a +89 conduce igualmente a la salida límite +90. La fecha del máximo posterior solo sirve para etiquetar resultados después de vender.

Las bandas usan meses completos por calendario, 30.000 repeticiones y una corrección simultánea por máximo desvío para 64 contrastes en cada tramo. El último mes de DYN termina el 28 de diciembre. No hay corrección por todas las versiones desde V1, ni inferencia prospectiva. Las cifras de coste ×2 y la distribución por meses se calculan en LEAN. En comparacion.csv, saved y lost son diferencias **con signo** para no ganadoras y ganadoras a +60, no ahorro y gasto garantizados. no_best es el cambio bajo estrés sin el día de mayor mejora frente a +60. La columna width es la semiamplitud simultánea en USD. inferior60 e inferior90 solo se aplican a las 16 políticas experimentales.

## Verificación sin nuevos backtests

Se requiere Python con numpy y pandas, pytest y Node. El cotejo automático busca los resultados de V19 en la carpeta original D:/MatrixSpecialistV19Estado_NVDA_20261230. Los archivos de resumen se conservan localmente. Si faltan, analizar.py requiere conexión autenticada a la API de QC para leer el resumen del ID correspondiente. No ejecutar lote.py para revisar lo ya medido.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD="1"
python -B -X utf8 -m pytest -q -p no:cacheprovider
foreach ($tag in "DYN","ANT","HIST") {
    python -B -X utf8 analizar.py $tag
    if ($LASTEXITCODE) {throw "Conciliación fallida"}
}
python -B -X utf8 informe.py
node panel.cjs
```

Los archivos *.id.json contienen las huellas y los identificadores. *.qc.json guarda el resumen de cada ejecución completada. mf_signals_exit.py y mf_signals_score.py contienen la lógica económica. test_qc.py comprueba callbacks repetidos y el cierre del informe. El panel local permite cambiar de periodo, entrada y política. El conjunto de resultados está en resultado/resumen.csv.

## Incidencias

QC rechazó la primera preparación por compresión y la siguiente compilación por posible exportación de cotizaciones. Los análisis se trasladaron al entorno hospedado. Los resultados recuperados son estadísticas agregadas de la propia estrategia. Dos ejecuciones posteriores fallaron por callbacks repetidos y una por faltar la importación del módulo de resumen al cierre. Los registros están en intento1 e intento2 y quedan excluidos de los resultados. La versión final comprueba un solo evento por minuto y se ensayó localmente hasta el cierre del informe. Se conservaron los proyectos. No se cambió el protocolo para compensar los resultados.

La confirmación independiente de la cinta se ejecutó en el proyecto 41960266. Desde confirmacion, ejecutar python -B -X utf8 resumen.py para cotejar los resúmenes agregados, la extensión y el diagnóstico descriptivo de avisos. Después, desde la carpeta principal ejecutar python -B verificar.py para los controles cruzados. La extensión no proporciona operaciones fuera de muestra. El diagnóstico de frecuencia relativa de alertas se añadió después de la primera medición y no alteró las reglas ni eligió ganadores.
