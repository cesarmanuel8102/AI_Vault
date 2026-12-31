from pathlib import Path
import hashlib
p=Path('informe.py')
s=p.read_text(encoding='utf-8-sig').replace('con {r.omitidas} omisiones','con {r.omitidas} sin compra posterior')
s=s.replace("    t+=['','## Conciliación','',",'''    t+=['','## Diagnóstico de ejecución','']
    for scope,x1 in [('Con NVDA',x),('Sin NVDA',x[x.ticker!='NVDA'])]:
        x1=x1[x1.index<'2024']
        y1=y.loc[x1.index]
        base=x1[(x1.trade==1)&(x1.S==1)]
        assert (base.neto==y1.loc[base.index].neto).all()
        both=(x1.S==0)&(x1.trade==1)&(y1.trade==1)
        missed=(x1.trade==1)&(y1.trade==0)
        t+=[f'{scope}, las {len(base)} entradas directas sumaron {show(base.neto.sum())} USD en ambos métodos. Los {both.sum()} rescates comunes aportaron {show((y1.neto-x1.neto)[both].sum())} USD de diferencia al esperar. El cambio por omisiones fue {show(-x1[missed].neto.sum())} USD.','']
    t+=['La put de TSLA del 29/12/2023 pasó a las 10:38. El registro de LEAN carece de entrada admisible a las 10:40 y no discrimina el control exacto que falló. No se imputó ejecución. La peor pérdida corresponde a una entrada directa en NVDA el 24/11/2023 y, al excluirla, a META (clave histórica FB) el 01/12/2023. El 28/12/2026 la selección final de SPCX no superó la revalidación de las 10:32. No fue una observación de rescate.', '', 'La caída máxima mejoró, pero el neto empeoró en ambos universos, incluso con costes agravados. E40 no sustituye a V14-E. Ambas carteras perdieron frente al efectivo en 2022–2023. No hay evidencia para extender la espera como regla general.','', '## Conciliación','', ''')
p.write_text(s,encoding='utf8')
import informe
informe.create()
files=[p for p in Path('.').rglob('*') if p.is_file() and p.suffix in ('.md','.py','.json','.csv','.datos')]
Path('SHA256.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.as_posix()+'\n' for p in sorted(files)),encoding='utf8')
print(Path('resultado/INFORME.md').read_text(encoding='utf8').split('## Diagnóstico')[1][:840])

