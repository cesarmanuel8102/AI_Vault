from prep import *
R=Path('resultado')
def csvrows(tag,name):
    return list(csv.DictReader(read(R/tag/(name+'.csv')).splitlines()))
D={}
for t in ('DYN','ANT','HIST'):
    if (R/t/'comparacion.csv').exists():
        D[t]={k:csvrows(t,k) for k in ['comparacion','mensual','prediccion']}
        D[t]['atribucion']=[r for r in csvrows(t,'atribucion') if r['vs']=='Fija60']
        D[t]['picos']=csvrows(t,'picos')
        D[t]['ops']=[{k:r[k] for k in ('compra','modelo','fecha','t','tipo','objetivo','minuto_pico','pico','neto','brecha','bid','ask')} for r in csvrows(t,'operaciones') if r['operada']=='1' and r['minuto_pico']]
html="""<!DOCTYPE html><html lang="es"><meta charset=utf-8><meta name="viewport" content="width=device-width, initial-scale=1">
<title>NVDA · Matrix Specialist V19 por estado</title>
<style>
*{box-sizing:border-box}body{background:#f3f4f0;color:#1d3041;margin:0;font-family:system-ui,sans-serif;font-size:15px}main{margin:auto;padding:24px;max-width:1060px}
h1{font-size:clamp(24px,4vw,40px);letter-spacing:-.04em;margin:12px 0}h2{font-size:20px;margin-top:32px}header{color:#086761;font-weight:bold;letter-spacing:.14em;font-size:12px}p{line-height:1.6;color:#495c6b}select{margin:6px 14px 6px 3px;border:1px solid #afbfc3;font:inherit;color:#183547;background:white;padding:7px;border-radius:6px}
section{border-radius:12px;background:white;padding:16px;margin-top:16px;overflow:auto}
svg{width:100%;min-width:570px;display:block}table{font-size:14px;border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;white-space:nowrap}td,th{text-align:right;padding:8px;border-bottom:1px solid #dae2e3}
td:first-child,th:first-child{text-align:left;font-weight:650}th{color:#496376;font-size:12px}tr.on{background:#d9f4eb}tr.ref{background:#eaf0fa}tr[data-name]{cursor:pointer}tr[data-name]:hover{background:#fff2d4}b{color:#007663}strong{color:#314c94}
</style>
<main>
<header>QUANTCONNECT &nbsp; / &nbsp; NVDA &nbsp; / &nbsp; OPCIONES</header>
<h1>¿Qué avisa que es momento de salir?</h1>
<p>Matrix Specialist DYN · Simulación histórica en cuentas de 10.000 USD. Una unidad por pata. Espera5 retrasa la compra cinco minutos y conserva el cierre original. V13-A entra al minuto 1 y Espera5 al 6. Ambas venden al minuto 60. Compara el efecto de las salidas bajo cada compra.</p>
<label>Fechas <select id="era"><option value="DYN">2022–28 dic 2026</option><option value="ANT">2019–2021</option><option value="HIST">Abr 2016–2018</option></select></label>
<label>Compra <select id="buy"><option value="Compra6">Espera de 5 min</option><option value="Compra1">Entrada original</option></select></label>
<label>Política <select id="arm"></select></label><label>Costes <select id="mode"><option value="neto">Base</option><option value="estres">Doble fricción</option></select></label>
<section><div id="txt"></div><svg viewBox="0 0 910 276" id="plot"></svg></section>
<h2>El momento de salida y el mejor bid posterior a la entrada</h2>
<p>Una marca por operación. El eje horizontal mide el minuto de salida y el vertical el minuto del mejor bid entre +17 y +90. La diagonal indica coincidencia. Pasa el cursor por una marca para ver la fecha y el resultado. El máximo solo se conoce al terminar la operación.</p>
<section><div id="gap"></div><svg viewBox="0 0 690 350" id="cloud"></svg></section>
<h2>Resultados por política</h2>
<p>H1 continuación · H2 sensibilidades de las opciones · H3 aprendizaje con AMD y AVGO · H4 agotamiento. La decisión se revisa cada minuto de +16 a +89. Fija60 y Fija90 son controles. Pulsa una fila para comparar las curvas. Las tablas muestran ambas fricciones.</p>
<section id="summary"></section>
<h2>El efecto de dejar correr la posición</h2><p>Importes base frente a la salida fija del minuto 60 con la compra seleccionada. Se incluyen las ventas que empeoraron la operación aunque terminó en ganancia.</p><section id="money"></section>
<h2>Capacidad predictiva sobre las mismas preguntas</h2><p>Se contrasta el signo del valor de continuar con la alternativa común de mantener hasta el límite frente a vender al minuto siguiente. Los minutos de una misma operación son dependientes. El error de magnitud se promedia por ventana.</p>
<section id="prediction"></section>
<p>El drawdown se mide de cierre a cierre con costes base. Se excluyen los trimestres históricos sin entrenamiento suficiente. Los meses disponibles sin operaciones conservan el saldo. Las curvas presentan el resultado acumulado al cierre mensual. Ningún periodo es una prueba prospectiva.</p>
</main>
<script>
const data=REPLACE_DATA,by=id=>document.getElementById(id),fmt=(v,d=2)=>v===''?'—':Number(v).toLocaleString('es-ES',{maximumFractionDigits:d,minimumFractionDigits:d})
const arms=data.DYN.comparacion.filter(x=>["Control","Compra6"].includes(x.compra)).map(x=>x.modelo)
by('arm').innerHTML=arms.map(x=>'<option>'+x+'</option>').join('')
by('arm').value='H1+H3'
function render(){
let t=by('era').value,a=by('arm').value,k=by('mode').value,b=by("buy").value,d={mensual:data[t].mensual.filter(x=>x.compra===b),comparacion:data[t].comparacion.filter(x=>x.compra===b||x.compra==='Control'),atribucion:data[t].atribucion.filter(x=>x.compra===b),prediccion:data[t].prediccion.filter(x=>x.compra===b)}
const seq=(x,mode=b)=>{let z=0;return [0,...data[t].mensual.filter(r=>r.modelo===x&&r.compra===mode).map(r=>z+=+r[k])]}
let r=seq('Fija60','Compra1'),u=seq('Fija60','Compra6'),v=seq(a),lo=Math.floor(Math.min(...r,...u,...v)/500)*500,hi=Math.max(500,Math.ceil(Math.max(...r,...u,...v)/500)*500)
const X=i=>76+i*810/(r.length-1),Y=z=>235-(z-lo)*206/(hi-lo)
let g=''
for(let j=0;j<=4;j++){
let y=lo+j*(hi-lo)/4
g+='<path stroke="#e3eaed" d="M76 '+Y(y)+'h810"/><text fill="#536876" text-anchor="end" x="66" y="'+(Y(y)+5)+'">'+fmt(y,0)+'</text>'
}
let dates=d.mensual.filter(x=>x.modelo==='Fija60').map(x=>x.mes)
for(let i=0;i<r.length-1;i+=12)g+='<text x="'+X(i)+'" y="261" fill="#536876">'+dates[i].slice(0,4)+'/'+dates[i].slice(4)+'</text>'
g+='<path stroke="#99a7ae" d="M76 '+Y(0)+'h810"/>'
function line(z,color){return '<polyline fill="none" stroke="'+color+'" stroke-width="3" points="'+z.map((p,i)=>X(i)+','+Y(p)).join(' ')+'"/>'}
by('plot').innerHTML=g+line(u,'#ac581f')+line(r,'#314c94')+line(v,'#007663')
by('txt').innerHTML='<b>'+a+' &nbsp; '+fmt(v.at(-1))+' USD</b> &nbsp; frente a &nbsp; <strong>V13-A &nbsp; '+fmt(r.at(-1))+' USD</strong> &nbsp; <span style="color:#ac581f">Espera5 &nbsp; '+fmt(u.at(-1))+' USD</span>'
const subset=data[t].ops.filter(o=>o.compra===b&&o.modelo===a), dat=data[t].picos.find(o=>o.compra===b&&o.modelo===a)
by('gap').innerHTML='<b>'+dat.salida_previa+' salidas antes del pico</b> · <strong>'+dat.salida_tardia+' después del pico</strong> · Distancia total al máximo teórico '+fmt(dat.brecha)+' USD con costes base'
const pos=n=>56+(n-15)*7.9,py=n=>310-(n-15)*3.72
let svg='<path d="M'+pos(17)+' '+py(17)+' L'+pos(90)+' '+py(90)+'" stroke="#427976" stroke-dasharray="3 3"/>'
for(let i=15;i<=90;i+=15)svg+='<path d="M'+pos(i)+' 30v280 M56 '+py(i)+'h593" stroke="#ddd"/><text x="'+pos(i)+'" y="330" text-anchor="middle">'+i+'</text><text y="'+(py(i)+5)+'" x="48" text-anchor="end">'+i+'</text>'
for(const o of subset)svg+='<circle r="5.4" fill="'+(+o.objetivo<+o.minuto_pico?'#138577':+o.objetivo>+o.minuto_pico?'#3a5093':'#d57524')+'" opacity=".65" cx="'+pos(+o.objetivo)+'" cy="'+py(+o.minuto_pico)+'"><title>'+o.fecha+' · '+o.tipo+' · salida +'+o.objetivo+' · pico +'+o.minuto_pico+' · neto '+fmt(o.neto)+' USD · brecha '+fmt(o.brecha)+' USD</title></circle>'
by('cloud').innerHTML=svg
function table(rows,fields,titles,click){
return '<table><tr>'+titles.split('|').map(z=>'<th>'+z+'</th>').join('')+'</tr>'+rows.map(x=>'<tr '+(click?'data-name="'+x.modelo+'"':'')+' class="'+(x.modelo===a?'on':x.modelo==='Fija60'?'ref':'')+'">'+fields.split(' ').map(h=>'<td>'+(['modelo','metrica'].includes(h)?x[h]:fmt(x[h],['minutos','anticipadas','beneficia','perjudica','recupera','sacrifica','n','ganadoras','actua','extendidas','devueltas','mejora','igual','empeora'].includes(h)?0:['mse','mae'].includes(h)?5:2))+'</td>').join('')+'</tr>').join('')+'</table>'}
by('summary').innerHTML=table(d.comparacion,'modelo n acierto neto vs13 vs5 peor dd estres anticipadas extendidas mediana','Política|Ops.|% gan.|Neto USD|Δ V13|Δ espera|Peor|DD %|Estrés|Antes de +60|Después|Min. mediano',true)
by('prediction').innerHTML=table(d.prediccion.filter(x=>x.cohorte==='Admitidas'),'modelo n minutos acierto equilibrado mse mae','Política|Ventanas|Minutos|% acierto|% equilibrado|MSE|MAE',false)
by('money').innerHTML=table(d.atribucion,'modelo beneficia perjudica suma resta neto recupera sacrifica','Política|Ayuda|Perjudica|Ahorro USD|Coste USD|Diferencia|Ganadoras recuperadas|Ganadoras perdidas',true)
document.querySelectorAll('tr[data-name]').forEach(x=>x.onclick=()=>{by('arm').value=x.dataset.name;render()})
}
for(const el of document.querySelectorAll('select'))el.onchange=render
render()
</script></html>"""
(R/'NVDA_Estado.html').write_text(html.replace('REPLACE_DATA',json.dumps(D)),encoding='utf8')
