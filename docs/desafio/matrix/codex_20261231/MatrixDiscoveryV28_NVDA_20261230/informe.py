from prep import *
p=Path('resultado')
s="""# Matrix Specialist V28 para NVDA · 30 diciembre 2026

**No promover V28.** El modelo completo produce 4.856 USD frente a 5.322 de V27 H1 y 5.365 de V27 H1+H2. Las 81 compras de V27 H1 se repiten por contrato y minuto en las 16 políticas, incluidas las 16 réplicas de intervención única. La otra referencia añade dos operaciones por 43 USD. V27 se conserva sin cambios.

[Protocolo con comité previo](../PROTOCOLO.md) · [Revisión técnica](../REVISION.md) · [Fallo del juez](../FALLO.md) · [Resumen](resumen.csv) · [Carteras](carteras.csv) · [Predicción conjunta](predictivo.csv) · [Error por régimen](error.csv) · [Error pareado](pareado.csv) · [Contrastes por periodo](pares.csv) · [Contrastes agregados](contrastes.csv) · [Marginales](marginales.csv)

## Prueba

La referencia de entrada es V27 H1. Su regla de liquidación es la de V26. El modelo puente usa las variables de deterioro originales y aprende una etiqueta distinta. Compara vender al primer bid desde el minuto siguiente con dejar pasar el aviso y retomar la política V26 vigente entonces. Entre +11 y +58 puede revisar en cada deterioro. El control de intervención única vuelve a V26 tras la primera discrepancia. La decisión usa únicamente variables disponibles en ese minuto. Los precios posteriores entran en las etiquetas históricas y en la liquidación. Se estimó cada trimestre con hasta ocho trimestres anteriores. Para cada variante la falta de soporte devuelve la decisión heredada, o el modelo conjunto si falta un especialista. H1 y H4 se evaluaron antes de los demás factores dentro de las mismas ventanas en QC.

## Atribución

- H1. Diferencia entre prima media y valoración con IV de cinco minutos antes, corregida por reloj, por pata. Reprecio con tipos y dividendos cero. Incluye posibles variaciones de IV, asincronía y horquilla. Aislada pierde 365 USD ante el puente. Sus 14 mejoras suman 274 y sus 13 deterioros cuestan 639. El precio medio se usa como característica y la liquidación se calcula al bid.
- H4. Modelo multinomial de signo y magnitudes condicionales. Aislada reduce el error de 80,15 a 80,03 USD, pero pierde 366 frente al puente. Seis mejoras suman 97 y once empeoramientos cuestan 463. Las mismas 43 ganadoras que el puente dejan menos dinero en total. H1+H4 pierde 439 frente a V27 H1.
- H2. Retroceso, edad del máximo y recuperación desde el mínimo posterior al máximo. Pierde 285 frente al puente. Marginal positivo en cuatro de ocho comparaciones.
- H3. Especialización por expansión o contracción de volatilidad intradía al origen. Aporta 127 frente al puente, con diferencias de +60, +16 y +51. Frente a V27 H1 aporta +45, +56 y −83. Solo 18 USD en total. En la primera ventana una sola operación explica los 45 USD. La ventaja bajo estrés frente a V27 H1 es 19,50 USD en total y negativa en 2022–26. La comparación de una sola intervención H3 empata a V27 H1. No hay evidencia suficiente de superioridad.
- V28 completa. 39 resultados cambian frente a V27 H1. Mejora 21 por 595 y empeora 18 por 1.061. Se pierden seis ganadoras y se recupera una. Frente a intervenir una vez, solo cinco resultados cambian, cuatro mejoras por 20 y una pérdida relativa de 7. La repetición del análisis no explica el déficit observado.

## Capacidad predictiva

Error absoluto de la ventaja de mantener frente a vender en USD. En las posiciones admitidas hay 1.481 estados de deterioro hasta la salida heredada, incluyendo su disparador. De ellos 1.285 son evaluables por todos los modelos en 70 operaciones, con peso unitario por operación. No son 1.285 operaciones independientes. H3 usó un especialista en 1.062 de esos estados. Error del puente 80,15, H1 81,08, H4 80,03, H1+H4 80,57, H2 80,82, H3 82,38, completa 82,34. El error no cubre estados posteriores a la salida heredada. El acierto de las tablas mide compras con beneficio neto positivo.

## Evidencia y límites

4.777 ventanas amplias, una rechazada sin resolución, 148 admitidas. El contraste económico primario es la máscara 15 frente a 16, 17 y 0. En pares.csv, lower es el límite inferior del diferencial estresado con banda simultánea sobre 56 contrastes mediante 30.000 remuestreos de meses por tramo. drop retira la jornada más favorable al diferencial estresado. En contrastes.csv ambos campos muestran el mínimo entre tramos. Frente a V27 H1 los límites son −79, −513 y −1.637 USD. No se corrige por haber reutilizado la historia entre versiones. H3 destaca tras conocer los resultados y permanece exploratoria.

Carteras simuladas dentro de LEAN sin órdenes nativas de QC ni ejecuciones de broker. Una unidad por pata, entrada al ask siguiente y salida al siguiente bid válido o desde +60. Un dólar por pata y sentido. Estrés duplica comisiones y descuenta media horquilla adicional en cada extremo. No se ha demostrado ejecución simultánea de patas ni liquidez intraminuto. Tres tramos con 10.000 USD iniciales cada uno. Los dólares se suman sin componer. DD es la peor caída de saldos cerrados dentro de un tramo. Efectivo al 0 %.

44 pruebas locales. La lectura verifica hashes, IDs, terminación y coincidencia por periodo de compras, ganadoras, neto, estrés, pérdida extrema, DD, prima, retrasos y cierres anticipados con V27. Para reproducir desde los agregados, ejecutar python -B analizar.py con HIST, ANT y DYN por separado, después python -B agregar.py y python -B informe.py. No relanzar lote.py para consultar. Máscaras binarias 1, 2, 4 y 8 para H1 a H4. Los modelos con prefijo Una intervienen una vez.

## Total y enlaces a cada backtest

"""
out=s+read(p/'tablas.md')
assert all(js(t+'.id.json')['backtestId'] in out for t in ['HIST','ANT','DYN'])
assert all((p/f).exists() for f in re.findall(r'\]\((?!https)([^)]+)\)',out))
(p/'INFORME.md').write_text(out,encoding='utf8')
print(len(out))

