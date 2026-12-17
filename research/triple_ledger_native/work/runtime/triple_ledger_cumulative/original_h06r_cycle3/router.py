import os,sys,pathlib,json,hashlib
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'H06R'));import research as R
import numpy as np,pandas as pd,ctypes as C
P=C.c_void_p;I=C.c_int;lib=C.CDLL(str(D/'context.so'));lib.context.argtypes=[P,P,P,I,P];lib.path.argtypes=[P,I,P,P,P,I,I,P];lib.equity.argtypes=[P,P,P,P,I,I,P];ptr=lambda a:a.ctypes.data
CONFIGS=R.CONFIGS+[R.STRESS];NA=R.NA

def load(m,c,q):
 a=R.load_entries(m,c);f=a['fill_ordinal'].copy();s=a['side'].copy();assert np.array_equal(q['t'][f],a['fill_ms']) and np.array_equal(q['b'][f],a['fill_bid_cents']) and np.array_equal(q['a'][f],a['fill_ask_cents']);x=np.empty((len(f),32),'f4');lib.context(ptr(q),ptr(f),ptr(s),len(f),ptr(x));a1=np.load(D.parent/'H06R'/f'decisions_{m}.npz');a2=np.load(D.parent/'H06R2'/f'decisions_{m}.npz');names=['reference','q_harvest','q_survive','q_expand','q_recover','q_cash','q_risk'];r=[a2[c+'_'+k] for k in names]
 if c!=R.STRESS:
  names+=['harvest','tick_early'];r+=[a1[c+'_'+k] for k in ['harvest','tick_early']]
 return f,s,x,names,np.ascontiguousarray(np.column_stack(r),'i4')

def basis(x):
 x=np.tanh(np.clip(x,-10,10)).astype('f4');return np.column_stack([x,x[:,1:26]**2,x[:,2:20:3]*x[:,3:20:3],x[:,2:20:3]*x[:,1:2],x[:,2:20:3]*x[:,5:6],x[:,20:22]*x[:,8:9]])
def groups(q,f,s,x):
 # label-free entry-decision context: side, 4h clock sector, spread regime, signed 5s/30s and 5m movement.
 sec=(q['t'][f-1]%86400000)//14400000;sp=np.digitize(q['a'][f-1]-q['b'][f-1],[15,30,60]);flow=(x[:,8]>0).astype(int);trend=(x[:,11]>0).astype(int);htf=(x[:,14]>0).astype(int);return (s*6+sec).astype('i4'),(((((s*6+sec)*4+sp)*2+flow)*2+trend)*2+htf).astype('i4')
def realized(q,gap,f,s,r):
 val=[];known=[]
 for lat in [0,250]:
  z=[R.grade(q,gap,f,s,r[:,j],lat)[:2] for j in range(r.shape[1])];val.append(np.column_stack([v for v,k in z]));known.append(np.column_stack([k for v,k in z]));returner=0
 return np.stack(val),np.stack(known)

def ridge(x,y):
 m=x.T@x;m.flat[::len(m)+1]+=max(25,len(x)*.006);return np.linalg.solve(m,x.T@y).astype('f4')

def train(q,f,s,x,r,days,fit,vs,ks):
 A=r.shape[1];z=basis(x);co=np.zeros((2,A,z.shape[1],4),'f4');ctx=np.zeros((384,A,4),'f4');broad,full=groups(q,f,s,x);counts=[]
 for j in range(1,A):
  # Paired nominal/latency cash and severe loss difference on common resolved paths only.
  v=vs[:,:,j]-vs[:,:,0];risk=((vs[0,:,j]<=-500).astype('f4')-(vs[0,:,0]<=-500));known=(ks[:,:,j]&ks[:,:,0]).all(axis=0);targets=np.column_stack([np.clip(v[0],-1500,1500),np.clip(v[1],-1500,1500),risk,((ks[:, :, 0]&~ks[:,:,j]).any(axis=0)).astype('f4')]).astype('f4');ok=fit&known
  for side in [0,1]:
   u=ok&(s==side);counts.append((j,side,int(u.sum())))
   if u.sum()>=100:co[side,j]=ridge(z[u],targets[u]);# unknown loss head separately including missing paths
   uu=fit&(s==side)
   if uu.sum()>=100:co[side,j,:,3]=ridge(z[uu],targets[uu,3])
  for k in range(4):
   u=ok if k<3 else fit;N=np.bincount(full[u],minlength=384);S=np.bincount(full[u],weights=targets[u,k],minlength=384);bn=np.bincount(broad[u],minlength=12);bs=np.bincount(broad[u],weights=targets[u,k],minlength=12);parent=(bs/(bn+100))[np.arange(384)//32];ctx[:,j,k]=(S+150*parent)/(N+150)
 return co,ctx,counts

def scores(q,f,s,x,co,ctx):
 z=basis(x);_,full=groups(q,f,s,x);a=np.zeros((len(f),co.shape[1],4),'f4');
 for side in [0,1]:
  ii=np.flatnonzero(s==side);a[ii]=np.einsum('nf,afh->nah',z[ii],co[side],optimize=True)
 b=ctx[full];out={}
 for name,v in [('nonlinear',a),('hierarchical',b),('cooperative',.65*a+.35*b)]:
  out[name]=np.minimum(v[:,:,0],v[:,:,1])-30*np.maximum(v[:,:,2],0)-200*np.maximum(v[:,:,3],0);out[name][:,0]=0
 return out

def choose(r,p,th):
 idx=p.argmax(axis=1);score=p[np.arange(len(p)),idx];idx=np.where(score>th,idx,0);return r[np.arange(len(r)),idx],idx

def calibrate(r,vs,ks,days,split,pr):
 th={k:1e9 for k in pr};cal=[];va=days>=split;ud=np.unique(days[va]);ii=np.arange(len(r))
 for name,p in pr.items():
  best=0
  for v in [0,1,2,5,10,20,40,80]:
   rr,a=choose(r,p,v);changed=va&(rr!=r[:,0]);stats=[]
   for l in [0,1]:
    c=vs[l,ii,a];k=ks[l,ii,a];b=vs[l,:,0];bk=ks[l,:,0];common=changed&k&bk;diff=c[common]-b[common];daily=np.array([diff[days[common]==d].sum() for d in ud]);lcb=float(daily.mean()-daily.std(ddof=1)/np.sqrt(len(daily))) if len(ud)>1 else -1e9;stats.append((int(common.sum()),int(diff.sum()),int((changed&bk&~k).sum()),lcb))
   cal.append((name,v,*stats[0],*stats[1]));worst=min(stats[0][1],stats[1][1]);
   if all(t[0]>=30 and t[2]==0 and t[3]>0 for t in stats) and worst>best:best=worst;th[name]=v
 return th,cal

def score(q,gap,f,s,r,names,m,c):
 rows=[];exposure=[];base=r[:,0];week=(q['t'][f]//86400000+3)//7
 for j,name in enumerate(names):
  rr=np.ascontiguousarray(r[:,j],'i4');out=np.empty((len(f),5),'i4');lib.path(ptr(q),len(q),ptr(f),ptr(s),ptr(rr),len(f),0,ptr(out));v,k,e=R.grade(q,gap,f,s,rr);assert np.array_equal(k,out[:,4].astype(bool)) and np.array_equal(v[k],out[k,0]) and np.array_equal(e[k],out[k,3]);bv,bk,_=R.grade(q,gap,f,s,base);b250,bk250,_=R.grade(q,gap,f,s,base,250);v250,k250,_=R.grade(q,gap,f,s,rr,250)
  for sd in [-1,0,1]:
   mask=np.ones(len(f),bool) if sd<0 else s==sd;z=mask&k;common=z&bk;cs=mask&k250&bk250;rows.append(dict(month=m,config=c,policy=name,side=sd,n=int(mask.sum()),known=int(z.sum()),wins=int((z&(v>0)).sum()),net_cents=int(v[z].sum()),delta_cents=int((v[common]-bv[common]).sum()),common=int(common.sum()),lost_known=int((mask&bk&~k).sum()),new_known=int((mask&~bk&k).sum()),stress_delta=int((v250[cs]-b250[cs]).sum()),stress_lost_known=int((mask&bk250&~k250).sum()),changed=int((mask&(rr!=base)).sum()),loss5=int((z&(v<=-500)).sum()),mae_cents=int(out[z,2].sum()),mfe_cents=int(out[z,1].sum()),adverse5=int((z&(out[:,2]<=-500)).sum())))
  # Weekly isolated exposure episodes. Mark ALL known exits in the certified prefix before the first unresolved entry.
  # Censor is retrospective evidence accounting, NOT an entry filter or a tradable risk gate.
  for w in np.unique(week):
   ix=np.flatnonzero(week==w);bad=ix[~k[ix]];cutoff=int(f[bad[0]]) if len(bad) else len(q);ix2=ix[f[ix]<cutoff];a=np.zeros(6,'i8');a[4]=-1
   if len(ix2):
    ff=f[ix2].copy();ss=s[ix2].copy();ee=out[ix2,3].copy();lib.equity(ptr(q),ptr(ff),ptr(ss),ptr(ee),len(ix2),cutoff,ptr(a))
   exposure.append(dict(month=m,config=c,policy=name,week=int(w),entries=len(ix),unknown=int((~k[ix]).sum()),prefix_entries=len(ix2),closed=int(a[3]),prefix_cash_cents=int(a[0]),prefix_min_equity_delta_cents=int(a[1]),prefix_max_drawdown_cents=int(a[2]),breach100=int(a[1]<=-10000),breach60=int(a[1]<=-6000),breach500=int(a[1]<=-50000),censored=int(len(bad)>0)))
 return rows,exposure

def run(m):
 q=R.raw(m);gap=np.zeros(len(q),'i4');gap[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');rows=[];expo=[];cal=[];counts=[];save={};model={};thresholds={}
 qp=R.raw(m-1) if m>1 else None
 if m>1:gp=np.zeros(len(qp),'i4');gp[1:]=np.cumsum(np.diff(qp['t'])>2000,dtype='i4')
 for c in CONFIGS:
  f,s,x,names,r=load(m,c,q);pnames=['reference','q_harvest','q_survive','q_cash','q_risk']+(['harvest'] if c!=R.STRESS else []);out=[r[:,names.index(k)] for k in pnames]
  if m>1:
   fp,sp,xp,npnames,rp=load(m-1,c,qp);assert npnames==names;days=qp['t'][fp]//86400000;ud=np.unique(days);split=ud[max(1,int(.65*len(ud)))];fit=qp['t'][fp]<split*86400000-30000;vs,ks=realized(qp,gp,fp,sp,rp);co,ctx,cnt=train(qp,fp,sp,xp,rp,days,fit,vs,ks);pp=scores(qp,fp,sp,xp,co,ctx);th,cl=calibrate(rp,vs,ks,days,split,pp);p=scores(q,f,s,x,co,ctx);model[c+'_co']=co;model[c+'_ctx']=ctx;thresholds[c]=th;counts += [(m,c,*a) for a in cnt];cal += [(m,c,*a) for a in cl]
   for name in p:
    rr,aa=choose(r,p[name],th[name]);pnames.append('router_'+name);out.append(rr);save[c+'_'+name+'_route']=aa.astype('i1')
   # Physical prefix test of pre-entry context, including the full 15-minute history features.
   ix=np.sort(np.random.default_rng(m+30).choice(len(f),min(1000,len(f)),False));cut=int(f[ix[-1]]);z=np.empty((len(ix),32),'f4');ff=f[ix].copy();ss=s[ix].copy();qt=q[:cut];lib.context(ptr(qt),ptr(ff),ptr(ss),len(ix),ptr(z));assert np.array_equal(z,x[ix]);
  else:
   for name in ['nonlinear','hierarchical','cooperative']:pnames.append('router_'+name);out.append(r[:,0].copy());save[c+'_'+name+'_route']=np.zeros(len(f),'i1')
  rr=np.ascontiguousarray(np.column_stack(out),'i4');a,b=score(q,gap,f,s,rr,pnames,m,c);rows+=a;expo+=b;save.update({c+'_'+k:rr[:,j] for j,k in enumerate(pnames)});print('router',m,c,len(f),flush=True)
 files={f'month_{m}.csv':pd.DataFrame(rows),f'equity_{m}.csv':pd.DataFrame(expo),f'cal_{m}.csv':pd.DataFrame(cal,columns=['month','config','router','threshold','n0','delta0','unknown0','lcb0','n250','delta250','unknown250','lcb250']),f'fit_{m}.csv':pd.DataFrame(counts,columns=['month','config','candidate','side','n'])}
 for fn,df in files.items():df.to_csv(D/fn,index=False)
 np.savez_compressed(D/f'decisions_{m}.npz',**save);np.savez_compressed(D/f'models_{m}.npz',**model);(D/f'thresholds_{m}.json').write_text(json.dumps(thresholds,indent=2));names=list(files)+[f'decisions_{m}.npz',f'models_{m}.npz',f'thresholds_{m}.json'];(D/f'completed_{m}.json').write_text(json.dumps({'month':m,'files':{n:R.sha(D/n) for n in names}},indent=2));print('completed router',m,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
