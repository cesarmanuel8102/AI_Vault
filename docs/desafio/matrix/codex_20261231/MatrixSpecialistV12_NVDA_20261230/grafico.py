from pathlib import Path
import csv,json
R=Path('resultado')
def data(file):
    with (R/(file+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
m=data('mensual');c=data('comparacion')
html="""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NVDA · Matrix Specialist V12</title>
<style>
body{font:15px/1.48 system-ui;background:#f4f6fa;color:#172740;margin:0 auto;max-width:1120px;padding:3vw}
h1{letter-spacing:-1px;margin:5px 0}h3{margin:8px 0}small{color:#4b6275}section{background:white;padding:16px;border:1px solid #dae3eb;margin:16px 0;border-radius:13px;overflow:auto}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}button,select{font:inherit;background:white;color:inherit;padding:5px 10px;border:1px solid #bbccd9;border-radius:7px;cursor:pointer}
table{font-variant-numeric:tabular-nums;width:100%;border-collapse:collapse;white-space:nowrap}td,th{padding:6px 9px;text-align:right;border-bottom:1px solid #dae3eb}td:first-child,th:first-child{text-align:left}th{color:#4b6275}svg{width:100%;min-width:570px}p{margin:6px 0}a{color:#075baa}
</style><header><small>NVDA &nbsp; / &nbsp; MATRIX SPECIALIST V12 &nbsp; / &nbsp; SIMULACIÓN QC</small>
<h1>¿Cuándo compensa comprar y cuánto tiempo mantener?</h1>
<p>2022 – 28 dic 2026 · 10.000 USD iniciales por cartera · Una estructura simultánea</p>
<small>A · Agotamiento &nbsp; B · Noticias &nbsp; C · Continuación &nbsp; D · Economía de la prima</small></header>
<section><h3>Ganancia acumulada al cierre mensual · USD</h3>
<select id="mode"><option value="neto">Neto</option><option value="estres">Costes dobles</option></select>
<button onclick="restore()">Restablecer comparación</button>
<nav id="arms"></nav><svg viewBox="0 0 1000 370" id="graph"></svg>
<small>Pulsa una variante para incluirla u ocultarla. La línea cero representa efectivo sin remuneración. El gráfico usa cierres mensuales. La caída máxima de la tabla se mide entre cierres de operaciones.</small></section>
<section><h3>Resultados de la simulación</h3><table><thead><tr><th>Variante</th><th>Operaciones</th><th>Neto</th><th>Δ vs V5-B</th><th>Δ vs V10-C</th><th>Peor</th><th>Caída máx.</th><th>Acierto neto</th><th>Costes ×2</th></tr></thead><tbody id="rows"></tbody></table></section>
<small>F usa entradas de V5-B. T parte de V10-C. Base es el modelo anclado sin las cuatro variables adicionales. Directo4 prescinde del ancla y usa las cuatro familias. Los controles 16 y 90 salen a hora fija. Simulación de puntas de minuto con comisiones supuestas, sin órdenes nativas. Los costes dobles mantienen las mismas operaciones. <a href="INFORME.md">Informe</a> · <a href="comparacion.csv">CSV</a></small>
<script>const M=__M__, C=__C__, $=x=>document.getElementById(x);
const order=["V5-B","V10-C","F-ABCD","T-ABCD","F-Base","F-Directo4","F-A","F-B","F-C","F-D","F-AB","F-AC","F-AD","F-BC","F-BD","F-CD","F-ABC","F-ABD","F-ACD","F-BCD","F-Directo","F-16","F-90","T-Base","T-A","T-B","T-C","T-D","T-AB","T-AC","T-AD","T-BC","T-BD","T-CD","T-ABC","T-ABD","T-ACD","T-BCD","T-Directo","T-Directo4","T-16","T-90"];
const color=j=>['#087764','#2760ce','#7664ad','#ae2c49','#c5760b','#bd3f95','#486324','#205e6f'][j]||'hsl('+((j*137)%360)+' 70% 36%)';
const num=v=>Number(v).toLocaleString('es-ES',{maximumFractionDigits:2});
let show;function restore(){show=new Set(order.slice(0,6));render()}
function render(){
$('arms').replaceChildren();$('rows').replaceChildren();const vals=[];
order.forEach((k,j)=>{let v=C.find(t=>t.modelo==k);let b=document.createElement('button');b.textContent=k;b.style.color=show.has(k)?'white':color(j);if(show.has(k))b.style.background=color(j);b.onclick=()=>{if(show.has(k))show.delete(k);else show.add(k);render()};$('arms').append(b);
let tr=document.createElement('tr');if(show.has(k))tr.style.background='#edf3fc';for(let t of [k,v.ops,num(v.neto),num(v.vsV5),num(v.vsV10),num(v.peor),num(v.DD)+' %',v.win?num(v.win)+' %':'—',num(v.estres)]){let td=document.createElement('td');td.textContent=t;tr.append(td)}tr.firstChild.style.color=color(j);$('rows').append(tr);
if(show.has(k)){let a=[0];M.filter(x=>x.modelo==k).forEach(x=>a.push(a[a.length-1]+Number(x[$('mode').value])));vals.push([j,a])}});
const all=vals.flatMap(v=>v[1]), hi=Math.max(200,...all),lo=Math.min(-200,...all),x=i=>87+i*14.9,y=n=>325-(n-lo)*300/(hi-lo);
let s='';for(let i=0;i<=5;i++){let t=lo+i*(hi-lo)/5;s+='<path stroke="#d8e1ea" d="M87 '+y(t)+'H981"/><text x="77" y="'+(y(t)+5)+'" text-anchor="end">'+num(Math.round(t))+'</text>'}
for(let i=0;i<5;i++)s+='<text x="'+x(i*12)+'" y="355">'+(2022+i)+'</text>';s+='<path stroke="#53677a" stroke-dasharray="4,3" d="M87 '+y(0)+'H981"/>';
for(let [j,a] of vals.reverse())s+='<polyline fill="none" stroke="'+color(j)+'" stroke-width="2.7" points="'+a.map((t,i)=>x(i)+','+y(t)).join(' ')+'"><title>'+order[j]+' · '+num(a[60])+' USD</title></polyline>';
$('graph').innerHTML=s}
$('mode').onchange=render;restore();</script></html>"""
assert len(c)==42 and len(m)==2520
(R/'NVDA_V12.html').write_text(html.replace('__M__',json.dumps(m)).replace('__C__',json.dumps(c)),encoding='utf8')

