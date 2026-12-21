from pathlib import Path
from decimal import Decimal as D
import csv,json
r=Path(__file__).resolve().parent
receipts=json.loads((r/'corridas_qc.json').read_text(encoding='utf8'))
assert len({x['backtestId'] for x in receipts})==12
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
for series in sorted(set(x['serie'] for x in receipts)):
    folder=r/series
    positions=rows(folder/('posiciones.csv' if series=='retest_0925' else 'operaciones.csv'))
    for rec in (x for x in receipts if x['serie']==series and x['brazo']!='lista'):
        gr,arm=rec['brazo'].split('-') if series=='retest_0925' else (None,rec['brazo'])
        matches=[x for x in positions if x['brazo']==arm and (gr is None or x['grupo']==gr)]
        s=rec['indicadores']
        assert len(matches)==int(s['Entries'])==int(s['Closed'])
        assert abs(sum(D(x['neto']) for x in matches)-D(s['Net Profit'].replace('$','').replace(',','')))<D('.011')
    if series!='retest_0925':
        excl=rows(folder/'excluidas.csv');assert {x['entrada_utc']+'|'+x['contrato'] for x in excl}=={x['entrada_utc']+'|'+x['contrato'] for x in positions if x['brazo']=='todos' and x['ticker']!=x['elegido_0925']}
    print(series,'OK')

