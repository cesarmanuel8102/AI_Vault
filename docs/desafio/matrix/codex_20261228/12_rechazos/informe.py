from cinta import *
def readt(k):return pd.read_csv(D/(k+'.csv'))
runs=readt('corridas').set_index('brazo')
t=readt('cuentas').set_index('brazo')
year=readt('anual')
diag=readt('diagnostico')
grp=readt('atribucion')
pairs=readt('comparacion_pareada')
pred=readt('calibracion')
ci=readt('intervalos_diagnostico')
cmp=readt('intervalos')
cmp0=readt('elecciones')
extra=readt('adicionales')
out=[]
def p(s):out.append(s+'\n')
def s(v,d=2):
    if pd.isna(v):return '—'
    if abs(v)<1e-7:return '0'
    return f'{v:+.{d}f}'.rstrip('0').rstrip('.').replace('.',',')
def pc(v):return str(round(100*v,1)).replace('.',',')+' %'
def table(h,rows):
    out.append('| '+' | '.join(h.split('/'))+' |')
    out.append('|'+'---|'*len(h.split('/')))
    for row in rows:out.append('| '+' | '.join(map(str,row))+' |')
    out.append('')
def link(k):
    r=runs.loc[k]
    return f'[{k}](https://www.quantconnect.com/project/{r.proyecto}/{r.backtest})'
p('# Matrix 0DTE · ¿Qué aporta la selección sobre los descartes?')
p('**Veredicto histórico.** Conservar el filtro de la referencia fue la mejor decisión de las comparadas. Las tres ampliaciones redujeron el beneficio. Los datos son insuficientes para atribuir una habilidad predictiva estable al modelo. En las 55 posiciones de referencia, una sola operación aporta 415 de los 470 USD. El intervalo del 95 % frente a efectivo abarca pérdidas y ganancias.')
p('Del 2 de enero de 2024 al 24 de diciembre de 2026. Todas las cuentas comienzan con 10.000 USD simulados, sin intereses, una compra diaria como máximo y un contrato entero. Cifras acumuladas en USD. La peor es la pérdida neta de una operación. Cada variante conserva las 55 compras y ventas originales al mismo precio y hora.')
p('## Resultados nativos de QuantConnect')
table('QC/Cierres/Añade/Neto añadido/Neto total/Peor añadida/Peor total/Estrés total/Saldo',[[link(k),a.n,a.altas,s(a.delta),s(a.neto),s(a.peor_extra),s(a.peor),s(a.estres),int(a.neto+10000)] for k,a in t.iterrows()]+[['Efectivo',0,0,0,0,'—','—',0,10000]])
p('AMP es la versión anterior. MEC ordena por impulso ajustado por coste. APR actualiza la predicción según errores pasados por símbolo y tipo de contrato, conserva la exigencia económica y ordena las que superan el veto por impulso ajustado por fricción. ORD ordena por expectativa en dólares, aunque sea negativa para todos. Son variantes separadas en las fechas donde AMP quedó libre a las 10:31 ET. En el estrés se cobra otro dólar y media horquilla adicional por ejecución. El neto ya incorpora cruce de puntas y un dólar por ejecución.')
p('### Cuánto se añade por año y cuánto depende de un activo')
table('Brazo/2024/2025/2026 parcial/Sin la mejor alta/Mejor ticker/Sin ese ticker/Estrés altas',[[k,*[s(z.delta)+' ('+str(z.altas)+')' for z in year[year.brazo==k].itertuples()],s(a.sin_mejor_alta),a.lider,s(a.sin_lider),s(a.estres_extra)] for k,a in t.iterrows() if k!='AMP'])
p('Valores incrementales, con recuentos entre paréntesis. Retirar un ticker a posteriori mide concentración. No se sustituyeron compras ni se entrenó de nuevo el modelo.')
p('### Dónde se pierde dinero en las operaciones añadidas')
table('Brazo/Grupo/N/A puntos medios/Cruce/Comisiones/Neto',[[r.brazo,{'todos':'Todos','A':'Acciones','F':'ETF'}[r.grupo],r.n,s(r.medio),s(-r.cruce),s(-r.comisiones),s(r.neto)] for r in grp.itertuples() if r.grupo in ('todos','A','F')])
p('## Auditoría de 2.217 candidatos')
p(f'El control {link("AUD")} replicó la referencia. El registro de investigación se truncó. La repetición técnica {link("REG")} generó estadísticas derivadas con la misma lógica. Los 2.217 casos son pares activo y sesión. Incluyen las tres propuestas que fallaron la segunda revisión. Los precios de entrada y salida se marcan al ask y al bid, respectivamente. Una alternativa sin precio queda sin resultado.')
table('Panel/Casos/Sesiones/Medibles/Faltantes/Neto medio/Peor',[[z.grupo,z.casos,z.sesiones,z.n,z.faltantes,s(z.media),s(z.peor)] for z in diag.itertuples()])
p('Las alternativas se solapan. La fila de las 10:31 es un recuento de la preselección. Su media solo incluye casos con resultado exportado y los ITM fallidos en la revalidación carecen de marca individual. La comparación de capacidad predictiva se restringe a la fila de las 10:32. La media ATM sin filtros se refiere al contrato más cercano al precio, incluso si excedía el límite de exposición o su horquilla era prohibitiva. Solo las carteras anteriores representan capital invertible bajo las reglas. Entre las alternativas físicamente posibles se utiliza ATM, o ITM si ATM no cumple a las 10:31 y el contrato de referencia supera el control original. No se sustituye al ganador del ranking cuando falla a las 10:32.')
table('Primer motivo de exclusión previo/Casos ATM medibles/Media neta/Peor',[[r.motivo,r.n,s(r.media),s(r.peor)] for r in readt('atm_motivo').itertuples()])
p('model indica falta de proyección positiva, abs y rel son límites de horquilla, atm es precio o disponibilidad del ATM de referencia, cost es margen insuficiente y pass identifica los tres finalistas rechazados a las 10:32. El motivo corresponde al candidato, cuyo desenlace ATM puede diferir del ITM.')
p('## Prueba de generalización')
table('Comparación por sesión/N/MEC/ORD/Diferencia ORD menos MEC',[[a.tipo,a.n,s(a.mec),s(a.ord),s(a.ventaja)] for a in pairs.itertuples()])
ext=cmp0.loc[cmp0.ventaja_orden.abs().idxmax()]
p(f'El {ext.dia} MEC eligió {ext.MEC_candidato} ({s(ext.MEC)}) y ORD eligió {ext.ORD_candidato} ({s(ext.ORD)}). La diferencia total de {s(cmp0.ventaja_orden.sum())} cambia a {s(cmp0.ventaja_orden.sum()-ext.ventaja_orden)} al retirar esa fecha. Es un diagnóstico posterior de sensibilidad.')
table('Concordancia ponderada por sesión/Año/N días/Pares/Matrix/Impulso/Ajustada',[['Por año',r.dia,r.sesiones,r.pares,pc(r.matrix),pc(r.mecanico),pc(r.ajustada)] for r in readt('orden_anual').itertuples()])
table('Medida global/Observaciones/Media/Inferior 95 %/Superior 95 %',[[r.medida,r.n,pc(r.media),pc(r.inf),pc(r.sup)] for r in ci.itertuples() if 'orden' in r.medida])
p('La concordancia mide con qué frecuencia la opción mejor puntuada de cada par terminó mejor que la otra, entre alternativas con revalidación superada y desenlace medible. Se excluyen empates de resultado y se promedia por día. Es un diagnóstico posterior. La selección de cartera se hizo antes de la revalidación.')
table('Panel de pronóstico/N/Real medio/Predicción/MAE original/MAE ajustado/MAE cero',[[r.segmento,r.n,s(r.media),s(r.pred),s(r.mae),s(r.mae_apr),s(r.mae_cero)] for r in pred.itertuples()])
p('MAE es el error absoluto medio en dólares por opción. El ajuste utiliza errores de trimestres anteriores del mismo símbolo y familia, con contracción de peso 20 hacia la previsión base. Se usan también alternativas no compradas. El valor cero sirve como referencia de error, independientemente de la cuenta en efectivo.')
sin=extra[extra.brazo=='SIN'].iloc[0]
p(f'El veto original reconstruido sobre los mismos representantes (SIN) habría añadido {sin.n} compras y {s(sin.neto)} USD. APR cambia ese resultado en {s(t.loc["APR","delta"]-sin.neto)} USD. SIN se calculó desde los casos derivados y no tiene un backtest propio.')
p('### Capacidad de distinguir una ganadora')
eligible=readt('revalidaciones')
def binary(name,y):
    z=eligible.neto.to_numpy()
    return dict(metodo=name,n=len(z),positivas=int((y>0).sum()),aciertos=int((y*z>0).sum()),ganadoras_detectadas=int(((y>0)&(z>0)).sum()),perdedoras_detectadas=int(((y<0)&(z<0)).sum()),acierto=float((y*z>0).mean()))
conf=pd.DataFrame([binary('Matrix',eligible.pred.to_numpy()),binary('Con ajuste',eligible.ajustada.to_numpy()),binary('Siempre pérdida',-np.ones(len(eligible)))])
save(conf,'clasificacion')
table('Método/Pronósticos positivos/Ganadoras detectadas/Perdedoras detectadas/Acierto',[[r.metodo,r.positivas,r.ganadoras_detectadas,r.perdedoras_detectadas,pc(r.acierto)] for r in conf.itertuples()])
p('De las 582 alternativas con condiciones físicas suficientes, 219 acabaron en positivo. Matrix proyectó una pérdida media de 33,96 USD frente a una pérdida observada de 5,18. El sesgo pesimista no implica que comprar las rechazadas genere beneficios. Las 582 alternativas suman +412 USD teóricos entre puntos medios, −2.262 USD por cruzar las puntas y −1.164 USD por comisiones. La pérdida agregada de 3.014 USD es un diagnóstico de contratos que se superponen, sin equivalencia con un saldo realizable.')
dif=cmp0[cmp0.distinto&cmp0.ambos].ventaja_orden
p(f'Entre las {len(dif)} fechas con ambas compras y elecciones diferentes, Matrix ganó la comparación {int((dif>0).sum())} veces. La ventaja media de esas fechas fue {s(dif[dif>0].mean())} USD y la desventaja en las otras {s(dif[dif<0].mean())}. El acierto de ordenación no mide el tamaño de la pérdida relativa. Las dos selecciones pueden perder en una misma fecha.')
p('La concordancia de Matrix supera en 6,9 puntos porcentuales a la mecánica en esta muestra, con intervalo de −1,3 a +15,3 puntos. El año 2025 explica buena parte de la diferencia. NVDA y TSLA concentran 377 de los 582 casos. No se ha probado que la comparación se traslade a otros activos.')
p('### Siguiente prueba propuesta, sin ejecutar')
p('Mantener un control en efectivo y la referencia congelada. Predecir el valor esperado por separado con la probabilidad de ganar, el tamaño de las ganancias y el de las pérdidas, usando cambios del punto medio para la parte bruta y restando una sola vez costes estimados antes de comprar. Aprender por grupos de liquidez y volatilidad con contracción hacia la muestra completa, dejando fuera un símbolo o grupo completo al evaluar. Contrastar con el selector simple y contra el veto original en meses futuros sin cambiar de umbral. Abandonar la variante si no mejora el neto de la referencia bajo estrés o si depende de un activo. Ajustar al historial conocido solo aporta evidencia exploratoria.')


p('## Incertidumbre y verificación')
table('Método/Respecto a/Diferencia/Inferior 95 %/Superior 95 %',[[r.brazo,r.referencia,s(r.delta),s(r.inf),s(r.sup)] for r in cmp.itertuples()])
p('Intervalos descriptivos por 10.000 remuestreos de los mismos 36 meses para cada alternativa, incluidos meses sin compras y diciembre parcial. Las fechas ya se habían explorado. No hay confirmación prospectiva, calibración de probabilidad futura ni corrección por todas las hipótesis históricas. Los resultados dependen de barras de minuto, comisiones fijas y fills simulados a las puntas de la barra. No acreditan ejecución real en el broker.')
p('Los resultados nativos se conciliaron por orden, comisiones y saldo. Se cotejaron las elecciones de 749 sesiones de cada selector con la repetición técnica y cada resultado comprado contra su operación. QC omitió los hashes largos originales de las cintas, por lo que no pudo confirmarse su identidad byte a byte. QC omitió también el hash de REG. Dos lecturas con distinta paginación coincidieron en los 91 fragmentos y 72.433 caracteres. Se conserva su hash calculado localmente. Más detalles en README.md y en corridas.csv.')
p('Protocolo SHA-256 '+sha('PROTOCOLO.md')+'.')
(D/'INFORME.md').write_text('\n'.join(out)+'\n',encoding='utf8')

