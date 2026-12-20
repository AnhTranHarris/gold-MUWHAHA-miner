"""Paired original-model reference, engineering only. No future labels used to score forecasts."""
from pathlib import Path
import numpy as np,sys,struct,json,os
root=Path(sys.argv[1]).resolve(); alternate=len(sys.argv)>2; stem='alternate90k' if alternate else 'sep90k'; offset=2504010 if alternate else 5015135
os.environ.update(DDEI_WORK=str(root/'original_hft'),H06_WORK=str(root/'original_hft'),OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
sys.path.insert(0,str(root/'original_hft/HFT09'))
import run09 as M
import progress08 # original 90-coordinate progression source, not 88-coordinate hierarchy
A=M.A7;S=M.U.S7
def records(name):
 raw=Path(name).read_bytes();o=0;rows=[]
 while o<len(raw):
  h=struct.unpack_from('<7i',raw,o);o+=28;typ,id,f,s,j,nx,ng=h
  x=np.frombuffer(raw,'<f4',nx,o).copy();o+=4*nx;g=np.frombuffer(raw,'<f4',ng,o).copy();o+=4*ng
  n,tr=struct.unpack_from('<2i',raw,o);o+=8
  fixed=np.frombuffer(raw,'i1',4,o);o+=4
  act=np.frombuffer(raw,'i1',70,o)[:n];o+=70
  pred=np.frombuffer(raw,'<f4',210,o)[:3*n].reshape(-1,3);o+=840
  score=np.frombuffer(raw,'<f4',13,o);o+=52
  pred9=np.frombuffer(raw,'<f4',13,o);o+=52
  mask=np.frombuffer(raw,'u1',13,o);o+=13
  rows.append((h,x,g,tr,fixed,act,pred,score,pred9,mask))
 assert o==len(raw)
 return rows
r=records(stem+'.hft');r7=[a for a in r if a[0][0]==7];r9=[a for a in r if a[0][0]==9]
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);q=np.memmap(root/'../tl_range05_scratch/raw/month09.bin',Q,'r',offset=offset*16,shape=(90000,))
pre=A.prefix(q);mod=dict(np.load(root/'original_hft/HFT07/model_9.npz'));pm=dict(np.load(root/'original_hft/HFT07/persist_model_9.npz'));m9=dict(np.load(root/'original_hft/HFT09/model_9.npz'))
f=np.array([a[0][2] for a in r7],'i4');s=np.array([a[0][3] for a in r7],'i1');j=np.array([a[0][4] for a in r7],'i4')
ids,first,back=np.unique(f,return_index=True,return_inverse=True)
z0=A.P.H.extract(q,ids,s[first],False);rows=z0['off'][back]+j-f-1;assert np.array_equal(z0['o'][rows],j-f)
x=z0['x'][rows];x_native=np.array([a[1] for a in r7]);np.testing.assert_array_equal(x_native,x)
g=np.empty((len(j),20),'f4');now=q['t'][j];sg=1-2*s
for k,w in enumerate([7000,14000,45000,180000]):
 l=np.maximum(pre[2][j],np.searchsorted(q['t'],now-w,'left'));d=sg*.005*(q['b'][j].astype('f8')+q['a'][j]-q['b'][l]-q['a'][l]);p=pre[0][j]-pre[0][l];v=pre[1][j]-pre[1][l];g[:,5*k:5*k+5]=np.column_stack([d,d/np.maximum(.01,p),p,np.sqrt(np.maximum(0,v)),(now-q['t'][l])/w])
np.testing.assert_array_equal(g,np.array([a[2] for a in r7]))
age=(q['t'][j]-q['t'][f]).astype('i4');gr=2*s+(x[:,0]>0);z=dict(x=x,age=age,gr=gr,geo7=g)
p,rp=A.predict(z,mod['teacher'],mod['2_co'],mod['2_ref'],2);p=A.apply(z,p,mod['2_tab']);pp=S.apply(z,S.predict(z,mod['teacher'],pm['co']),pm['tab']);p[:,:,1]=pp@np.array([.45,.35,.20],'f4')
target=np.r_[0,np.repeat([0,100,200,300,500],14)];hz=np.r_[0,np.tile([250,500,1000,2000,5000,10000,30000],10)]
mark=np.rint(x[:,0]*100).astype('i4');gain=p[:,:,0]-p[:,0:1,0];risk=.10*np.maximum(0,p[:,:,4]);s0=np.minimum(gain,p[:,:,0]-rp[:,None])-risk;s1=gain-risk
ok=(target[None,:]>=200)&(target[None,:]>mark[:,None]+10)&(p[:,:,3]>=.94)&(mark[:,None]>=50)&(age[:,None]<26250)&(np.minimum(hz[None,:],26500-age[:,None])>=250)
fixed=[];diff7=0;max7=0;bad=[]
for k,prev in enumerate([0,200,300,500]):
 sc=s0 if k==0 else s1;valid=ok&(target[None,:]>prev)&(sc>=.30)&(p[:,:,1]>=.35);fixed.append(np.where(valid.any(1),np.argmax(np.where(valid,sc,-1e10),1),0))
fixed=np.array(fixed).T
for i,a in enumerate(r7):
 ac=np.flatnonzero(ok[i]&(np.maximum(s0[i],s1[i])+.35001>=.30));orig=np.column_stack([s0[i,ac],s1[i,ac],p[i,ac,1]])
 if not np.array_equal(ac,a[5]) or not np.array_equal(fixed[i],a[4]):bad.append((i,ac.tolist(),a[5].tolist(),fixed[i].tolist(),a[4].tolist()));continue
 if len(ac):max7=max(max7,float(np.abs(orig-a[6]).max()))
 assert a[3]==int(np.sign(x[i,24])*3+np.sign(x[i,36]))
assert not bad, bad[:3]
if r9:
 f=np.array([a[0][2] for a in r9],'i4');s=np.array([a[0][3] for a in r9],'i1');j=np.array([a[0][4] for a in r9],'i4')
 z=M.U.scan(q,pre,f,s,j,j)
 np.testing.assert_array_equal(z['x'],np.array([a[1] for a in r9]))
 p,a,t=M.predict(z,m9['tc'],m9['co1'],m9['ac1'],m9['t1'],1)
 sc=a[:,:,0]-a[:,0:1,0]+.5*(a[:,:,2]-a[:,0:1,2])+.12*a[:,:,4]+.20*p[:,9:10]*np.maximum(0,t[:,0:1]-5)*(M.TARGET[None,:]>=500)
 mask=(np.arange(13)[None,:]>0)&(a[:,:,5]>=.94)&(z['x'][:,0:1]>=1)&(z['x'][:,0:1]<5)&((M.TARGET[None,:]==0)|(M.TARGET[None,:]>z['x'][:,0:1]*100+10))&(p[:,9:10]>=.15)
 np.testing.assert_array_equal(mask,np.array([a[9] for a in r9]))
 max9=float(max(np.abs(sc-np.array([a[7] for a in r9])).max(),np.abs(a[:,:,0]-np.array([a[8] for a in r9])).max()))
else:max9=None
assert max7<.0002 and (max9 is None or max9<.0002)
if not alternate:
 old=np.fromfile('../native_cooperation/sep90k.pred','<i8').reshape(-1,6);new=np.fromfile('sep90k.pred','<i8').reshape(-1,6);np.testing.assert_array_equal(old,new)
 for ext in ['pred','orders','account','actual_profit','loss','peer','r61','h06','hft','lifecycle']:
  assert Path(f'sep8k.{ext}').read_bytes()==Path(f'sep8k_repeat.{ext}').read_bytes(),ext
 short=records('sep8k.hft');assert short and len(short)==sum(a[0][4]<8000 for a in r)
 assert Path('sep90k.hft').read_bytes().startswith(Path('sep8k.hft').read_bytes())
 np.testing.assert_array_equal(np.fromfile('sep8k.pred','<i8').reshape(-1,6),new[new[:,0]<8000])
o=np.fromfile(stem+'.orders','<i8').reshape(-1,17);b=np.fromfile(stem+'.actual_profit','<i8').reshape(-1,23);l=np.fromfile(stem+'.loss','<i8').reshape(-1,23);np.testing.assert_array_equal(b[:,:13],l[:,:13])
life=np.fromfile(stem+'.lifecycle','<i8').reshape(-1,9);close=life[life[:,8]==2];np.testing.assert_array_equal(close[:,[1,3,4,7]],b[b[:,6]>=0][:,[0,6,7,8]])
assert np.all(o[o[:,0]==1,16]==1) and o[:,13].max()==1
rec=json.load(open(stem+'.json'));rec.update(h7_commitments=int(o[:,8].sum()),h9_contracts=int(np.count_nonzero(o[:,9])),h7_reference_frames=len(r7),h9_reference_frames=len(r9),h7_max_numeric_error=max7,h9_max_numeric_error=max9,reference_action_menu_exact=True,source_decisions_exact=None if alternate else len(new),chunk_invariance=None if alternate else True,prefix_invariance=None if alternate else True,full_system_approved=False,no_training=True)
Path('alternate_grade.json' if alternate else 'grade.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec,indent=2))
