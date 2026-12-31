from auditar import *
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])
sel0=['V2','V3-D','V5-B','A','B','C','D','ABCD','Reval','Credito','Debito']
order=sel0[:2]+tags[:16]+tags[18:]
s=results.set_index('modelo').loc[order].reset_index()
s['signo_%']=100*s.signo
ss=s[s.modelo.isin(sel0)]
i=iv.merge(dfdiff,how='left',on=['contraste','metrica'],suffixes=('','_d'))
m=ss.loc[ss.modelo=='ABCD'].iloc[0]
a0=pred.iloc[0]
cols=['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres']
set0=['ABCD vs V5-B','ABCD vs V3-D','ABCD vs V2','ABCD vs Cash','V5-B vs V3-D','A vs V5-B','B vs V5-B','C vs V5-B','D vs V5-B','B vs Reval','Credito vs Debito']+['Efecto '+l for l in 'ABCD']
out(ha[greeks+['costes','residuo','neto']].agg(['sum','mean']).reset_index(),'atribucion')
doc=f"""# Matrix Specialist V6 · NVDA
[Simulación LEAN](https://www.quantconnect.com/project/{rc['projectId']}/{rc['backtestId']}) · [Referencia V5](https://www.quantconnect.com/project/41907996/99ca074641b798d327bcc35c15f7f972) · [Protocolo congelado](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Segunda revisión](../REVISION.md) · [Fuentes](../FUENTES.md)

## Decisión
{read('JUEZ.md') if Path('JUEZ.md').is_file() else 'Pendiente'}

## Resultados en USD
21 carteras independientes de 10.000 USD. Simulación contable dentro de QC, sin órdenes nativas. Precios de minuto observados con tamaño, entrada a la punta contraria en t+1, cierre en t+60 o siguiente punta válida. Historial explorado de enero de 2022 al 28 de diciembre de 2026 tras dos años de entrenamiento inicial, reajustado trimestralmente. ABCD aporta {m.vsV5:+.2f} frente a V5-B, {m.vsV3:+.2f} frente a V3-D y {m.vsV2:+.2f} frente a V2. Efectivo al 0 %.

A filtra vega positiva por expansión probable. B veta si las griegas pronostican más del 50 % de probabilidad de perder. C compara cada dirección con vender un vertical protegido. D permite al especialista modificar su pronóstico según el régimen. Los controles Reval, Credito y Debito aíslan la regla de pérdida con valoración completa y la exposición equivalente de los verticales.

{table(s,['modelo','ops','neto','vsV5','peor','DD','win','estres','sinDia','sinTres'])}

DD máximo entre cierres y acierto económico (win) en %. Estrés duplica comisiones y fricciones frente al medio sobre las mismas operaciones. sinDia y sinTres quitan mejores jornadas propias. Consultar las diferencias para concentración relativa.

La [primera ejecución](https://www.quantconnect.com/project/41908772/26378d1651484aa1fc432c440d67ba9f) contenía un fallo en el orden de validación de los dos controles de verticales. Se corrigió la prioridad de la cartera de referencia y se repitió todo el backtest. La verificación exige igualdad de los otros 19 resultados, sus 60 meses, los pronósticos, los ajustes y la atribución de griegas entre corridas. Ver [incidencia y corrección](../REVISION.md).

## Predicción del activo a 60 minutos
Sobre {int(a0.n)} instantes idénticos, solo D cambia los pronósticos del activo. El signo distingue retorno positivo del resto. Error absoluto de magnitud en puntos básicos. Duración en minutos desde el primer cruce de 50 pb hasta que deja de sostenerse, cero si no cruza y truncada al final de la hora.

{table(pred,['signo','D_signo','Brier','D_Brier','MAE_pb','D_MAE_pb','MAE_min','D_MAE_min','Brier_cruce','D_Brier_cruce'],6)}

Los regímenes son simultáneos. Trimestres indica si al menos una máscara alcanzó el mínimo histórico de 100 en el ajuste, sin afirmar uso en cada predicción. Resultados es un indicador de noticias de 24 h con demora mínima de 15 minutos. Tendencia se refiere a rendimiento acumulado dentro de las últimas veinte sesiones, sin noches.

{table(reg,list(reg.columns))}

## A · Volatilidad
Se observó IV en {int(r[7])} de {int(r[6])} instantes iniciales y a ambos extremos en {int(n)}. Cambio de la media de call y put para el mismo strike inicial, normalizada por raíz de tiempo restante. Las cotizaciones ausentes pueden seleccionar contra movimientos extremos. A usa probabilidad de expansión superior a 0,50 si la vega convencional es positiva. En ausencia de estimación conserva la política previa.

{table(ivp,list(ivp.columns),5)}

Tasas en fracciones. Sensibilidad mide detección de expansiones y especificidad la de no expansiones. Brier menor es mejor. Para reglas binarias se usan 0 y 1, para A y Frecuencia se usan probabilidades. La referencia horaria se recalcula en los ocho trimestres anteriores.

{table(annual_iv_df,list(annual_iv_df.columns),5)}

## B · Griegas y veto por pérdidas
Brier de pérdida sobre {int(r[39])} cierres puntuales V5-B con revaloración completa {a0.Brier_full:.6f} y griegas {a0.Brier_G:.6f}. En {len(ha)} casos con IV final por pata, la atribución lineal y cuadrática acumulada de delta, gamma, theta y vega da {ha.delta.sum():+.2f}, {ha.gamma.sum():+.2f}, {ha.theta.sum():+.2f} y {ha.vega.sum():+.2f} USD, respectivamente. Costes {ha.costes.sum():.2f} USD. Residuo firmado {ha.residuo.sum():+.2f}, error absoluto medio {ha.residuo.abs().mean():.2f} USD. Neto atribuible a las operaciones cubiertas {ha.neto.sum():+.2f}. El residuo incluye aproximación local y el minuto entre decisión y compra. [Desglose por entrada](griegas.csv).

## C · Verticales frente a prima comprada
De {int(r[33])} candidatas direccionales de V5-B, {int(r[34])} tenían vertical de crédito cotizable, {int(r[35])} también su equivalente de débito y {int(U[19,4])} parejas se pudieron ejecutar junto a la compra original. En el universo tras el filtro de magnitud con compra cotizable se contaron {int(r[36])} orígenes direccionales, {int(r[37])} créditos valorables y {int(r[38])} con valor esperado positivo. Los controles mecánicos prescinden de ese último filtro. No se presume simultaneidad real de patas. Sin dividendos ni asignación anticipada modelados. Cada vertical reserva el riesgo contractual más comisiones de apertura y cierre hasta 1.000 USD. La salida se registra sin truncar incluso si cruza el ancho del spread.

{table(vehicles[vehicles.modelo.isin(['V5-B','C','ABCD','Credito','Debito']) & (vehicles.ops>0)],['modelo','vehiculo','ops','neto','estres'])}

## Comparaciones
{table(i[i.contraste.isin(set0)],cols)}

{table(i[i.contraste.isin(['A','B','D'])],cols[:5],6)}

Las mejoras predictivas positivas indican más acierto o menor error. Las económicas en USD. Efecto medio de cada factor sobre sus ocho pares. Cada mejor día excluido en los contrastes es el de mayor ventaja relativa. Bandas simultáneas aproximadas con máximo estandarizado del 95 % para {len(iv)} contrastes, 50.000 remuestreos de 60 meses emparejados. Sin corregir selección histórica de NVDA, versiones anteriores, dependencias entre meses ni sesgo de cobertura.

{table(ch[(ch.de=='V5-B')|(ch.factor=='control')],['de','hasta','adicionales','neto_extra','excluidas','neto_excluido','ganadoras_excluidas','perdedoras_excluidas','ganancia_sacrificada','perdida_evitada','sustituye','cambio_neto'])}

Las adicionales son instantes nuevos, las exclusiones muestran neto firmado omitido y las sustituciones cuentan instrumentos distintos en un mismo instante. [Todos los contrastes](cambios.csv).

## Costes y selección
{table(ss,['modelo','bruto','comision','spread','riesgo_medio','neto_riesgo','retrasos','sin_punta','capital','fuera','peor_x2'])}

Bruto al medio. 1 USD por contrato y lado. Riesgo contractual medio con comisiones y neto porcentual sobre suma de esos riesgos. Los límites de compra en las estrategias anteriores se comprueban contra prima y tarifa de entrada. Sin_punta incluye rechazos de entrada tras decidir. Fuera cuenta cierres de verticales fuera del intervalo contractual a las puntas observadas. Saldo mínimo entre carteras {float(rt['minCash']):.2f} USD.

{table(ss,['modelo','n_eval','signo_%','Brier','MAE_pb','MAE_min','EV_n','EV_media','real_media','error_EV'],4)}

Estos pronósticos están condicionados a la selección particular de cada política. EV_n mide cobertura de valoraciones económicas. Los controles mecánicos no necesitan estimar EV.

## Años
{table(annual[annual.modelo.isin(sel0[:8])],['year','modelo','ops','neto','estres'])}

## Integridad
180 comparaciones mensuales con los tres controles anteriores. [Conciliación](conciliacion.csv) · [Pronóstico](prediccion.csv) · [Resultados](comparacion.csv) · [Intervalos](intervalos.csv) · [Mensual](mensual.csv).
- Proyecto {rc['projectId']}, backtest {rc['backtestId']}, archivo {tag}.py con SHA-256 {rc['sha256']}.
- Protocolo {rc['protocol']}. Datos extraídos {sig}. Módulos en ../{tag}.id.json.
- Para reproducir los agregados, ejecutar python -B -X utf8 informe.py {tag} desde la carpeta del estudio. Reconstruir cada cartera requiere procesar de nuevo las cotizaciones en LEAN.
"""
(R/'INFORME.md').write_text(doc,encoding='utf8')

