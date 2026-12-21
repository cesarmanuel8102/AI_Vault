const wait=ms=>new Promise(r=>setTimeout(r,ms));
const ws=load('massive_workspace');
if(!ws)throw Error('Seleccionar un workspace de investigación propio de Massive antes de continuar.');
const months=[...Array(84)].map((_,i)=>String(2020+Math.floor(i/12))+String(1+i%12).padStart(2,'0'));
const order=[...months.slice(72),...months.slice(0,72)];
const dir=load('directorio_estudio');
const e=await tools.exec_command({workdir:dir,cmd:"Get-ChildItem etf_*.json -Name"});
const existing=new Set(e.output.split(/\s+/));
async function callRetry(name,args){for(let i=0;i<12;i++){const x=(await tools[name](args)).content[0].text;if(!/RATE_LIMIT|too many requests|rate limit for your/i.test(x))return x;await wait(20000)}throw Error('rate limit, repeat after cooldown')}
for(const month of order){
if(existing.has('etf_'+month+'.json'))continue;
const date=new Date(Date.UTC(+month.slice(0,4),+month.slice(4)-1,0)).toISOString().slice(0,10);
let params={date,market:'stocks',type:'ETF',active:true,limit:1000,sort:'ticker'},names=[];
for(let i=0;i<25;i++){
const table='yoel_'+month+'_'+i;
let msg=await callRetry('mcp__codex_apps__massive_call_api',{path:'/v3/reference/tickers',params,workspace:ws,store_as:table});
if(!msg.includes('Stored '))throw Error(msg.slice(0,450));
const raw=await callRetry('mcp__codex_apps__massive_query_data',{workspace:ws,sql:"select group_concat(ticker,'|') as codes from "+table,max_cell_chars:0});
const list=raw.split('\n')[1]?.trim().split('|');if(!list?.length||list.some(t=>!/^[A-Za-z0-9.\/^ -]+$/.test(t)))throw Error(raw.slice(-450));
names.push(...list);
await tools.mcp__codex_apps__massive_query_data({workspace:ws,action:'drop_table',table});
const cursor=msg.match(/"cursor":\s*"([^"]+)"/)?.[1];if(!cursor)break;
params={cursor};
}
if(names.length<1800)throw Error('incomplete '+month);
const file=dir+'/etf_'+month+'.json';let a=await tools.apply_patch('*** Begin Patch\n*** Add File: '+file+'\n+'+JSON.stringify([...new Set(names)].sort())+'\n*** End Patch'); if(/failed|error/i.test(JSON.stringify(a)))throw Error(JSON.stringify(a).slice(0,350));
if(month.slice(4)==='12')notify('Directorio anual completado: '+month);
}
