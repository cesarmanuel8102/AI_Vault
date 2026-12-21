from pathlib import Path
import json
from decimal import Decimal as D
from collections import defaultdict
r=Path(__file__).resolve().parent
result=json.loads((r.parent/'cartera/result.json').read_text(),parse_float=D)
groups=defaultdict(lambda:D(0))
for t in result['totalPerformance']['closedTrades']:
    n,osi=t['symbols'][0]['value'].split();date=t['entryTime'][:10].replace('-','')
    assert date[2:]==osi[:6] and date==t['exitTime'][:10].replace('-','')
    groups[(date,n,1 if osi[6]=='C' else -1,t['entryTime'],osi)]+=t['profitLoss']-t['totalFees']
assert len(groups)==int(result['runtimeStatistics']['Entries']) and abs(sum(groups.values())-D(result['runtimeStatistics']['Net Profit'].replace('$','').replace(',','')))<D('.02')
rows=[[day,n,side,float(net)] for (day,n,side,tm,osi),net in groups.items()]
code=(r/'modelo.txt').read_text(encoding='utf-8-sig').replace('FILL_TEMPLATE',json.dumps(rows,separators=(',',':')))
compile(code,'main.py','exec');(r/'main.py').write_text(code,encoding='utf8')
print(len(rows))

