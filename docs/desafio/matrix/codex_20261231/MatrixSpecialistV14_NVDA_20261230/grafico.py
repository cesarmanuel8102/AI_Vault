from prep import *
R=Path('resultado')
def csvrows(tag,name):
    return list(csv.DictReader(read(R/tag/(name+'.csv')).splitlines()))
D={}
for t in ('V14','ANT'):
    if (R/t/'comparacion.csv').exists():
        D[t]={k:csvrows(t,k) for k in ['comparacion','mensual','prediccion']}
html="""<!DOCTYPE html><html lang="es"><meta charset=utf-8><meta name="viewport" content="width=device-width, initial-scale=1">
<title>NVDA · Matrix Specialist V14</title>
<style>
*{box-sizing:border-box}body{background:#f3f4f0;color:#1d3041;margin:0;font-family:system-ui,sans-serif;font-size:15px}main{margin:auto;padding:24px;max-width:1060px}
h1{font-size:clamp(24px,4vw,40px);letter-spacing:-.04em;margin:12px 0}h2{font-size:20px;margin-top:32px}header{color:#086761;font-weight:bold;letter-spacing:.14em;font-size:12px}p{line-height:1.6;color:#495c6b}select{margin:6px 14px 6px 3px;border:1px solid #afbfc3;font:inherit;color:#183547;background:white;padding:7px;border-radius:6px}
section{border-radius:12px;background:white;padding:16px;margin-top:16px;overflow:auto}
svg{width:100%;min-width:570px;display:block}table{font-size:14px;border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;white-space:nowrap}td,th{text-align:right;padding:8px;border-bottom:1px solid #dae2e3}
td:first-child,th:first-child{text-align:left;font-weight:650}th{color:#496376;font-size:12px}tr.on{background:#d9f4eb}tr.ref{background:#eaf0fa}tr[data-name]{cursor:pointer}tr[data-name]:hover{background:#fff2d4}b{color:#007663}strong{color:#314c94}
</style>
<main>
<header>QUANTCONNECT &nbsp; / &nbsp; NVDA &nbsp; / &nbsp; OPCIONES</header>
<h1>¿Cuánto aporta esperar?</h1>
<p>Matrix Specialist V14 · Simulación histórica en cuentas de 10.000 USD. Una unidad por pata. Las filas con D simulan la decisión de extender la posición en sombra.</p>
<label>Fechas <select id="era"><option value="V14">2022–2026</option><option value="ANT">2019–2021</option></select></label>
<label>Política <select id="arm"></select></label><label>Costes <select id="mode"><option value="neto">Base</option><option value="estres">Doble fricción</option></select></label>
<section><div id="txt"></div><svg viewBox="0 0 910 276" id="plot"></svg></section>
<h2>Resultados por política</h2>
<p>A escanea cada minuto · B cruza variables · C incorpora cuatro escalas temporales · D decide en sombra si mantener hasta +75. Pulsa una fila para comparar su curva con V13-A.</p>
<section id="summary"></section>
<h2>Predicción sobre entradas comunes</h2><p>El pronóstico es del beneficio neto a 60 minutos. En las dos filas D se pronostica el incremento de esperar 15 minutos más. Las filas D utilizan su propia muestra.</p>
<section id="prediction"></section>
<p>El drawdown se mide de cierre a cierre con costes base. Los meses sin operaciones conservan el saldo. Las curvas presentan el resultado acumulado al cierre mensual. Ningún periodo es una prueba prospectiva.</p>
</main>
<script>
const data=REPLACE_DATA,by=id=>document.getElementById(id),fmt=(v,d=2)=>v===''?'—':Number(v).toLocaleString('es-ES',{maximumFractionDigits:d,minimumFractionDigits:d})
const arms=data.V14.comparacion.map(x=>x.modelo)
by('arm').innerHTML=arms.map(x=>'<option>'+x+'</option>').join('')
by('arm').value='ABC'
function render(){
let t=by('era').value,a=by('arm').value,k=by('mode').value,d=data[t]
const seq=x=>{let z=0;return [0,...d.mensual.filter(r=>r.modelo===x).map(r=>z+=+r[k])]}
let r=seq('V13-A'),v=seq(a),lo=Math.floor(Math.min(...r,...v)/500)*500,hi=Math.max(500,Math.ceil(Math.max(...r,...v)/500)*500)
const X=i=>76+i*810/(r.length-1),Y=z=>235-(z-lo)*206/(hi-lo)
let g=''
for(let j=0;j<=4;j++){
let y=lo+j*(hi-lo)/4
g+='<path stroke="#e3eaed" d="M76 '+Y(y)+'h810"/><text fill="#536876" text-anchor="end" x="66" y="'+(Y(y)+5)+'">'+fmt(y,0)+'</text>'
}
for(let i=0;i<r.length-1;i+=12)g+='<text x="'+X(i)+'" y="261" fill="#536876">'+((t==='V14'?2022:2019)+i/12)+'</text>'
g+='<path stroke="#99a7ae" d="M76 '+Y(0)+'h810"/>'
function line(z,color){return '<polyline fill="none" stroke="'+color+'" stroke-width="3" points="'+z.map((p,i)=>X(i)+','+Y(p)).join(' ')+'"/>'}
by('plot').innerHTML=g+line(r,'#314c94')+line(v,'#007663')
by('txt').innerHTML='<b>'+a+' &nbsp; '+fmt(v.at(-1))+' USD</b> &nbsp; frente a &nbsp; <strong>V13-A &nbsp; '+fmt(r.at(-1))+' USD</strong> &nbsp; Diferencia &nbsp; '+fmt(v.at(-1)-r.at(-1))+' USD'
function table(rows,fields,titles,click){
return '<table><tr>'+titles.split('|').map(z=>'<th>'+z+'</th>').join('')+'</tr>'+rows.map(x=>'<tr '+(click?'data-name="'+x.modelo+'"':'')+' class="'+(x.modelo===a?'on':x.modelo==='V13-A'?'ref':'')+'">'+fields.split(' ').map(h=>'<td>'+(h==='modelo'?x[h]:fmt(x[h],['n','ganadoras','extendidas','espera'].includes(h)?0:h==='auc'?3:2))+'</td>').join('')+'</tr>').join('')+'</table>'}
by('summary').innerHTML=table(d.comparacion,'modelo n ganadoras acierto neto vs13 peor dd estres espera extendidas','Política|Ops.|Gan.|% gan.|Neto $|Δ base $|Peor $|DD %|Estrés $|Espera|Extensión',true)
by('prediction').innerHTML=table(d.prediccion,'modelo n signo mae auc','Modelo|Muestra|Signo %|Error medio absoluto $|AUC',false)
document.querySelectorAll('tr[data-name]').forEach(x=>x.onclick=()=>{by('arm').value=x.dataset.name;render()})
}
for(const el of document.querySelectorAll('select'))el.onchange=render
render()
</script></html>"""
(R/'NVDA_V14.html').write_text(html.replace('REPLACE_DATA',json.dumps(D)),encoding='utf8')
