# Auditoría independiente de Muse · 26 de diciembre de 2026

**[Leer el informe completo](AUDITORIA_MUSE.md)** · [Árbol examinado](https://github.com/cesarmanuel8102/AI_Vault/tree/f63d20f894fe06c2da4bdf785b79d422efbedf69/docs/desafio)

El veredicto fue **TODAVÍA NO**. Esta revisión corresponde al commit `f63d20f`. El [cierre posterior de Yoel](../REVISION_AUDITORIA_YOEL_AMPLIADO_2026-12-26.md) y el nuevo ensayo multifamilia quedan fuera del corte. La publicación conserva las conclusiones originales y adapta los enlaces, la guía local y el formato. El SHA-256 del informe original local es `15dbf29d04631a2ea2505d2c20b7ce398b97e64ec1df8db6d864f28a7f12ed03`.

## Evidencia disponible

- [Inventario del corte](inventario.csv) con 393 rutas, hashes y conteos. Se omiten los extractos de texto. [Listado de QuantConnect](qc.csv) con 113 entradas de 12 proyectos. Un listado por sí solo no acredita una ejecución válida.
- Matrix de 2024 · [corridas](matrix_corridas.csv), [episodios cerrados](matrix_fills.csv) y [diferencias por fecha](matrix_diferencias.csv). Los cortes mensuales y trimestrales cubren el mismo año. No se deben sumar. La columna de coste doble solo duplica comisiones.
- [ELON](elon_seis.csv) y [cobertura de VWAP](vwap_estado.csv). Las señales ausentes se conservan como desconocidas.
- [Pruebas aisladas](pruebas.txt), [cálculos del corte](resultados.txt) y [conciliación histórica de Yoel](validacion_yoel.txt).

## Comprobación pública

Desde esta carpeta, con Python 3.10 o superior, ejecutar `python -B verificar.py`. Solo requiere la biblioteca estándar. Comprueba el [manifiesto](SHA256.txt), la relación entre IDs y episodios, los importes de Matrix por bloque y la cobertura VWAP. Para comprobar los hashes se necesitan los bytes de Git sin conversión local de finales de línea.

El verificador opera sobre tablas derivadas. No reproduce los fills desde datos de mercado, el bootstrap de la estrategia ni las pruebas de Windows. Los scripts [auditar.py](auditar.py) y [conciliar.py](conciliar.py) documentan el análisis local. Solo deben ejecutarse en una copia de trabajo separada con el árbol del corte y los insumos originales, pues regeneran tablas. Se añadió una comprobación de insumos y se hizo relativa la carpeta opcional `vwap_local/`. Las respuestas originales de la API, las series de precios, los registros operativos y las órdenes detalladas permanecen fuera del repositorio.
