"""Build isolated exit experiments from exact published sources.

This command writes files only. It does not contact QC or a broker.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_DIR = HERE.parent / 'yoel_0925_2020_2026'
SOURCE_COMMIT = '8bd3474df8bedb62048de0ca12ddc55a54c5e508'
PINS = {
    'main.py': '4ce4bd72c2e851f7f911863da205d1b3e1ab5640',
    'first_rebound_core.py': '919d3259f578dd8a2401ed1c1fb16ddb88ca2a34',
    'zero_dte_core.py': '27d9da6237a250a1b9199bab089eb1b388fcca38',
    'corridas_qc.json': 'f31c21738b22c7060650fedd8f3cbc56d72b7005',
}


def git_blob_sha(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def checked_bytes(name, data):
    if git_blob_sha(data) != PINS[name]:
        raise ValueError('Unregistered source bytes: '+name)
    return data


PANEL_TARGET_METHOD = '''    def _panel_target_reached(self, position, gross_pnl):
        if self.tp_basis == "gross_bid":
            return gross_pnl >= self.take_profit
        contract = position["contract"]
        quote, depth = self._depth(contract)
        if quote is None or depth <= 0:
            if gross_pnl >= self.take_profit:
                self.log("TPNET|" + json.dumps(dict(contract=str(contract), time=self.utc_time.isoformat(), status="UNAVAILABLE", reason="NO_CURRENT_QUOTE_DEPTH", triggered=False)))
            return False
        security = self.securities[contract]
        def fee_for_sell(quantity):
            order = MarketOrder(contract, -quantity, self.utc_time)
            fee = security.fee_model.get_order_fee(OrderFeeParameters(security, order)).value
            return float(fee.amount) if str(fee.currency).upper() == "USD" else None
        def slip_for_sell(quantity):
            order = MarketOrder(contract, -quantity, self.utc_time)
            return float(security.slippage_model.get_slippage_approximation(security, order))
        estimate = estimate_net_liquidation(
            entry_debit=position["entry_cash_debit"], quantity=position["quantity"],
            bid=float(quote.bid.close), multiplier=float(security.symbol_properties.contract_multiplier),
            depth=depth, fee_for_sell=fee_for_sell, slippage_for_sell=slip_for_sell,
            realized_exit_cash=position["realized_exit_cash"],
        )
        expected_return = estimate["estimated_net_return"]
        triggered = expected_return is not None and expected_return >= self.take_profit
        if gross_pnl >= self.take_profit or triggered:
            self.log("TPNET|" + json.dumps(dict(contract=str(contract), time=self.utc_time.isoformat(),
                gross_bid_return=gross_pnl, threshold=self.take_profit, triggered=triggered, **estimate), separators=(",", ":")))
        return triggered

'''

def transform_source(source):
    checked_bytes('main.py', source)
    code = source.decode('utf-8-sig').replace('\r\n', '\n')
    patches = [
        ('import json\n', 'import json\nimport hashlib\nfrom exit_policy import m5_exit_triggered, estimate_net_liquidation\n'),
        ('        self.picks=json.loads(self.object_store.read(self.get_parameter("screen_key")))',
         '''        panel_screen_raw = self.object_store.read(self.get_parameter("screen_key"))
        self.picks=json.loads(panel_screen_raw)
        self.log("PANELDATA|" + json.dumps(dict(key=self.get_parameter("screen_key"), sha256=hashlib.sha256(panel_screen_raw.encode("utf-8")).hexdigest(), encoding="utf-8-from-object-store-string")))'''),
        ('        self.take_profit = float(self.get_parameter("take_profit") or 0.35)',
         '''        self.take_profit = float(self.get_parameter("take_profit") or 0.35)
        panel_m5 = str(self.get_parameter("m5_requires_underlying_adverse") or "true").lower()
        if panel_m5 not in ("true", "false"):
            raise ValueError("m5_requires_underlying_adverse must be true or false")
        self.m5_requires_underlying_adverse = panel_m5 == "true"
        self.tp_basis = str(self.get_parameter("tp_basis") or "gross_bid")
        if self.tp_basis not in ("gross_bid", "net_liquidation_estimate"):
            raise ValueError("Unsupported tp_basis")'''),
        ('                "entry_price": float(ticket.average_fill_price),',
         '                "entry_price": float(ticket.average_fill_price),\n                "entry_cash_debit": spent,\n                "realized_exit_cash": 0.0,'),
        ('            self.entry_deltas.append(abs(float(selected["delta"])))',
         '''            self.log("PANELENTRY|" + json.dumps(dict(contract=contract.value, time=self.utc_time.isoformat(),
                entry_order_id=ticket.order_id, entry_cash_debit=spent, currency="USD", quantity=quantity,
                multiplier=float(self.securities[contract].symbol_properties.contract_multiplier),
                fill_price=float(ticket.average_fill_price)), separators=(",", ":")))
            self.entry_deltas.append(abs(float(selected["delta"])))'''),
        ('if pnl >= self.take_profit and self._depth(position["contract"])[1]>0:',
         'if self._panel_target_reached(position, pnl) and self._depth(position["contract"])[1]>0:'),
        ('    def _early_exit(self,ticker,position,minute,directional_return):',
         PANEL_TARGET_METHOD+'    def _early_exit(self,ticker,position,minute,directional_return):'),
        ('        triggered=move is not None and move<=-0.25 and directional_return<0',
         '        triggered=m5_exit_triggered(move,directional_return,minute,self.m5_requires_underlying_adverse)'),
        ('        sell=self.market_order(symbol,-qty,tag=p["reason"]+"|"+ticker)',
         '        panel_cash_before = float(self.portfolio.cash)\n        sell=self.market_order(symbol,-qty,tag=p["reason"]+"|"+ticker)'),
        ('        p["quantity"]-=qty',
         '''        p["realized_exit_cash"] += float(self.portfolio.cash) - panel_cash_before
        p["quantity"]-=qty
        self.log("PANELEXIT|" + json.dumps(dict(contract=symbol.value, time=self.utc_time.isoformat(),
            order_id=sell.order_id, quantity=qty, remaining_quantity=p["quantity"],
            entry_cash_debit=p["entry_cash_debit"], realized_exit_cash=p["realized_exit_cash"],
            realized_net_return=(p["realized_exit_cash"]-p["entry_cash_debit"])/p["entry_cash_debit"] if p["quantity"] == 0 else None,
            reason=p["reason"]), separators=(",", ":")))'''),
        ('        self.set_runtime_statistic("Take Profit", f"{self.take_profit:.2%}")',
         '''        self.set_runtime_statistic("Take Profit", f"{self.take_profit:.2%}")
        self.set_runtime_statistic("Panel TP Basis", self.tp_basis)
        self.set_runtime_statistic("Panel M5 Requires Adverse", str(self.m5_requires_underlying_adverse))'''),
    ]
    # The entry-price line occurs once in the position map and once in TRACE.
    # Its indentation is 16 versus 20 spaces; anchors below include line start.
    for old, new in patches:
        if old.startswith('                "entry_price"'):
            old, new = '\n'+old+'\n', '\n'+new+'\n'
        if code.count(old) != 1:
            raise ValueError('Patch anchor is missing or ambiguous: '+old[:90])
        code = code.replace(old, new)
    compile(code, 'main.py', 'exec')
    return code

def build(output_dir):
    output_dir = Path(output_dir).resolve()
    if output_dir == SOURCE_DIR.resolve() or SOURCE_DIR.resolve() in output_dir.parents:
        raise ValueError('Output must be outside the published source directory')
    originals = {'main.py': checked_bytes('main.py', (SOURCE_DIR/'main.py').read_bytes())}
    dependencies = json.loads((HERE/'evidence/exits/dependency_sources.json').read_text())
    for name, stored in zip(('first_rebound_core.py','zero_dte_core.py'), dependencies):
        if stored['encoding'] != 'base64':
            raise ValueError('Dependency encoding must preserve bytes')
        originals[name] = checked_bytes(name, base64.b64decode(stored['content']))
    raw_receipts = checked_bytes('corridas_qc.json', (HERE.parent/'corridas_qc.json').read_bytes())
    receipts = json.loads(raw_receipts)
    matches = [r for r in receipts if r['serie']=='yoel_0925_2020_2026' and r['brazo']=='todos']
    if len(matches)!=1 or matches[0]['backtestId']!='66438d92d1dbf528c2952f4d2edcb401':
        raise ValueError('Published baseline receipt is not unique or does not match')
    receipt = matches[0]
    baseline = dict(receipt['parametros'])
    control = dict(baseline, m5_requires_underlying_adverse='true', tp_basis='gross_bid')
    packages = {'original': originals,
                'common': dict(originals, **{'main.py':transform_source(originals['main.py']).encode(),
                                            'exit_policy.py':(HERE/'exit_policy.py').read_bytes()})}
    manifest = {
        'schema': 'yoel_exit_experiments/v1', 'source_commit': SOURCE_COMMIT,
        'source_git_blob_sha': PINS,
        'published_baseline': {'projectId': receipt['projectId'], 'backtestId': receipt['backtestId'],
            'expected_entries':72, 'expected_closed':72, 'published_net_usd':-22851.35,
            'published_fees_usd':2474.90, 'url':receipt['url']},
        'required_object_store_keys':[baseline['screen_key']],
        'object_store_identity':'UNKNOWN_UNTIL_PANELDATA_LOG_IS_RETRIEVED',
        'code_packages': {},
        'runs': [
            {'experiment_id':'EXIT-BASE','package':'original','parameters':baseline,'depends_on':[],
             'role':'REPRODUCE_PUBLISHED_CONTROL'},
            {'experiment_id':'EXIT-CTRL','package':'common','parameters':control,'depends_on':['EXIT-BASE'],
             'role':'VERIFY_INSTRUMENTATION_PARITY'},
            {'experiment_id':'PER-01','package':'common','parameters':dict(control,m5_requires_underlying_adverse='false'),
             'depends_on':['EXIT-CTRL'],'changed_parameter':'m5_requires_underlying_adverse'},
            {'experiment_id':'CAP-01','package':'common','parameters':dict(control,tp_basis='net_liquidation_estimate'),
             'depends_on':['EXIT-CTRL'],'changed_parameter':'tp_basis'},
        ],
        'log_tags':['BOOK','CHECK','PANELDATA','PANELENTRY','PANELEXIT','TPNET','EXPIRY'],
        'validation_status':'BUILT_ONLY_NOT_QC_COMPILED_OR_BACKTESTED',
        'limitations':[
            '2020-2026 results have already been observed; candidates are exploratory, not out-of-sample proof.',
            'CAP-01 freezes current bid, available depth and model state for hypothetical sell blocks.',
            'Actual prices/depth may change after the first close; once closing, the original algorithm continues closing.',
            'PANELEXIT covers market-sale blocks; expiration/exercise economics require the complete authoritative fills ledger.',
            'Fees must be USD; unrecognized currency or unavailable quote/costs produces no net target signal.',
        ],
    }
    for package, files in packages.items():
        directory=output_dir/package
        directory.mkdir(parents=True,exist_ok=True)
        hashes={}
        for name,data in files.items():
            compile(data, name, 'exec')
            (directory/name).write_bytes(data)
            hashes[name]=hashlib.sha256(data).hexdigest()
        manifest['code_packages'][package]={'directory':package,'files':list(files),'sha256':hashes}
    for run in manifest['runs']:
        (output_dir/(run['experiment_id']+'.parameters.json')).write_text(json.dumps(run['parameters'],indent=2)+'\n')
    (output_dir/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=HERE/'generated/exits')
    args=parser.parse_args()
    result=build(args.output)
    print(json.dumps({'output':str(args.output.resolve()),'runs':[r['experiment_id'] for r in result['runs']],
                      'status':result['validation_status']}))
