from prep import *
tag='V11R'
p=js('V11.project')
m=js('V11.id.json')
assert p['pid']==m['projectId']
assert js('V11.failed.json')['error'] is not None
p['tag']=tag
Path(tag+'.project').write_text(json.dumps(p),encoding='utf8')
o=Path('lote.py')
o.write_text(read(o).replace("in ()","in ('"+m['backtestId']+"',)"),encoding='utf8')
assert read('V11R.py')==read('V11.py').replace('\n        self.trial_.begin','\n            self.trial_.begin')
print(m['backtestId'])
