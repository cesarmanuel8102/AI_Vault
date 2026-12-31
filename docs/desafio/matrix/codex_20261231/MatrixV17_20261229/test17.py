from mf_signals_v17 import routes,ok,Study
def test_opposites():
 assert routes(1,1,1,0,1,0)[5:9]==['-','i','c','p']
 assert routes(1,1,1,1,0,1)[5]=='w'
 assert routes(-1,1,1,1,0,1)[2:5]==['w','-','w']
def test_rescue():
 assert routes(-1,0,1,1,1,0)==['w']*9+['-','-']
 assert routes(1,0,1,1,1,0)==['w']*10+['-']
 assert routes(1,0,1,-1,0,1)==['-']*11
def test_base():
 for d in [-1,1]:
  assert routes(d,2,False,1,False,True)==['b']*11
def test_put():
 class Q:
  def subscribe(self,x):return True
  signal=[None]*5+[321]
 import ast
 node=next(x for x in ast.walk(ast.parse(open('V17.py',encoding='utf-8-sig').read())) if isinstance(x,ast.FunctionDef) and x.name=='reserve_put')
 g={}
 exec(compile(ast.Module(body=[node],type_ignores=[]),'','exec'),g)
 b={}
 g['reserve_put'](Q(),b,4.5,{(-1,0,5000):'hi',(-1,0,4000):'lo',(-1,1,4500):'wrong'})
 assert b['opposite']['legs']=={'lo':1} and b['opposite']['units']==1
 assert not ok((1,322),321,lambda *x:True)
 assert not ok((1,320),321,lambda *x:False)

