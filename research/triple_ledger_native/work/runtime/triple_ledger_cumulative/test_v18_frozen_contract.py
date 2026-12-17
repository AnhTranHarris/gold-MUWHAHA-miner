import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,numpy as np,subprocess
from v18_source import OriginalV18,ROOT
from v17_source import OriginalV17
from verify_v18 import batch
r=OriginalV18();v=OriginalV17();a=np.load(ROOT/'v17_fixture_capture.npz');rows=a['rows'];p=a['parent'];subprocess.run([str(ROOT/'v18_morph_original'),str(ROOT/'v17_rows.rows'),str(ROOT/'quotes.bin'),str(ROOT/'v18_fixture.x'),str(ROOT/'v18_fixture.y')],check=True);x=np.fromfile(ROOT/'v18_fixture.x','f4').reshape(-1,96);Y=np.column_stack([rows['valid'],rows['y']]).astype('i4');rec=[]
for m in range(1,10):
 r.reset();g=v.static(m,a['geo'],a['top'],a['reg'],rows['pop']);Z,O,pr,cr=batch(r,m,rows,x,g,p);z=[];o=[];j=0
 for i,row in enumerate(rows):
  while j<i and rows['t'][j]+32000<=row['dt']:
   r.teach(j,Y[j]);j+=1
  t,b=r.received(m,i,int(row['dt']),int(row['t']),int(row['pop']),p[i],g[i],x[i]);z.append(t);o.append(b)
 z=np.asarray(z);o=np.asarray(o);np.testing.assert_allclose(z,Z,rtol=3e-5,atol=3e-5);np.testing.assert_array_equal(o,O);rec.append(dict(month=m,rows=len(z),static_coordinates=z.size,policy_coordinates=o.size,nondefault=int(np.count_nonzero(o!=np.repeat(p,23,axis=1))),max_abs_error=float(np.max(np.abs(z-Z)))));print(rec[-1],flush=True)
# Explicit carry fixture: source original batch functions span a month boundary; compare persistent state (no reset).
r.reset();n=len(rows);g=v.static(1,a['geo'],a['top'],a['reg'],rows['pop']);r2=np.concatenate([rows,rows.copy()]);delta=31*86400000;r2['dt'][n:]+=delta;r2['t'][n:]+=delta;xx=np.concatenate([x,x]);gg=np.concatenate([g,g]);pp=np.concatenate([p,p]);yy=np.concatenate([Y,Y]);zz,oo,_,_=batch(r,1,r2,xx,gg,pp);z=[];j=0
# Use month 1 frozen heads for both spans, isolate memory carry vs original batch code, then change month argument for slot reset only if desired separately.
for i,row in enumerate(r2):
 while j<i and r2['t'][j]+32000<=row['dt']:r.teach(j,yy[j]);j+=1
 t,b=r.received(1,i,int(row['dt']),int(row['t']),int(row['pop']),pp[i],gg[i],xx[i]);z.append(t)
z=np.asarray(z);np.testing.assert_allclose(z[:,493:570],zz[:,493:570],rtol=3e-5,atol=3e-5);print('carry',len(z),flush=True)
(ROOT/'v18_frozen_contract_receipt.json').write_text(json.dumps(dict(status='PASS',months=rec,carry_fixture_rows=len(z),scope='Independent frozen-bank fixtures on recorded January geometry; two shifted spans for continuous source-state decay parity, not later-month market replay',fit_called=False),indent=2)+'\n')
