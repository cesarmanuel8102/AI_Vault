from prep import *
a=read('auditar.py')
sec=a[a.index('    rt=js(\'V11.qc.json\')',a.index('def validate')):a.index('    print(g,')]
a=a[:a.index('def parse()')]+"""def parse():
    meta=js('control/AUD.id.json')
    qc=js('control/AUD.qc.json')
    assert meta['sha256']==sha('control/AUD.py') and meta['protocol']==sha('PROTOCOLO.md')
    assert meta['modules']['mf_signals_v11.py']==sha('mf_signals_v11.py')==sha('control/mf_signals_v11.py')
    assert qc['completed'] and qc['progress']==1 and int(qc['statistics']['Total Orders'])==0
    assert qc['backtestId']==meta['backtestId'] and qc['projectId']==meta['projectId']
    assert sha('control/AUD.datos').startswith(qc['runtimeStatistics']['mtHash'])
    assert js('V11.qc.json')['runtimeStatistics']['mtHash'] in read('control/AUD.py')
    result=js('control/AUD.datos')
    fmt=[]
    for i,row in pd.read_csv('ref/ordenes_V4.csv').set_index('i').iterrows():
        fmt.append([int(i),int(row.dia[2:].replace('-','')),row.ticker,1 if row.contrato[-9]=='C' else -1,int(row.contrato[-8:]),round(row.compra*100),round(row.venta*100),int(row.salida//100*60+row.salida%100-631)])
    digest=hashlib.sha256(json.dumps(fmt,separators=(',',':')).encode()).hexdigest()
    assert digest==result['match'],(digest,result['match'])
    ctrl=[]
    for name in ['all','ex']:
        r=result[name];t=r['control'];c=r['meta']
        ctrl.append(dict(muestra=name,nombres=c['keys'],base_sin_activo=t[0],familia_sin_activo=t[1],azar_medio=t[2],p95=t[3],igual_o_mejor=t[4]))
    save(pd.DataFrame(ctrl),'control_familias')
    return result
def validate(rows,a,ex):
    g='ex' if ex else 'all'
    if ex:a=a[a.ticker!='NVDA'].copy()
    else:a=a.copy()
    m=rows[g]['meta']
    out=pd.DataFrame(rows[g]['pred'],columns=['i','filas','escenarios','faltanIV']+arms).set_index('i')
    assert m['checked']==len(a)*7
    assert out.index.equals(a.index) and (out.filas>20).all()
    save(a[['dia','ticker']].join(out).reset_index(),'predicciones_'+g)
    df=out[arms]
"""+sec+"""    print(g,m)
    return a,df,m
"""
write('auditar',a)
s=read('informe.py')
s=s.replace("h=data('formacion_'+lab)","h=js('control/AUD.datos')[lab]['meta']").replace('{len(h)}','{h["records"]}').replace('sum(h.src=="W")','h["W"]').replace('sum(h.src.isin(["A","B"]))','h["A"]+h["B"]').replace('int(h.loc[h.src=="O","ev_missing"].sum())','h["missingEV"]').replace('int(h.loc[h.src=="O","rel_missing"].sum())','h["missingRel"]').replace("[('V4',","[('Control QC','control/AUD'),('V4',").replace('Los controles estadísticos se calcularon localmente.', 'QC truncó el registro a 122 de 199 fragmentos. El control separado en LEAN, sin órdenes, leyó los datos completos en Object Store y verificó la huella de V11. Allí se ejecutaron el segundo cálculo de predicciones y las permutaciones por familia. Localmente se verificó la huella de los 163 contratos, compras y desenlaces frente a V4 y se calcularon remuestreos y comparaciones.').replace('Para regenerar sin red','Para regenerar las tablas a partir de predicciones derivadas sin red').replace(', '+chr(96)+'python -B familia.py'+chr(96),'').replace('El registro de QC usa','El archivo de observaciones permanece en QC y no se incluye por licencia. El registro de QC usa')
write('informe',s)
s=read('paquete.py').replace("'transporte','almacen'","'transporte','almacen','familia'").replace("'V11.datos',","").replace('files=sorted(files)',"files+=[Path('control')/k for k in ('AUD.py','AUD.id.json','AUD.datos','AUD.qc.json','mf_signals_v11.py')]\nfiles=sorted(files)")
write('paquete',s)

