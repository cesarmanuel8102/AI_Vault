from pathlib import Path
import csv,json
import sys
tag=sys.argv[1];R=Path('resultado')/tag
start=2022 if tag=='V13' else 2019
ny=5 if tag=='V13' else 3
def data(file):
    with (R/(file+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
m=data('mensual');c=data('comparacion')
html="""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NVDA · Matrix Specialist V13</title>
<style>
body{font:15px/1.48 system-ui;background:#f4f6fa;color:#172740;margin:0 auto;max-width:1120px;padding:3vw}
h1{letter-spacing:-1px;margin:5px 0}h3{margin:8px 0}small{color:#4b6275}section{background:white;padding:16px;border:1px solid #dae3eb;margin:16px 0;border-radius:13px;overflow:auto}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}button,select{font:inherit;background:white;color:inherit;padding:5px 10px;border:1px solid #bbccd9;border-radius:7px;cursor:pointer}
table{font-variant-numeric:tabular-nums;width:100%;border-collapse:collapse;white-space:nowrap}td,th{padding:6px 9px;text-align:right;border-bottom:1px solid #dae3eb}td:first-child,th:first-child{text-align:left}th{color:#4b6275}svg{width:100%;min-width:570px}p{margin:6px 0}a{color:#075baa}
</style><header><small>NVDA &nbsp; / &nbsp; MATRIX SPECIALIST V13 &nbsp; / &nbsp; SIMULACIÓN QC</small>
<h1>¿Cuándo conviene entrar en NVDA?</h1>
<p>__PERIOD__ · 10.000 USD iniciales por cartera · Una estructura simultánea</p>
<small>A · Veto de V12 &nbsp; B · Magnitud económica &nbsp; C · Más del 100 % &nbsp; D · Entrada frente a esperar</small></header>
<section><h3>Ganancia acumulada al cierre mensual · USD</h3>
<select id="mode"><option value="neto">Neto</option><option value="estres">Costes dobles</option></select>
<button onclick="restore()">Restablecer comparación</button>
<nav id="arms"></nav><svg viewBox="0 0 1000 370" id="graph"></svg>
<small>Pulsa una variante para incluirla u ocultarla. La línea cero representa efectivo sin remuneración. El gráfico usa cierres mensuales. La caída máxima de la tabla se mide entre cierres de operaciones.</small></section>
<section><h3>¿En qué posición quedó el minuto elegido?</h3>
<select id="base"><option value="0">V5-B</option><option value="1">V10-C</option></select> <select id="stage"><option value="D">Comprar ahora</option><option value="S">Vender en +60</option></select>
<p id="rate"></p><svg viewBox="0 0 1000 225" id="hist"></svg><small>De 1 (mejor) a 16 (peor), por neto liquidable. En caso de empate se asigna el mejor puesto compartido. Las primeras cuatro posiciones forman el cuartil superior. Azul indica frecuencia cuando el modelo recomienda ese minuto. Gris indica frecuencia en todos los casos evaluables. Las esperas son alternativas de diagnóstico, no operaciones acumulables.</small>
<h3>Distribución de variables en el momento de decidir</h3><table><thead><tr><th>Variable</th><th>Favorables · mediana</th><th>P25 – P75</th><th>Resto · mediana</th><th>P25 – P75</th></tr></thead><tbody id="prof"></tbody></table>
<small>Descriptivo sobre todas las etiquetas completas con vector de datos. Favorable exige superar la mediana de las quince esperas. Al comprar exige también neto positivo. Las mediciones de salida no afectan la simulación.</small></section>
<section><h3>Resultados de la simulación</h3><table><thead><tr><th>Variante</th><th>Operaciones</th><th>Neto</th><th>Δ vs V5-B</th><th>Δ vs V10-C</th><th>Peor</th><th>Caída máx.</th><th>Acierto neto</th><th>Costes ×2</th></tr></thead><tbody id="rows"></tbody></table></section>
<small>F usa V5-B y T usa V10-C. Los filtros solo pueden omitir la entrada. La posición se vende siempre en +60. Simulación de puntas de minuto con comisiones supuestas, sin órdenes nativas. Los costes dobles mantienen las mismas operaciones. <a href="../INFORME.md">Informe</a> · <a href="comparacion.csv">CSV</a></small>
<script>const M=__M__, C=__C__, $=x=>document.getElementById(x);
const order=["V5-B","V10-C","F-ABCD","T-ABCD","F-A","T-A","F-B","F-C","F-D","F-AB","F-AC","F-AD","F-BC","F-BD","F-CD","F-ABC","F-ABD","F-ACD","F-BCD","T-B","T-C","T-D","T-AB","T-AC","T-AD","T-BC","T-BD","T-CD","T-ABC","T-ABD","T-ACD","T-BCD"];
const color=j=>['#087764','#2760ce','#7664ad','#ae2c49','#c5760b','#bd3f95','#486324','#205e6f'][j]||'hsl('+((j*137)%360)+' 70% 36%)';
const num=v=>Number(v).toLocaleString('es-ES',{maximumFractionDigits:2});
let show;function restore(){show=new Set(order.slice(0,6));render()}
function render(){
$('arms').replaceChildren();$('rows').replaceChildren();const vals=[];
order.forEach((k,j)=>{let v=C.find(t=>t.modelo==k);let b=document.createElement('button');b.textContent=k;b.style.color=show.has(k)?'white':color(j);if(show.has(k))b.style.background=color(j);b.onclick=()=>{if(show.has(k))show.delete(k);else show.add(k);render()};$('arms').append(b);
let tr=document.createElement('tr');if(show.has(k))tr.style.background='#edf3fc';for(let t of [k,v.ops,num(v.neto),num(v.vsV5),num(v.vsV10),num(v.peor),num(v.DD)+' %',v.win?num(v.win)+' %':'—',num(v.estres)]){let td=document.createElement('td');td.textContent=t;tr.append(td)}tr.firstChild.style.color=color(j);$('rows').append(tr);
if(show.has(k)){let a=[0];M.filter(x=>x.modelo==k).forEach(x=>a.push(a[a.length-1]+Number(x[$('mode').value])));vals.push([j,a])}});
const all=vals.flatMap(v=>v[1]), hi=Math.max(200,...all),lo=Math.min(-200,...all),x=i=>87+i*894/(__NY__*12),y=n=>325-(n-lo)*300/(hi-lo);
let s='';for(let i=0;i<=5;i++){let t=lo+i*(hi-lo)/5;s+='<path stroke="#d8e1ea" d="M87 '+y(t)+'H981"/><text x="77" y="'+(y(t)+5)+'" text-anchor="end">'+num(Math.round(t))+'</text>'}
for(let i=0;i<__NY__;i++)s+='<text x="'+x(i*12)+'" y="355">'+(__START__+i)+'</text>';s+='<path stroke="#53677a" stroke-dasharray="4,3" d="M87 '+y(0)+'H981"/>';
for(let [j,a] of vals.reverse())s+='<polyline fill="none" stroke="'+color(j)+'" stroke-width="2.7" points="'+a.map((t,i)=>x(i)+','+y(t)).join(' ')+'"><title>'+order[j]+' · '+num(a.at(-1))+' USD</title></polyline>';
$('graph').innerHTML=s}
const T=__T__,Z=__Z__;
function details(){
const k=$('base').value=='1',l=$('stage').value||'D',v=k?'V10-C':'V5-B';
let cut=T.filter(x=>(!k||x.T=='1')&&x['p'+l]!==''&&x['y'+l]!==''),on=cut.filter(x=>l=='D'?Number(x.pD)>=.5:Number(x.pS)>.5);
function pct(a,n){return a.length?100*a.filter(x=>Number(x[l+'rango'])===n).length/a.length:0}
function top(a){return a.length?num(100*a.filter(x=>Number(x[l+'rango'])<=4).length/a.length)+' %':'—'}
$('rate').textContent='Entre los cuatro mejores · recomendaciones '+top(on)+' (n = '+on.length+') · todos '+top(cut)+' (n = '+cut.length+')';
const max=Math.max(10,...Array.from({length:16},(_,i)=>Math.max(pct(on,i+1),pct(cut,i+1))));
let s='<rect x="0" width="248" height="218" fill="#e9f5f0"/>';
for(let n=1;n<=16;n++){let x=(n-1)*62+12;for(let j=0;j<2;j++){let h=pct(j?on:cut,n)*165/max;s+='<rect x="'+(x+j*19)+'" y="'+(185-h)+'" width="17" height="'+h+'" fill="'+(j?'#2760ce':'#a0b2c9')+'"><title>'+num(h*max/165)+' %</title></rect>'}s+='<text x="'+(x+18)+'" y="208" text-anchor="middle">'+n+'</text>'}
$('hist').innerHTML=s;
let a=Z.filter(o=>o.base==v&&o.instante==l),f=x=>Number(x).toLocaleString('es-ES',{maximumFractionDigits:4}),td=o=>Number(o.n)?'<td>'+f(o.mediana)+'</td><td>'+f(o.p25)+' – '+f(o.p75)+'</td>':'<td>—</td><td>—</td>';
$('prof').innerHTML=a.filter(o=>o.grupo=='favorables').map(o=>'<tr><td>'+o.variable+'</td>'+td(o)+td(a.find(d=>d.grupo=='resto'&&d.variable==o.variable))+'</tr>').join('')}
$('stage').onchange=$('base').onchange=details; details();
$('mode').onchange=render;restore();</script></html>"""
html=html.replace('__NY__',str(ny)).replace('__START__',str(start)).replace('__PERIOD__','2022 – 28 dic 2026' if ny==5 else '2019 – 2021').replace('__T__',json.dumps(data('cinta'))).replace('__Z__',json.dumps(data('distribuciones')))
assert len(c)==32 and len(m)==32*ny*12
(R/'NVDA_V13.html').write_text(html.replace('__M__',json.dumps(m)).replace('__C__',json.dumps(c)),encoding='utf8')

