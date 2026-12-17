"""LN29: bounded hierarchical discovery on immutable LN27/28 caches. Fill times and ledger labels are offline only."""
import sys,os,json,hashlib,zipfile,time
from pathlib import Path
P=Path(__file__).resolve().parent; R=P/'results'; W=P/'work'; L=P.parent/'LN27'; B=P.parent/'LN28';sys.path.insert(0,str(L))
from contextual import Context
from admission import scores,load,target,match,timing,calblock,fitmask,sha,DAY,np,pd,nb,lgb
M=range(5,10); SIDES=np.array([1,-1],dtype='i1'); BASES=['role_primary','primary','preservation','role_subsequent']; GIDX=np.array([0,1,2,3,6,7,8,9,10,11,12,13,14,15,16,20,21,22,23,24,28,29,30,31,32,36,37,38,39,40,44,45,46,47,48,68,69,70,71,72,73,74,75,76,77,78,79]); OLD=np.dtype([('t','<i8'),('f','<i8'),('flags','i1',(5,)),('p','<f4',(2,3)),('prior','<f4',(2,)),('role','<f4')]);D=np.dtype([('t','<i8'),('f','<i8'),('flags','i1',(5,)),('old','i1'),('gate','<f4'),('p','<f4',(2,3))]);PARAM=dict(objective='binary',learning_rate=.11,num_leaves=23,max_depth=6,min_data_in_leaf=150,max_bin=63,num_threads=4,verbosity=-1,seed=2901,lambda_l2=6,deterministic=True,force_col_wise=True)
def gx(b,f,ix):
 t=b['t'][ix];p=b['p'][ix];v=[f['x'][ix][:,GIDX],p]
 for dt in (1000,4000):
  j=np.searchsorted(b['t'],t-dt,side='right')-1;ok=j>=0;j=np.maximum(j,0);q=b['p'][j].copy();q[~ok]=0;v.append(p-q)
 return np.ascontiguousarray(np.column_stack(v),dtype='f4')
def fitok(t,f):return fitmask(t,f)&(t%DAY<DAY-10000)
def calok(t,f):return calblock(t)&calblock(f)&(t%DAY<DAY-10000)
def label(f,a,s=None):
 z=np.arange(len(a)) if s is None else np.flatnonzero(a[:,4]==s);tt=a[z,2];j=np.searchsorted(tt,f);j0=np.maximum(j-1,0);j1=np.minimum(j,len(tt)-1);j=np.where(abs(tt[j0]-f)<=abs(tt[j1]-f),j0,j1);return abs(tt[j]-f)<=1000,z[j]
def export(mod,name):
 d=mod.dump_model();rows=[f"{d['num_class']} {len(d['tree_info'])}"]
 for tr in d['tree_info']:
  nodes=[]
  def rec(n):
   j=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[j]=(-1,0,0,1,n['leaf_value'])
   else:
    l=rec(n['left_child']);r=rec(n['right_child']);nodes[j]=(n['split_feature'],l,r,int(n['default_left']),n['threshold'])
   return j
  rec(tr['tree_structure']);rows.append(str(len(nodes)));rows.extend(' '.join(map(str,z)) for z in nodes)
 (R/(name+'.txt')).write_text('\n'.join(rows)+'\n');mod.save_model(str(R/(name+'.lgb')))
def verify():
 pins={};n=0
 for parent,folder in [('LN28_COMPETITIVE_OPPORTUNITY_PRESERVATION_20261126.zip',B),('LN27_PREDICTIVE_OPPORTUNITY_GENERATION_20261126.zip',L)]:
  path=P.parent/parent;pins[parent]=sha(path)
  with zipfile.ZipFile(path) as z:
   man=json.loads(z.read('MANIFEST.json'));assert z.testzip() is None
   for k,v in man.items():assert hashlib.sha256(z.read(k)).hexdigest()==v and sha(folder/k)==v
   n+=len(man)
 upstream=json.loads((B/'results/source_pins.json').read_text())
 for k,v in upstream.items():
  q=P.parent/k
  if q.exists():assert sha(q)==v;pins[k]=v
 for m in range(1,10):
  for q in [L/'work'/f'features{m:02}.bin',L/'work'/f'scores{m:02}.bin',P.parent/'LN_FULL_RECONSTRUCTION'/f'target{m:02}.txt']:
   k=str(q.relative_to(P.parent));pins[k]=pins.get(k) or sha(q)
 for m in M:
  for q in [B/'work'/f'm{m:02}.bin']+[B/'results'/f'{n}_{m:02}.csv.gz' for n in BASES]+[L/'results'/f'LN27_balanced_{m:02}.csv.gz']:
   pins[str(q.relative_to(P.parent))]=sha(q)
 for q in P.parent.glob('R9_*OUTCOME*20261122.zip'):pins[q.name]=sha(q)
 (R/'source_pins.json').write_text(json.dumps(pins,indent=2));print('verified',n,'manifest entries',len(pins),'pins',flush=True)
def fitgate():
 rng=np.random.default_rng(2901);xs=[];ys=[];ws=[];stats=[]
 for m in range(1,10):
  b=scores(m);f=load(m);a,_=target(m);hit,_=label(b['fill'],a);pr=np.where(hit,.14,.007);z=fitok(b['t'],b['fill'])&((b['mask']&3)>0)&(rng.random(len(b))<pr);ix=np.flatnonzero(z);xs.append(gx(b,f,ix));ys.append(hit[ix]);ws.append((1/pr[ix]).astype('f4'));stats.append([m,len(ix),int(hit[ix].sum())]);print('gate fit',stats[-1],flush=True)
 x=np.concatenate(xs);y=np.concatenate(ys);w=np.concatenate(ws);mod=lgb.train(dict(PARAM,num_leaves=15,max_depth=4),lgb.Dataset(x,label=y,weight=w),num_boost_round=24);export(mod,'gate');(R/'gate_fit.json').write_text(json.dumps(dict(rows=len(y),features=x.shape[1],stats=stats,trees=mod.num_trees()),indent=2));print('gate fitted',len(y),flush=True)
def baselines(m,b):
 ps=[pd.read_csv(B/'results'/f'{n}_{m:02}.csv.gz') for n in BASES]+[pd.read_csv(L/'results'/f'LN27_balanced_{m:02}.csv.gz')];flags=np.zeros((len(b),len(ps)),dtype='i1');a,leg=target(m);hits=[]
 for k,d in enumerate(ps):
  t=d.decision_time_msc.to_numpy('i8');i=np.searchsorted(b['t'],t);assert np.array_equal(b['t'][i],t) and np.array_equal(b['fill'][i],d.fill_time_msc);flags[i,k]=d.side.to_numpy('i1');h,_=match(d.fill_time_msc.to_numpy('i8'),d.side.to_numpy('i1'),a);hits.append(h)
 old=np.fromfile(B/'work'/f'm{m:02}.bin',OLD);ix=np.searchsorted(b['t'],old['t']);assert np.array_equal(b['t'][ix],old['t']);om=np.zeros(len(b),'?');om[ix]=True
 return flags,ps,a,leg,np.array(hits),om
def build_gate(m):
 b=scores(m);f=load(m);mod=lgb.Booster(model_file=str(R/'gate.lgb'));g=np.empty(len(b),'f4');t0=time.monotonic()
 for lo in range(0,len(b),100000):
  ix=np.arange(lo,min(lo+100000,len(b)));g[ix]=mod.predict(gx(b,f,ix),num_threads=4)
 np.save(W/f'gate{m:02}.npy',g);print('gate scored',m,len(b),round(time.monotonic()-t0,1),flush=True)
def choose_gate():
 q=np.concatenate([np.load(W/f'gate{m:02}.npy',mmap_mode='r')[calok(scores(m)['t'],scores(m)['fill'])][::12] for m in M]);ths=np.quantile(q,[.88,.90,.92,.94,.96,.98]);rows=[]
 for m in M:
  b=scores(m);g=np.load(W/f'gate{m:02}.npy',mmap_mode='r');flags,ps,a,leg,hits,old=baselines(m,b);forced=(flags!=0).any(1)|old;valid=(b['mask']&3)>0;cal=calok(b['t'],b['fill']);ref=a[calblock(a[:,2])&(a[:,2]%DAY<DAY-10000),2];base=forced&cal
  for th in ths:
   k=(forced|((g>=th)&valid))&cal;rows.append(dict(month=m,threshold=float(th),candidates=int(k.sum()),old=int(base.sum()),ceiling=int(timing(b['fill'][k],ref)),old_ceiling=int(timing(b['fill'][base],ref)),ledger=len(ref)))
 d=pd.DataFrame(rows);d.to_csv(R/'gate_calibration.csv',index=False);s=d.groupby('threshold').sum(numeric_only=True);s['ratio']=s.candidates/s.old;s['reach']=s.ceiling/s.ledger;print(s.to_string(),flush=True)
 feasible=s[s.ratio<=2.25];th=float(feasible.reach.idxmax() if len(feasible) else s.ratio.idxmin());(R/'gate_selected.json').write_text(json.dumps(dict(threshold=th,budget_ratio=2.25,calibration_ratio=float(s.loc[th,'ratio']),calibration_reach=float(s.loc[th,'reach'])),indent=2));print('selected gate',th,flush=True)
class Month:
 def __init__(self,m):
  self.m=m;self.c=Context(m);self.b=self.c.b;self.t=self.b['t'];self.f=self.b['fill'];self.g=np.load(W/f'gate{m:02}.npy',mmap_mode='r');self.flags,self.ps,self.ref,self.leg,self.hits,self.old=baselines(m,self.b);self.union=self.hits.any(0);self.ages=[self.t[self.flags[:,k]!=0] for k in range(5)];self.sides=[self.flags[self.flags[:,k]!=0,k] for k in range(5)];self.forced=self.old|(self.flags!=0).any(1);th=json.loads((R/'gate_selected.json').read_text())['threshold'];self.keep=np.flatnonzero(self.forced|((self.g>=th)&((self.b['mask']&3)>0)))
 def x(self,ix,side):
  t=self.t[ix];p=self.b['p'][ix];side=np.broadcast_to(side,len(ix));s=(side<0).astype('i8');ar=np.arange(len(ix));parts=[self.c.x(ix),self.flags[ix]*side[:,None],side[:,None],self.g[ix,None],self.old[ix,None],np.column_stack([p[ar,s],p[ar,1-s],p[ar,s+2],p[ar,3-s]])]
  for dt in (1000,4000):
   j=np.searchsorted(self.t,t-dt,side='right')-1;ok=j>=0;j=np.maximum(j,0);q=self.b['p'][j].copy();q[~ok]=0;parts.append(np.column_stack([p[ar,s]-q[ar,s],p[ar,1-s]-q[ar,1-s],p[ar,s+2]-q[ar,s+2]]))
  for tt,ds in zip(self.ages,self.sides):
   j=np.searchsorted(tt,t,side='left')-1;ok=j>=0;j=np.maximum(j,0);parts.append(np.column_stack([np.log1p(np.where(ok,(t-tt[j])/1000.,60)),np.where(ok,ds[j]*side,0)]))
  x=np.ascontiguousarray(np.column_stack(parts),dtype='f4');assert np.isfinite(x).all();return x
 def labels(self,ix,s):
  h,i=label(self.f[ix],self.ref,s);return h,h&~self.union[i],h&(self.leg[i]>1)
def fitdeep():
 rng=np.random.default_rng(2902);xs=[];ys=[];ns=[];ss=[];ws=[];stats=[]
 for m in M:
  c=Month(m);i=c.keep;eligible=fitok(c.t[i],c.f[i]);
  for side in SIDES:
   y,n,s=c.labels(i,side);flag=c.flags[i,0]==side;pr=np.where(flag,.8,np.where(y,.5,.06));z=eligible&(rng.random(len(i))<pr);ix=i[z];xs.append(c.x(ix,side));ys.append(y[z]);ns.append(n[z]);ss.append(s[z]);ws.append((1/pr[z]).astype('f4'));stats.append([m,int(side),len(ix),int(y[z].sum()),int(n[z].sum())]);print('deep fit',stats[-1],flush=True)
 x=np.concatenate(xs);y=np.concatenate(ys);n=np.concatenate(ns);s=np.concatenate(ss);w=np.concatenate(ws);del xs,ys,ns,ss,ws
 for name,l,rounds in [('correct',y,40),('novel',n,24),('subsequent',s,24)]:
  mod=lgb.train(dict(PARAM,seed=2902),lgb.Dataset(x,label=l,weight=w),num_boost_round=rounds);export(mod,name);print('deep fitted',name,flush=True)
 (R/'deep_fit.json').write_text(json.dumps(dict(rows=len(y),features=x.shape[1],stats=stats,trees=88),indent=2))
def scoredeep(m):
 c=Month(m);ix=c.keep;out=np.zeros(len(ix),D);out['t']=c.t[ix];out['f']=c.f[ix];out['flags']=c.flags[ix];out['old']=c.old[ix];out['gate']=c.g[ix];models=[lgb.Booster(model_file=str(R/(n+'.lgb'))) for n in ('correct','novel','subsequent')]
 for a,s in enumerate(SIDES):
  for lo in range(0,len(ix),50000):
   hi=min(len(ix),lo+50000);x=c.x(ix[lo:hi],s);out['p'][lo:hi,a]=np.column_stack([md.predict(x,num_threads=4) for md in models])
 out.tofile(W/f'deep{m:02}.bin');ref=c.ref[:,2];r=dict(month=m,raw=len(c.b),old=int(c.old.sum()),forced=int(c.forced.sum()),selected=len(ix),old_ceiling=int(timing(c.f[c.old],ref)),selected_ceiling=int(timing(out['f'],ref)),ledger=len(ref));(R/f'coverage{m:02}.json').write_text(json.dumps(r,indent=2));print('deep scored',r,flush=True)
if __name__=='__main__':
 cmd=sys.argv[1]
 if cmd=='gatefit':verify();fitgate()
 elif cmd=='gatescore':
  for m in M:build_gate(m)
 elif cmd=='choose':choose_gate()
 elif cmd=='deepfit':fitdeep()
 elif cmd=='deepscore':
  for m in M:scoredeep(m)
