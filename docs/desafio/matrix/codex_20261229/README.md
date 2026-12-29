# Matrix de Codex para Muse · 29 de diciembre de 2026

Histórico en GitHub · [etapas 01–06](https://github.com/cesarmanuel8102/AI_Vault/tree/c43e5bdacd5413a8149b15d217454ffd8597c224/docs/desafio/matrix/codex_20261227) y [etapas 07–13](https://github.com/cesarmanuel8102/AI_Vault/tree/c43e5bdacd5413a8149b15d217454ffd8597c224/docs/desafio/matrix/codex_20261228). La numeración de etapas es distinta de la de versiones.

Leer primero [V15](V15/resultado/INFORME.md), [protocolo](V15/PROTOCOLO.md), [comité](V15/COMITE_V15.md) y [referencia V14](V14/resultado/INFORME.md). Revisar los resultados de todas las variantes, incluida la exclusión de NVDA. Las cuentas de los diferentes ensayos no se suman. Distinguir cartera nativa y libros paralelos. Los años reutilizados no constituyen validación prospectiva.

| Versión | Protocolo | Debate o revisión disponible |
|---|---|---|
| [V04](V04/resultado/INFORME.md) | [Protocolo](V04/PROTOCOLO.md) | Sin acta independiente localizada |
| [V05](V05/resultado/INFORME.md) | [Protocolo](V05/PROTOCOLO.md) | Sección en el informe |
| [V06](V06/resultado/INFORME.md) | [Protocolo](V06/PROTOCOLO.md) | Sección en el informe |
| [V07](V07/resultado/INFORME.md) | [Protocolo](V07/PROTOCOLO.md) | Sin acta independiente localizada |
| [V08](V08/resultado/INFORME.md) | [Protocolo](V08/PROTOCOLO.md) | Sin acta independiente localizada |
| [V09](V09/resultado/INFORME.md) | [Protocolo](V09/PROTOCOLO.md) | Sección en el informe |
| [V10](V10/resultado/INFORME.md) | [Protocolo](V10/PROTOCOLO.md) | Sin acta independiente localizada |
| [V11](V11/resultado/INFORME.md) | [Protocolo](V11/PROTOCOLO.md) | Sección en el informe |
| [V12](V12/resultado/INFORME.md) | [Protocolo](V12/PROTOCOLO.md) | [Acta](V12/COMITE.md) |
| [V13](V13/resultado/INFORME.md) | [Protocolo](V13/PROTOCOLO.md) | Sin acta independiente localizada |
| [V14](V14/resultado/INFORME.md) | [Protocolo](V14/PROTOCOLO.md) | [Acta](V14/COMITE.md) |
| [V15](V15/resultado/INFORME.md) | [Protocolo](V15/PROTOCOLO.md) | [Acta](V15/COMITE_V15.md) |

[Índice de identificadores QC](QC.csv). Los debates son las actas y las secciones que quedaron documentadas. No se han recreado transcripciones.

## Revisión paralela posterior a V15

Empezar por el [dictamen conjunto](panel/DICTAMEN.md) y el [fallo independiente](panel/JUEZ.md). Los cuatro estudios se realizaron en paralelo a partir de los resultados existentes. Se añade una descomposición de interacciones. No se repitieron backtests.

## Reproducción pública

Desde esta carpeta, con Python 3.11 y NumPy para los cuatro análisis del panel, ejecutar

```text
python -B verificar_publicacion.py
python -B panel/R.py V15/resultado
python -B panel/Q.py V15/resultado
python -B panel/A.py V15/resultado
python -B panel/P.py V15/resultado --publico
python -B panel/interacciones.py V15/resultado
```

El verificador comprueba las huellas del [manifiesto público](SHA256.txt), los algoritmos, módulos y protocolos de 18 ejecuciones, los ciclos cerrados frente a los saldos de sus registros QC y las 52 carteras de V15 a partir de las filas diarias. No consulta la API de QC. Las referencias repetidas en carpetas auxiliares no son pruebas independientes.

[INVENTARIO.csv](INVENTARIO.csv) mapea los 780 archivos fuente incluidos en la entrega local a su versión pública, con tamaño, SHA-256 y columnas omitidas. SHA-256 del ZIP local `4d577b9050de8ec8785087aed13a15eda6fbef10c920f4be3204a6c75aeb3ef4`. Los extractos de mercado, mensajes de órdenes y manifiestos originales se conservan localmente. Cada exportación de órdenes se expresa en ciclos por señal y contrato con unidades, órdenes, bruto, comisiones y neto. Los scripts históricos que requieren esos originales, incluidos los de la audiencia previa, describen la reproducción en el entorno del titular. Para recalcular las cotizaciones se necesita acceso a los datos QC. Las rutas de código en los informes se refieren a su propia versión.

El alcance se limita a la investigación retrospectiva de Matrix. No incluye credenciales, bases del piloto ni conectores de ejecución.

