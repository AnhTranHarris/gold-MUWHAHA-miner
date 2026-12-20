"""Exact frozen-model inference and chronological cash/landmark QC."""
import sys,pathlib,numpy as np,json,hashlib,lightgbm as lgb
D=pathlib.Path(sys.argv[1]);R=D/'original_plerci'
dt=np.dtype([('meta','<i8',5),('x','<f4',125),('p','<f4',65)])
def mdl(p,x,leaf=False):
 return lgb.Booster(model_file=str(R/p)).predict(x,pred_leaf=leaf,num_threads=1)
def score(stem,offset):
 z=np.fromfile(stem+'.plerci',dt);X=z['x'];meta=z['meta'];p=np.zeros_like(z['p']);role=np.where(meta[:,4]>=6,3,np.where(np.isin(meta[:,4],[0,5]),0,np.where(meta[:,4]==1,1,2)))
 for r in range(4):
  for s in range(2):
   ix=np.flatnonzero((role==r)&(meta[:,2]==s));x=X[ix,:83];base=f'plerci/shock_m09_r{r}_s{s}'
   if not len(ix):continue
   for k in range(2):p[ix,k]=mdl(base+f'_head{k}.txt',x)
   le=mdl(base+'_partition.txt',x,True);pr=np.zeros((len(ix),46),'f4')
   with np.load(R/(base+'_leaf.npz')) as t:
    for k in range(le.shape[1]):pr+=t[str(k)][le[:,k]]/le.shape[1]
   p[ix,2:48]=pr
 with np.load(R/'plerci_next/m09_leaves.npz') as t:
  for k in range(3):
   le=mdl(f'plerci_next/m09_partition{k}.txt',X[:,:83],True)
   for j in range(le.shape[1]):p[:,48:60]+=t[f'{k}_{j}'][le[:,j]]/(3*le.shape[1])
 probs=np.zeros((len(X),16),'f4');branch={0:np.ones(len(X),'f4')}
 for d in range(3):
  nxt={}
  for c,w in branch.items():
   v=mdl(f'plerci_seq/m09_transition{d}.txt',np.column_stack([X,np.full(len(X),c,'f4')])).astype('f4');probs[:,c]=w*v[:,0]
   if d==0:probs[:,15]=w*v[:,3]
   for j in (0,1):
    child=2*c+1+j
    if d==2:probs[:,child]=w*v[:,j+1]
    else:nxt[child]=w*v[:,j+1]
  branch=nxt
 joint=np.column_stack([mdl(f'plerci_seq/m09_joint_head{k}.txt',np.column_stack([X,probs])).astype('f4') for k in range(3)])
 p[:,60:62]=joint[:,:2];p[:,62:65]=np.maximum(0,np.maximum(0,joint[:,2])[:,None]+p[:,51:54]-p[:,51:54].mean(1)[:,None])
 delta=np.abs(p-z['p']);assert np.allclose(p,z['p'],rtol=1e-6,atol=1e-6),delta.max()
 # Check the protected reserve-rich controller's arithmetic on every event.
 def decisions(v):
  r=v.copy();r[:,0]=v[:,60];r[:,1]=v[:,61];r[:,51:54]=v[:,62:65]
  # Cast to float64 for original engine arithmetic; float sum in its average.
  avgU=(r[:,48]+r[:,49]+r[:,50]).astype('f8')/3;avgG=(r[:,57]+r[:,58]+r[:,59]).astype('f8')/3
  dg=r[:,57:60]-avgG[:,None];dl=r[:,48:51]-avgU[:,None]-dg;util=np.min(r[:,0:1]+dg+(5.429648837610772*r[:,1:2].astype('f8')+dl)-r[:,51:54],axis=1)
  return (r[:,1]>0)&(util>0)
 assert np.array_equal(decisions(p),decisions(z['p']))
 q=np.memmap(D.parent/'tl_range05_scratch/raw/month09.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[offset:offset+90000]
 pred=np.fromfile(stem+'.pred','<i8').reshape(-1,6);o=np.fromfile(stem+'.orders','<i8').reshape(-1,17);f=np.repeat(pred[:,0]+1,2);s=np.tile([0,1],len(pred));u=o[:,14]>0;j=o[u,1];ff=f[u];ss=s[u]
 assert np.all(j>ff);net=np.where(ss,q['b'][ff]-q['a'][j]-2,q['b'][j]-q['a'][ff]-2);assert np.array_equal(net*o[u,16],o[u,5]);assert np.all(o[u,16]==1);assert np.all(j[0:-1]<=ff[1:]);assert np.array_equal(o[u,4],q['t'][j]);assert o[u,5].sum()==round(np.fromfile(stem+'.account','<f8',count=1)[0]-50000)
 assert np.all(meta[:,3]>meta[:,1]);assert np.array_equal(meta[:,1],f[meta[:,0]]);assert np.array_equal(meta[:,2],s[meta[:,0]])
 return {'rows':len(z),'float_coordinates':int(p.size),'max_abs_difference':float(delta.max()),'exact_coords':int(np.count_nonzero(delta==0)),'reserve_rich_decisions_exact':len(p),'cash_records':int(u.sum()),'single_position':True}
results={}
for stem,offset in [('active90k',5015135),('alternate90k',2504010)]:
 results[stem]=score(stem,offset)
print(json.dumps(results,indent=2));pathlib.Path('model_qc.json').write_text(json.dumps(results,indent=2))
