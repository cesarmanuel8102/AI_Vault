from auditar import *
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])

old2=oldr[oldr.modelo.isin(['V2','V3-D'])].copy()
old2['signo']*=100
base=results.set_index('modelo')
show=['V5-B','ABCD','A','B','C','D','AB','AC','AD','BC','BD','CD','ABC','ABD','ACD','BCD']
res=out(pd.concat([old2,base.loc[show].reset_index()],ignore_index=True)[['modelo','ops','win','signo','Brier','MAE_pb','neto','vsV5','vsV3','vsV2','peor','DD','estres','sinDia','sinTres']],'panel')
sel=['V5-B','A','B','C','D','ABCD']
i=iv.merge(dfdiff,on=['contraste','metrica'],suffixes=('','_d'),how='left')
s=base.loc['ABCD']
ctrl=['C','C_fijo','C_IV']+tags[16:20]
cases=['ABCD vs V5-B','ABCD vs Cash','V5-B vs Cash']+[x+' vs V5-B' for x in 'ABCD']+['Efecto '+x for x in 'ABCD']
cols=['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres']
bands=out(pd.crosstab(audit.banda,audit.estado).reset_index(),'bandas')
orig=js(prior/'V6R.id.json')
finger=js(prior/'V6R.qc.json')['runtimeStatistics']['predMS']
assert rt['predMS']==finger
V=X[:,:6].sum(axis=0)
comp=out(pd.DataFrame([dict(n=V[0],**dict(zip(keys,V[1:]/V[0]))) ]),'prediccion_global')
q=comp.iloc[0]
h=ch[ch.contraste=='ABCD vs V5-B'].iloc[0]
eligible=iv[(iv.metrica=='estres')&(iv.inf95>0)&(iv.contraste.str.endswith(' vs V5-B'))]
flag=eligible.contraste.tolist()
ov=tr[tr.modelo=='V5-B'].copy()
assert len(ov)==103 and (v0.acelera.isin([0,1])).all()
assert not tr[['mov_pb','alza']].isna().any().any()
assert (tr.salida>=60).all() and (tr.desembolso<=1000).all()
assert np.allclose(tr.neto,tr.bruto-tr.spread-tr.comision)
assert np.allclose(tr.estres,tr.neto-tr.spread-tr.comision)
inactive=len(signals)-len(v0)
missing=len(signals)-signals.mov_pb.count()
# Medidas descriptivas por clase y por vencimiento. No se usan para seleccionar.
groups=out(tr.groupby(['modelo','tipo']).agg(n=('neto','size'),acierto=('neto',lambda z:100*(z>0).mean()),neto=('neto','sum'),peor=('neto','min'),estres=('estres','sum')).reset_index(),'tipos')
pair=ch[ch.contraste.isin([x+' vs V5-B' for x in sel[1:]]+['C vs '+x for x in ctrl[1:]])]
freq=out(pd.crosstab(tr.modelo,tr.banda).reset_index(),'elecciones')
def ref(r):return f"https://www.quantconnect.com/project/{r['projectId']}/{r['backtestId']}"
foot=(Path('JUEZ.md').read_text(encoding='utf-8-sig') if Path('JUEZ.md').exists() else '')
opener=(Path('LECTURA.md').read_text(encoding='utf-8-sig') if Path('LECTURA.md').exists() else '')
report=f"""# NVDA · Matrix Specialist V7

**Contraste principal** · La combinación ABCD cerró {int(s.ops)} operaciones y produjo {s.neto:+,.2f} USD netos. La diferencia fue {s.vsV5:+,.2f} USD respecto de V5-B, {s.vsV3:+,.2f} USD frente a V3-D y {s.vsV2:+,.2f} USD frente a V2. Con efectivo sin remunerar el resultado fue cero.

{opener}

## Diseño y alcance

- [Backtest V7R en QC]({ref(rc)}) y [referencias V6R]({ref(orig)}). Ventana de medición de enero 2022 al 28 de diciembre de 2026. Ajustes móviles por trimestre con dos años previos. 60 meses, el último incompleto. Todas las ventanas fueron exploradas antes.
- [Protocolo](../PROTOCOLO.md) · [debate](../COMITE.md) · [revisión técnica](../REVISION.md) · [fuentes](../FUENTES.md) · [gráfico interactivo](NVDA_V7.html). Se conservó el pronóstico y se modificó cómo operarlo. Los controles V2 y V3-D proceden de V6R. Se conciliaron las 103 entradas de V5-B, costes, estrés y saldos mensuales, además de los errores de pronóstico mensuales y su huella {finger}.
- 10.000 USD independientes por cartera. Un contrato por pata y una estructura simultánea. Entrada limitada a 1.000 USD. Ask del minuto siguiente y bid a los 60 o 90 minutos desde la señal, 1 USD por lado y contrato. Las 22 carteras se simulan dentro de LEAN con cotizaciones de minuto y contabilidad propia. Cero órdenes nativas. El fill conjunto de las patas no está garantizado. Costes dobles mantienen las mismas entradas y salidas. DD indica el máximo retroceso porcentual entre cierres de operaciones. La pérdida intraposición puede superarlo.
- A elige el strike por convexidad y deterioro temporal, con valor esperado positivo. B exige aceleración previa. C compara vencimientos por valor esperado neto relativo al desembolso, con volatilidad constante. D difiere el cierre hasta +90 si a +59 hay ganancia y tres incrementos de cinco minutos cada vez mayores en la dirección favorable.

## Resultados económicos acumulados

Acierto de operaciones netas positivas en win. Signo del movimiento a 60 minutos sobre las seleccionadas en signo, incluidos strangles que pueden ganar en ambas direcciones. Ambas cifras y DD se expresan en porcentaje. Las columnas monetarias son USD.

{table(res,['modelo','ops','win','signo','neto','vsV5','peor','DD','estres','sinDia','sinTres'])}

## Predicción

Los {int(q.n)} pronósticos de todos los horarios dan {100*q.signo:.2f} % de acierto direccional, Brier {q.Brier:.5f}, error de magnitud {q.MAE_pb:.2f} pb y de tiempo {q.MAE_min:.2f} min. Las diferencias por selección se calculan con subconjuntos distintos. Un salto del acierto condicional no implica que haya mejorado el predictor. Cola mide desplazamientos de al menos 150 pb.

{table(pred,list(pred.columns))}

{table(iv[iv.contraste=='B confirma vs rechaza'],['metrica','cambio','inf95','sup95'],4)}

Signo y cola se expresan aquí como fracciones y magnitud en pb. La etiqueta confirma se refiere a la aceleración B.

## ¿Qué cambia al ejecutar?

{table(pair,['contraste','n_par','cambian','delta_par','extra','neto_extra','excluidas','neto_excluido','ganadoras_excluidas','perdida_evitada','ganancia_sacrificada'])}

Sobre entradas comunes, ABCD cambia {h.cambian} contratos y añade {h.delta_par:+.2f} USD. Los casos exclusivos de ABCD aportan {h.neto_extra:+.2f} y los exclusivos de V5-B valían {h.neto_excluido:+.2f}. Los resultados por par incorporan también diferencias de salida. [Desglose](cambios.csv).

{table(results[results.modelo.isin(sel)],['modelo','bruto','comision','spread','neto','prima_media','delta_abs','gamma','extension','demora'])}

Bruto al punto medio. Cada coste se resta una sola vez en base. La prima media incluye la comisión inicial. Delta en dólares y gamma por dólar al cuadrado, a la selección. [Detalle de extensiones](extensiones.csv). Las variantes comparten operaciones y sus resultados no deben sumarse.

## Vencimientos y controles

C_fijo aplica el mismo filtro de valoración al vencimiento de referencia. C_IV traslada la proyección de cambio de IV a los demás contratos. Los cuatro plazos mecánicos operan cuando tienen datos y presupuesto. Sus fechas y exposiciones pueden diferir. Para separar la cobertura de la elección, usar también los pares comunes de la tabla anterior.

{table(base.loc[ctrl].reset_index(),['modelo','ops','neto','vsV5','peor','DD','estres','win','prima_media','por_prima'])}

{table(bands,list(bands.columns))}
 
El diagnóstico por banda corresponde al contrato original en el minuto de decisión. El CSV de elegibilidad registra además exclusiones al entrar. Se identificaron {len(signals)} candidatos, {inactive} sin entrada en V5-B y {missing} sin etiqueta posterior. Una ausencia de contrato elegible es falta de cobertura.

{table(freq[freq.modelo.isin(sel+['C_IV','C_fijo'])],list(freq.columns))}

## Robustez e incertidumbre

Intervalos simultáneos aproximados del 95 % sobre {len(iv)} contrastes registrados, con el máximo desvío estandarizado de 50.000 remuestreos de los mismos bloques mensuales. Cada efecto promedia ocho diferencias de carteras. SinDia y sinTres quitan las mejores jornadas del diferencial. Las bandas cubren los contrastes de V7 y dejan fuera la selección histórica de versiones. No son probabilidades futuras.

{table(i[i.contraste.isin(cases)],cols)}

Comparaciones con límite inferior positivo sobre V5-B a doble coste entre las computadas arriba y en el anexo: {', '.join(flag) if flag else 'ninguna'}. Todo candidato requiere además el resto del criterio previo, incluido periodo inédito.

### Distribución por año

{table(annual[annual.modelo.isin(sel)].pivot(index='year',columns='modelo',values='neto').reset_index(),['year']+sel)}

## Juez tras la prueba

{foot}

## Trazabilidad

El primer envío de código con una biblioteca de compresión fue rechazado antes del backtest. La versión en texto [V7](https://www.quantconnect.com/project/41910335/006f27b6ad345754322581c25fa32351) se interrumpió en entrenamiento por un argumento ausente al calcular la etiqueta de 60 minutos. V7R pasa los datos del minuto y la hora en minutos al mismo método. Se mantuvieron protocolo, selección y módulos. Las cifras proceden exclusivamente del backtest final para V7 y de V6R para las dos referencias anteriores.

### Verificación adicional de contratos

QC devolvió 90 de 90 fragmentos de la traza principal y 33 de 42 de la auxiliar de strikes de V7R. Se conservaron los 26.400 caracteres completos del prefijo. [Prueba con historial abreviado](https://www.quantconnect.com/project/41910946/1d773a0952626f1888e28d8be17958b8) desde junio de 2024 para reproducir el segundo semestre de 2026. Las 19 decisiones de entrada coincidieron en contratos y flujos, pero la probabilidad de alza difirió hasta 0,084 puntos porcentuales. La causa exacta queda abierta. La deduplicación de titulares usa todo el historial observado y es sensible al inicio. Se excluyó esta prueba de la reconstrucción. 

[Repetición íntegra V7Full](https://www.quantconnect.com/project/41911133/7d36b3adf38f13f57739efd0d9b171e1) desde 2020 con la misma lógica e informes de salida reducidos al hash principal y a las alternativas. Se compararon el SHA-256 completo de los 71.558 caracteres principales, las 22 carteras, la huella de predicciones, la longitud auxiliar y el prefijo conservado. El archivo auxiliar de V7R se reconstruye exclusivamente con esta repetición. Validar con `conciliar.py` y `ranking.py`. Priorizar una fecha de arranque fija para la reproducibilidad.

- Hash SHA-256 de protocolo {rc['protocol']}
- Código V7R {rc['sha256']}
- Traza principal {sig}
- Traza adicional de strikes {'completa' if Path(tag+'.alt').exists() else 'incompleta'}. Los estados sin puntas o capital no incluyen valoraciones completas.
- Desde la carpeta superior, con Python, pandas y numpy, reproducir con `python -B -X utf8 informe.py {tag}` y `python -B -X utf8 grafico.py`. Requiere los archivos locales de referencia V6R. La auditoría genera las tablas usando las trazas descargadas.
- [Operaciones](operaciones.csv) · [conciliación](conciliacion.csv) · [señales](senales.csv) · [elegibilidad](elegibilidad.csv) · [contrastes completos](intervalos.csv) · [panel](panel.csv) · [por tipo](tipos.csv) · [meses](mensual.csv).
"""
(R/'INFORME.md').write_text(report,encoding='utf8')
print('INFORME',finger,len(report))

