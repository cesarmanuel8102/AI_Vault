from auditar import *
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])

def selected(d,keys):
    return d[d.modelo.isin(keys)]
keys=['V5-B','Amplio','V8','V9-AB','V9-ABCD','F-ABCD','U-ABCD']
focus=['V5-B','Amplio']+[x+'-'+k for x in 'FU' for k in ['A','B','C','D','ABCD']]
contrasts=['F-ABCD vs V5-B','F-ABCD vs V9-ABCD','U-ABCD vs Amplio','U-ABCD vs V9-ABCD','U-ABCD vs V5-B','V5-B vs Cash']
intervals=iv.merge(dfdiff,on=['contraste','metrica'],how='left')
econ=intervals[intervals.contraste.isin(contrasts)]
marg=intervals[intervals.contraste.str.contains(' efecto ')]
piv=intervals[~intervals.metrica.isin(['neto','estres'])]
checks=[]
for idx in range(32):
    if idx%16==0:continue
    row=results.iloc[idx]
    for base in sorted(set([16,16*(idx//16)])):
        b=results.iloc[base];k=row.modelo+' vs '+b.modelo
        r=intervals[(intervals.contraste==k)&(intervals.metrica=='estres')].iloc[0]
        passes=r.inf95>0 and r.sinDia>0 and row.DD<=b.DD+1e-8 and row.peor>=b.peor
        checks.append(dict(modelo=row.modelo,base=b.modelo,delta_x2=r.cambio,inferior=r.inf95,sinDia=r.sinDia,delta_DD=row.DD-b.DD,delta_peor=row.peor-b.peor,cumple=passes))
gate=out(checks,'puerta')
print('Gate',gate.groupby('modelo').cumple.all().loc[lambda x:x].index.tolist())
errors=[];loss_cases=[]
for j in [16,31,0,15]:
    u=arms[j]
    for bucket,vv in [('Total',u),('Sin los cuatro',u[u.cobertura!=15]),('Cuatro disponibles',u[u.cobertura==15])]:
        if not len(vv):continue
        gap=(vv.ask-vv.origen)
        rest=vv.neto-vv.EV+gap
        assert np.isclose(vv.EV.sum()-gap.sum()+rest.sum(),vv.neto.sum())
        errors.append(dict(modelo=names[j],fase=bucket,n=len(vv),previsto=vv.EV.sum(),cambio_entrada=-gap.sum(),error_salida=rest.sum(),neto=vv.neto.sum(),mediana_error_salida=rest.median(),positivo=int((vv.neto>0).sum()),cola=int(vv.cola.sum())))
decomp=out(errors,'descomposicion')
out(tape.loc[tape.cola==1].reset_index(),'perdidas_mitad')
cross=out(tape[tape.veto==0].assign(completa=lambda u:u.cobertura==15,ops=1).groupby(['V5','completa'],as_index=False)[['ops','neto','estres']].sum(),'origen_cobertura')
ref9=js(prev/'V9.id.json')
note=lambda name:read(name+'.md') if Path(name+'.md').exists() else ''
doc=f"""# NVDA · Matrix Specialist V10

30 de diciembre de 2026 · Backtest de opciones sobre NVDA · Enero de 2022 a 28 de diciembre de 2026 · USD por cartera de 10.000. Efectivo sin remuneración, neto cero.

{note('LECTURA')}

## Comparación principal

{table(selected(results,keys),['modelo','ops','neto','vsV5','vsV9','peor','DD','win','estres','sinDia','sinTres'])}

F aplica los vetos a V5-B. U los aplica a las oportunidades de V5-B y del modelo de magnitud media, sin duplicar. Un solo veto excluye la operación. Si un filtro carece de historia, deja pasar la decisión previa. DD es el drawdown porcentual entre cierres, win el porcentaje de operaciones con neto positivo, vsV9 el cambio frente a V9-ABCD. Las columnas finales excluyen el mejor día y los tres mejores días de cada cartera. El estrés duplica comisión y distancia al precio medio sobre las mismas operaciones.

[Gráfico interactivo](NVDA_V10.html) · [Comparación](comparacion.csv) · [Operaciones](operaciones.csv) · [Meses](mensual.csv) · [Años](anual.csv) · [Tipos](tipos.csv)

## Debate y dictamen

{note('JUEZ')}

[Debate previo](../COMITE.md) · [Protocolo congelado](../PROTOCOLO.md) · [Revisión de implementación](../REVISION.md) · [Fuentes y límites](../FUENTES.md)

## Qué gana y qué pierde cada veto

A exige crecimiento logarítmico esperado positivo. B descarta si el modelo directo de la prima de salida estima neto negativo. C descarta si la probabilidad estimada de perder al menos la mitad del desembolso alcanza 25 %. D descarta si los 30 vecinos históricos de la misma estructura tuvieron neto medio negativo.

{table(selected(attr,focus),['modelo','ops','rechaza','ganadoras','perdedoras','sacrifica','evita','delta','delta_x2','colas'])}

Ganadoras y perdedoras cuentan operaciones excluidas. El cambio neto es pérdida evitada menos ganancia sacrificada. Las operaciones en cero aportan cero. [Atribución completa](atribucion.csv)

### Cobertura y aprendizaje

{table(cover,['base','factor','cubiertos','vetados','pnl_vetado','pnl_aceptado','pnl_sin_cobertura','cola_real','detecta','precision','sensibilidad'])}

Precisión es el porcentaje de vetos que efectivamente habrían perdido al menos media inversión. Sensibilidad es la proporción de esas pérdidas detectadas. Solo se usan casos cubiertos. [Cobertura](cobertura.csv) · [Entrenamiento trimestral](entrenamiento.csv)

{table(selected(sub,keys),['modelo','grupo','ops','neto','estres','peor','ganadoras'])}

Los grupos se solapan salvo originales y adicionales. [Subgrupos](subgrupos.csv)

### Cruce de origen y disponibilidad para U-ABCD

{table(cross,['V5','completa','ops','neto','estres'])}

V5 igual a uno identifica las entradas de V5-B. [Desglose](origen_cobertura.csv)

## Capacidad predictiva

La predicción del movimiento permanece fija. Se evalúan la economía de la opción y la clasificación del riesgo. MAE es error absoluto medio en USD frente a la valoración original. Brier mide error cuadrático de probabilidad, con la frecuencia del entrenamiento de C como referencia de cola. Para A se reporta Brier de ganancia sin referencia adicional. Importes menores son mejores. Se excluyen cierres fuera de los 60 minutos y se compara con los mismos casos.

{table(pred,['base','factor','metrica','n','error','control','cambio'],5)}

{table(piv,['contraste','metrica','cambio','inf95','sup95'],5)}

{table(pay,['base','n','p_est','p_real','g_est','g_real','l_est','l_real','EV','neto','penalizacion'])}

p representa acierto en porcentaje, g y l las ganancias y pérdidas medias condicionadas. EV y neto son medias por operación. La penalización es la diferencia entre EV y valor logarítmico en USD. [Errores](prediccion.csv) · [Asimetría](asimetria.csv)

### Dónde difieren previsión y resultado

{table(decomp,['modelo','fase','n','previsto','cambio_entrada','error_salida','neto','positivo','cola'])}

El neto es la suma de la valoración previa de V5, el efecto del cambio del ask entre la señal y el minuto de entrada y la diferencia entre el bid realizado y el implícito en esa valoración. Esta última incluye evolución del subyacente y de la volatilidad, error del modelo y horquilla de salida. El ajuste contable no identifica por separado sus causas. La fase sin los cuatro comprende cualquier operación con al menos un filtro sin datos. [Descomposición](descomposicion.csv) · [Pérdidas de al menos media inversión](perdidas_mitad.csv)

## Incertidumbre y decisión

{table(econ,['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres','meses_gana','meses_pierde'])}

Los días excluidos aquí son los mejores del diferencial. Cada efecto de filtro promedia los ocho pares de carteras que solo difieren en ese filtro.

{table(marg,['contraste','metrica','cambio','inf95','sup95','sinDia'])}

50.000 remuestreos de meses completos como bloques con diciembre de 2026 parcial, 60 posiciones por muestra. Misma selección en cada contraste. Intervalos simultáneos aproximados al 95 % sobre {len(iv)} contrastes, valor crítico {crit:.3f}. No corrigen la búsqueda entre versiones previas ni preservan dependencia entre meses sucesivos. Se exigen mejora bajo estrés con límite inferior positivo, persistencia sin mejor día y riesgo no agravado frente a base propia y V5-B. Pasan {int(gate.groupby('modelo').cumple.all().sum())} de 30 variantes. Ningún resultado retrospectivo demuestra rentabilidad futura.

[Puerta económica](puerta.csv) · [Intervalos](intervalos.csv) · [Diferencias](diferencias.csv)

## Todas las carteras

{table(results,['modelo','ops','neto','vsV5','vsV9','peor','DD','win','estres','retrasos'])}

## Ejecución y trazabilidad

[QuantConnect V10](https://www.quantconnect.com/project/{rid['projectId']}/{rid['backtestId']}) · [Control V9](https://www.quantconnect.com/project/{ref9['projectId']}/{ref9['backtestId']})

LEAN calcula las 32 cuentas en paralelo mediante contabilidad interna. La estadística nativa registra cero órdenes. Se simula una posición simultánea, un contrato por pata, compra al ask un minuto después de la señal y salida al bid a los 60 minutos desde la señal o primera punta admisible posterior. Máximo de 1.000 USD con comisión al comprar. Comisión de 1 USD por contrato y lado. No se verifica prioridad de ejecución ni impacto real. Las referencias V9 se cotejan con su cinta original y V8 procede del archivo de V9.

De {counts['origin']} observaciones, {len(records)} candidatas llegaron a la unión, {len(failures)} no entraron y {len(tape)} quedaron ejecutadas en la simulación amplia. {int((tape.salida>60).sum())} cierres demorados. Se verifican caja, ausencia de solapamiento, desembolso, cierre y correspondencia operación a operación. [Embudo](embudo.csv) · [Omisiones](no_ejecutadas.csv) · [Cinta](cinta.csv) · [Conciliación](conciliacion.csv)

- Protocolo SHA256 `{rid['protocol']}`
- Algoritmo SHA256 `{rid['sha256']}`
- Datos SHA256 `{sig}`
- Firma de predicciones compartida con V9 `{rt['predMS']}`

Para reconstruir localmente con el archivo hermano de V9 disponible, ejecutar desde la carpeta de V10 `python -B -X utf8 informe.py V10`, `python -B grafico.py`, `node verificar.js` y `python -B verificar.py`. La reconstrucción no lanza otro backtest.
"""
(R/'INFORME.md').write_text(doc,encoding='utf8')

