from types import SimpleNamespace as Obj
from datetime import datetime
import sys,types

def test_qc_repeat(monkeypatch):
    module=types.ModuleType('AlgorithmImports')
    module.QCAlgorithm=object
    module.OptionRight=Obj(CALL=1)
    module.Resolution=Obj(MINUTE=1)
    module.DataNormalizationMode=Obj(RAW=1)
    monkeypatch.setitem(sys.modules,'AlgorithmImports',module)
    from DYN import NvdaStateStudy
    a=NvdaStateStudy()
    a.set_start_date=a.set_end_date=a.set_cash=a.set_time_zone=lambda *args:None
    a.add_equity=lambda *args,**kwargs:Obj(symbol="nv")
    a.initialize()
    a.time=datetime(2022,1,14,9,58)
    calls=[]
    a.add_option_contract=lambda *args,**kwargs:calls.append(1)
    class Contract:
        id=Obj(date=a.time,strike_price=270,option_right=2)
    option=Contract()
    a.option_chain_provider=Obj(get_option_contract_list=lambda *args:[option])
    a.securities={option:Obj(symbol_properties=Obj(contract_multiplier=100)),"nv":Obj(exchange=Obj(hours=Obj(get_next_market_close=lambda *args:a.time.replace(hour=16))))}
    d=Obj(bars={"nv":Obj()})
    a.on_data(d)
    a.on_data(d)
    assert len(calls)==1
    for m in range(91):
        a.time=datetime(2022,1,14,(615+m)//60,(615+m)%60)
        d=Obj(bars={"nv":Obj(close=270,is_fill_forward=False,end_time=a.time)},quote_bars={option:Obj(bid=Obj(close=2),ask=Obj(close=2.1),end_time=a.time,is_fill_forward=False,last_bid_size=1,last_ask_size=1)})
        a.on_data(d);a.on_data(d)
    assert len(a.done_)==1 and a.done_[0][1][1][9]==(90,-1200,-2400)
    import DYN
    monkeypatch.setattr(DYN,'TAPE',[[20220114,615,2,0,[270]]])
    logs=[]
    stats={}
    a.log=logs.append
    a.set_runtime_statistic=lambda k,v:stats.update({k:v})
    a.on_end_of_algorithm()
    assert len([l for l in logs if l.startswith('Performance ')])==36
    assert stats['nObs']=='1'

