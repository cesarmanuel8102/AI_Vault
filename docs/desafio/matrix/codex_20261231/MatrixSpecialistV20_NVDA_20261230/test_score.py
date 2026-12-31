from mf_signals_score import aggregate
def test_books():
    def sample(d):
        return [[20,300,100]]*16+[[60,d,d-200],[90,300,100]]
    r=list(aggregate([(20260101,{1:sample(-300)}),(20260102,{1:sample(600)})],[202601,202602]))
    assert len(r)==36 and r[0]['n']==0
    a=r[18]
    assert a['saved']==6 and a['lost']==-3 and a['net']==6 and a['stress']==2 and a['no_best']==-3
    assert r[-2]['dd']==0.03 and a['width']==3
