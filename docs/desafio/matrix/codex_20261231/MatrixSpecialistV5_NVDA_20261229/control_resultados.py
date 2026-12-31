from auditar import *

assert float(rt['minCash'])>1000
assert U[0,7]-U[2,7]==4 and U[2,7]==46 and U[0,7]==50
assert np.allclose(P[:,0,:],P[:,18,:])
assert list(P[:,2,1].reshape(5,12).sum(1)-P[:,0,1].reshape(5,12).sum(1))==[226,437,0,0,31]
assert h.loc[h.EV_IV<=0,'neto'].sum()==-201 and h.rescate.sum()==21
assert h.loc[h.rescate&(h.EV_IV>0),'neto'].sum()==1397
assert all(df==0 for df in ch.delta_iguales)
print("Control B y cohortes OK")

