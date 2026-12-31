from auditar import *
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])
sel0=['V2','V3-D','A','B','C','D','ABCD','V4-A','U','AB']
order=sel0[:2]+tags[1:16]+sel0[7:9]
s=results.set_index('modelo').loc[order].reset_index()
s['signo_%']=100*s.signo
ss=s[s.modelo.isin(sel0)]
i=iv.merge(dfdiff,how='left',on=['contraste','metrica'],suffixes=('','_d'))
m=ss.loc[ss.modelo=='ABCD'].iloc[0]
r=pred.iloc[0]
cols=['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres']
set0=['ABCD vs V3-D','ABCD vs V2','ABCD vs Cash','V3-D vs V2','A vs V3-D','B vs V3-D','C vs V3-D','D vs V3-D','D vs V4-A','B vs U','AB vs A']+['Efecto '+l for l in 'ABCD']
hr=h[h.rescate]
hx=lost[~lost.rescate]
doc=f"""# Matrix Specialist V5 · NVDA
[Backtest en LEAN](https://www.quantconnect.com/project/{rc['projectId']}/{rc['backtestId']}) · [Referencia V4](https://www.quantconnect.com/project/41907128/f8efe259758506f1fd152b80021907cb) · [Protocolo](../PROTOCOLO.md) · [Comité](../COMITE.md) · [Revisión](../REVISION.md) · [Fuentes](../FUENTES.md)

## Decisión
{read('JUEZ.md') if Path('JUEZ.md').is_file() else 'Pendiente'}

## Resultados en USD
Capital independiente de 10.000 USD. Evaluación sobre histórico ya explorado desde enero de 2022 al 28 de diciembre de 2026, con entrenamiento inicial 2020–2021. Simulación contable de diecinueve carteras dentro de un backtest de LEAN. Cero órdenes nativas. Los resultados corresponden a puntas históricas de minuto con tamaño, sin ejecución real ni garantía de simultaneidad.

ABCD cambia el neto en {m.vsV3:+.2f} USD frente a V3-D, {m.vsV2:+.2f} USD frente a V2 y {m.neto:+.2f} USD frente al efectivo sin intereses. A sustituye la regla de magnitud por beneficio esperado positivo. B exige ganancia esperada con volatilidad implícita variable. C elige instrumento por ganancia esperada sobre pérdida media en el peor 5 % de escenarios. D contrasta strangles descartados por V4-A contra una segunda valoración histórica estresada. V2 incluye H1+H2+H3. V3-D añade strangles. U reproduce B con IV constante.

{table(s,['modelo','ops','neto','vsV3','vsV2','peor','DD','win','estres','sinDia','sinTres'])}

DD entre cierres y porcentaje de operaciones rentables (win) en %. Peor pérdida individual neta. Estrés duplica tarifa y fricción manteniendo las operaciones fijas. sinDia y sinTres excluyen las mejores jornadas de cada cartera.

## Capacidad predictiva
El mismo pronóstico base en {int(r.n)} instantes produce {100*r.signo:.3f} % de acierto de dirección y Brier {r.Brier:.6f}. El error absoluto medio de magnitud terminal es {r.MAE_pb:.3f} pb, el de duración {r.MAE_min:.3f} minutos. La duración mide el tiempo sostenido desde el primer cruce de 50 pb, cero sin cruce y truncado al final de la hora. Cambiar el instrumento o el filtro no modifica estas predicciones. El signo condicionado a las operaciones elegidas aparece más abajo.

Volatilidad implícita disponible en {int(r.iv_t)} de {int(r.origen)} orígenes. A ambos extremos de la hora se obtiene en {int(r.iv_pares)}. MAE de logaritmo del ratio con persistencia {r.MAE_const:.6f}, con B {r.MAE_IV:.6f}. Acierto de aumento frente a no aumento {100*r.signo_IV:.2f} %. Se estima la IV media call/put para el strike ATM original y mismo vencimiento, con tiempo de mercado restante. La pérdida de cobertura puede seleccionar escenarios de menor movimiento. Se extrapola el ratio a todas las patas.

En {int(r.pares_pnl)} operaciones V3-D comparables, el error absoluto medio del resultado previsto pasa de {r.error_usd_const:.2f} USD a {r.error_usd_IV:.2f} USD. Incluye persistencia de respaldo si falta la medición inicial. Las dos diferencias de error se definen como valor previo menos valor nuevo.

{table(i[i.contraste=='Ratio vs constante'],cols[:5],6)}

{table(ss,['modelo','n_eval','signo_%','Brier','MAE_pb','MAE_min','EV_n','EV_media','real_media','error_EV'],4)}

Los errores del subyacente se condicionan a entradas con etiqueta válida. EV_n cuenta entradas valorables y permite contrastar la expectativa media por operación en USD con la media observada sobre esas mismas operaciones. Un acierto de signo alcista o bajista no equivale a beneficio, en especial para estructuras de dos patas.

## Las 21 exclusiones
De 41 strangles de V3-D, 20 sobrevivían al filtro V4-A. Los otros 21 sumaron +1.319 USD. D recupera {len(hr)} de esos 21 por {hr.neto.sum():+.2f} USD ({hr.estres.sum():+.2f} con doble coste), con {(hr.neto>0).sum()} positivas y {(hr.neto<0).sum()} negativas. Los restantes {len(hx)} sumaron {hx.neto.sum():+.2f} USD. Distribución empírica del retorno firmado por horario de los ocho trimestres anteriores. Cada trimestre se actualiza sin condicionar a las 21 etiquetas conocidas. [Desglose con fechas, strikes y valoraciones](strangles.csv).

{table(lost,['fecha','minuto','call','put','empirico_x2','rescate','neto','estres'])}

## Atribución y riesgo
{table(i[i.contraste.isin(set0)],cols)}

Cada efecto promedia ocho comparaciones con y sin el factor, al mantener los otros tres fijos. Los intervalos ajustados al 95 % usan 50.000 remuestreos comunes de meses y el máximo estandarizado de {len(iv)} contrastes. La fila sinDia en las diferencias elimina la mejor jornada diferencial. La selección previa de NVDA y de versiones queda fuera del ajuste. Meses adyacentes y regímenes pueden depender entre sí. Ningún resultado es validación prospectiva.

{table(ch[(ch.de=='V3-D')|(ch.factor=='control')],list(ch.columns))}

Las adicionales son horarios sin entrada en el control. Las excluidas muestran el resultado firmado que sí obtuvo el control. Las sustituciones reflejan el cambio neto en el mismo instante con instrumento distinto. [Comparaciones completas](cambios.csv).

{table(ss,['modelo','bruto','comision','spread','prima_media','neto_prima','retrasos','bloqueos','sin_punta','capital','peor_x2'])}

Bruto al medio. Desembolso medio con comisión inicial incluye el importe de acciones. neto_prima es porcentaje sobre desembolso acumulado, sin ajustar por duración. Los contadores de orden solo incluyen señales que superaron los filtros previos. Diferencial máximo de entrada del 10 % del medio por pata. Compra al ask y venta al bid en t+1. Salida inversa en t+60 o primera punta válida posterior. Un contrato por pata, tope de 1.000 USD. Saldo mínimo realizado entre las carteras {float(rt['minCash']):.2f} USD.

{table(vehicles[vehicles.modelo.isin(['V3-D','C','ABCD'])],['modelo','vehiculo','ops','neto','estres'])}

## Años
{table(annual[annual.modelo.isin(sel0[:7])],['year','modelo','ops','neto','estres'])}

## Verificación
Se cotejaron 180 filas mensuales de V2, V3-D y V4-A con V4 para actividad, neto, estrés y errores. [Conciliación](conciliacion.csv) · [Pronóstico](prediccion.csv) · [Resultados](comparacion.csv) · [Intervalos](intervalos.csv) · [Mensual](mensual.csv).
- Proyecto {rc['projectId']}, backtest {rc['backtestId']}, archivo {tag}.py con SHA-256 {rc['sha256']}.
- Protocolo {rc['protocol']}. Datos extraídos {sig}. Módulos en ../{tag}.id.json.
- Para reproducir cálculos desde los agregados descargados, ejecutar python -B -X utf8 informe.py {tag} en la carpeta del estudio. La reconstrucción de todas las órdenes hipotéticas requiere reprocesar cotizaciones en LEAN.
"""
(R/'INFORME.md').write_text(doc,encoding='utf8')

