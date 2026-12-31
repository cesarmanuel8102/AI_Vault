from auditar import *
def table(df,columns,digits=2):
    def fmt(v):
        if isinstance(v,(float,np.floating)):return str('—' if not np.isfinite(v) else f'{v:.{digits}f}')
        return str(v)
    return '\n'.join([' | '.join(columns),' | '.join(['---']*len(columns))]+[' | '.join(map(fmt,v)) for v in df[columns].itertuples(index=False,name=None)])

focus=['V5-B','V10-C']+[p+'-'+s for p in ['F','T'] for s in ['A','B','C','D','ABCD']]
mainkeys=['V5-B','F-ABCD','V10-C','T-ABCD']
def selected(d,keys):
    return d[d.modelo.isin(keys)]
def section():
    title='2022–28 de diciembre de 2026' if main else '2019–2021'
    interval=intervals[intervals.contraste.isin(['F-ABCD vs V5-B','F-ABCD vs V10-C','T-ABCD vs V10-C','T-ABCD vs V5-B','F-ABCD vs Cash','T-ABCD vs Cash'])]
    marg=intervals[intervals.contraste.str.contains(' efecto ')]
    scores=intervals[intervals.metrica=='Brier']
    annual=pd.read_csv(R/'anual.csv')
    yr=selected(annual,mainkeys).pivot(index='year',columns='modelo',values='neto').reset_index()
    yr['delta_F']=yr['F-ABCD']-yr['V5-B']
    yr['delta_T']=yr['T-ABCD']-yr['V10-C']
    out(yr,'comparacion_anual')
    rejects=[]
    for base in (0,16):
        a=arms[base]
        for j in range(base+1,base+16):
            rejects.append(a[~a.index.isin(arms[j].index)].assign(modelo=names[j]).reset_index())
    rejects=out(pd.concat(rejects),'rechazadas')
    detailed=rejects[rejects.modelo.isin(mainkeys)]
    delays=int((tape.salida>60).sum())
    doc=f"""## {title}

[Gráfico interactivo]({tag}/NVDA_V13.html) · [QC](https://www.quantconnect.com/project/{rid['projectId']}/{rid['backtestId']}) · [Comparación]({tag}/comparacion.csv) · [Operaciones]({tag}/operaciones.csv)

{table(selected(results,focus),['modelo','ops','ganadoras','win','neto','vsV5','vsV10','peor','DD','estres','dobles'])}

### Origen del cambio frente a la base respectiva

{table(selected(attr,focus),['modelo','cubiertas','descarta','ganadoras_excluidas','perdedoras_excluidas','evita','sacrifica','delta','delta_x2','excluye_dobles'])}

El neto incremental es la pérdida evitada menos la ganancia sacrificada. Los descartes tienen rendimiento real simulado cero. Los resultados contrafactuales de entrar se guardan por separado. [Atribución]({tag}/atribucion.csv) · [Rechazadas]({tag}/rechazadas.csv) · [Rescates]({tag}/rescates.csv)

{table(selected(stages[stages.fase.isin(['Cuatro disponibles','Sin los cuatro'])],mainkeys),['modelo','fase','n','ops','neto','delta','estres','peor'])}

[Arranque y cobertura]({tag}/etapas.csv) · [Entrenamiento por trimestre]({tag}/entrenamiento.csv)

### ¿Se identifica un momento favorable?

{table(pred,['base','factor','n','pronosticos','etiquetas','pares','alertas','aciertos','positivos','frecuencia','precision','sensibilidad'])}

{table(pred,['base','factor','brier','referencia','delta'],5)}

Brier menor es mejor. La referencia de cada modelo es la frecuencia histórica de esa clase de estructura en su ventana de entrenamiento. El contraste se limita a casos con referencia, pronóstico previo y desenlace completo. La alerta es superar la frecuencia para C, al menos 15 votos favorables para D o más de 15 para S. La precisión es la fracción de alertas con etiqueta favorable, no el porcentaje de ventas en el máximo.

{table(scores,['contraste','cambio','inf95','sup95'],5)}

{table(sub,['base','factor','grupo','n','efectividad','maximo','top4','pct_top4','rango','versus_media','versus_mediana','hasta_max'])}

Las últimas tres columnas son USD medios por caso. Las dos primeras comparan el neto del instante original con la media y mediana de esperar de 1 a 15 minutos. La última es la distancia retrospectiva al mejor neto de los 16, que nunca se suma al resultado. El rango 1 es el mejor. Desempates por mejor puesto compartido. Máximo y top4 son cantidades.

[Diagnóstico]({tag}/prediccion.csv) · [Minutos]({tag}/momentos.csv) · [Rejillas por operación]({tag}/rejillas.csv) · [Variables]({tag}/variables.csv) · [Distribuciones]({tag}/distribuciones.csv) · [Cinta]({tag}/cinta.csv)

### Riesgo, años e incertidumbre

{table(yr,['year','V5-B','F-ABCD','delta_F','V10-C','T-ABCD','delta_T'])}

{table(interval,['contraste','metrica','cambio','inf95','sup95','sinDia','sinTres','meses_gana','meses_pierde'])}

{table(marg,['contraste','metrica','cambio','inf95','sup95','sinDia'])}

Cada efecto marginal compara ocho pares de carteras en los que cambia solo una regla. Las columnas sinDia y sinTres de los contrastes eliminan los mejores días del diferencial. Multiplicidad ajustada dentro de este periodo para {len(iv)} contrastes, valor crítico {crit:.3f}. Superan la exigencia económica {int(gate.groupby('modelo').cumple.all().sum())} de 30 variantes en este periodo. [Intervalos]({tag}/intervalos.csv) · [Criterios]({tag}/puerta.csv) · [Meses]({tag}/mensual.csv) · [Años]({tag}/anual.csv)

### Las 32 carteras

{table(results,['modelo','ops','win','neto','vsV5','vsV10','peor','DD','estres','sinDia','sinTres'])}

En esta tabla se retiran los mejores días de cada cuenta. Las bases se solapan. No se suman. Se ejecutaron {int(rt['nObs'])} observaciones con firma de predicciones {rt['predMS']}. El entrenamiento recibió {counts['entered']} entradas simulables del conjunto amplio incluido el de rechazadas y {counts['punctual']} cierres puntuales. Hubo {counts.get('entry_grid',0)} rejillas de entrada y {counts.get('exit_grid',0)} de salida completas sobre ese conjunto. {delays} demoras de salida en la cartera base. [Cobertura amplia]({tag}/embudo.csv)

- Algoritmo SHA256 `{rid['sha256']}`
- Exportación SHA256 `{sig}`
"""
    (R/'apartado.md').write_text(doc,encoding='utf8')
section()
