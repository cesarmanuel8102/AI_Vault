from prep import *
s=read('auditar.py')
if "if 'stale_universe' in rt" not in s:
    s=s.replace("==rt['stale_universe']=='0'", "=='0'").replace("    assert rt['considered']", """    if 'stale_universe' in rt:assert rt['stale_universe']=='0'
    else:
        assert tag=='V9'
        print('ADVERTENCIA: stale_universe no figura en los contadores de V9. Se contrasta el selector y la cinta de V8 sin imputar un cero.')
        prior=js('ref/V8.qc.json')['runtimeStatistics']
        assert prior['stale_universe']=='0'
        for key in ('sessions','signals','considered','scannedA','scannedF','vacant','learned','no_history','no_open','eval','no_universe','countLabels','countRows','flat','no0F'):
            assert rt[key]==prior[key],key
        def selection(f):
            z=read(f);return z[z.index('    def expand_selection'):z.index('    def startday')]
        assert selection('V9.py')==selection('ref/V8.py')
        assert int(rt['n9Avalid'])+int(rt['n9Bvalid'])+int(rt['n9duplicate'])==582
    assert rt['considered']""")
    write('auditar',s)
