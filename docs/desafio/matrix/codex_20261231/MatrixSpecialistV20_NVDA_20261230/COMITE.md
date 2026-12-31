**H1.** Desde +16 comparar con cinco minutos antes. Exigir caída simultánea de bid y mid agregados y movimiento adverso del spot para calls, inverso para puts. En strangles exigir reducción de distancia al centro de ambos strikes. Cotizaciones contemporáneas válidas por pata. Vender al bid siguiente, máximo +90.

**Objeción.** Bid y mid comparten información. Cinco minutos adversos pueden representar una pausa recuperable, como advierte V19.

H4 debe exigir dos avisos consecutivos del mismo detector para evitar persistencia artificial entre causas distintas.

Separar económicamente ventas anteriores y posteriores a +60. Comparar ambas entradas, frecuencia de mejoras y sacrificio de grandes ganadoras frente a +60.

**H2.** Desde +16, comparar dos tramos consecutivos de cinco minutos. Orientar retorno logarítmico del subyacente por lado en calls/puts y usar desplazamiento absoluto desde origen en strangles. Exigir expansión previa del subyacente y bid. Clasificar como continuación si ambos avanzan nuevamente, reversión si ambos retroceden y el subyacente devuelve íntegramente el avance previo, consolidación en los demás casos. Vender únicamente ante reversión, al siguiente bid válido.

**Objeción.** H2 puede resultar redundante con H1. Medir avisos exclusivos y efecto marginal sobre +60. H4 debe exigir dos avisos consecutivos del mismo detector para evitar confirmar mecanismos distintos. Separar pérdidas evitadas de ganancias sacrificadas.

**H3 · Divergencia económica.** Cada minuto desde +16 hasta +89, comparar con cinco minutos antes. Exigir avance favorable del subyacente, caída estricta del bid y del medio conjuntos, y horquilla absoluta conjunta no creciente. Orientar por call, put o aumento del desplazamiento absoluto desde t para strangle. Mismas patas, cotizaciones válidas simultáneas. Primera alerta ordena venta al minuto siguiente.

**Objeción.** Bid y medio no son confirmaciones independientes. La divergencia puede reflejar theta normal, especialmente cerca del vencimiento.

**Ajustes mínimos.** H4 exige dos avisos consecutivos de la unión, sin puentear datos ausentes. Sin alerta, +90. Comparar contra +60 y +90, separando protección anticipada de prolongación, costes y ganancias truncadas.

**H4 — Persistencia causal.** Evaluar cada minuto desde +15. H4 sola exige caída simultánea del bid y medio conjuntos respecto a cinco minutos antes, en dos observaciones consecutivas. Combinada, exigir dos avisos consecutivos de la unión H1/H2/H3 activada. Reiniciar contador ante dato incompleto o ausencia de aviso. Primera venta posible +17, al bid conjunto del minuto siguiente. Liquidación obligatoria +90. Sin reentrada.

**Objeción.** Dos ventanas móviles consecutivas comparten cuatro minutos de trayectoria. La persistencia no constituye confirmación independiente. Además, avisos de causas distintas pueden encadenarse.

**Control.** Registrar coincidencia de detector, retraso y ganancia sacrificada. Comparar ocho pares marginales y salidas fijas +60/+90. Exigir mejora estresada resistente al mejor día.

## Juez previo

**Fallo vinculante V20.** Apruebo 16 combinaciones, principal H1+H4, ambas compras independientes, sin calibración.

H1 y H3 según propuesta. Para todos los strangles utilizar distancia absoluta al punto medio de los strikes. H2 exige expansión previa conjunta, devolución íntegra del impulso del subyacente y caída del bid, sin exigir caída del medio.

H4 sola según propuesta. Combinada exige dos avisos consecutivos del mismo detector desde +15. Datos incompletos reinician persistencia. Primera decisión +16, venta +17, límite +90.

**Objeción.** Ventanas solapadas y cotizaciones correlacionadas pueden fabricar confirmación aparente.

**Falsación.** Exigir mejora estresada ajustada al 95 % frente a +60 y +90, resistente sin mejor jornada, sin agravar drawdown. Separar anticipaciones, extensiones y ganancias sacrificadas.
