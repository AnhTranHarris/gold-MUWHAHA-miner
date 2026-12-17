import numpy as np,pandas as pd,ctypes as C,sys,pathlib,os,json,hashlib
D=pathlib.Path(__file__).resolve().parent;B=D.parent;FZ=B/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(FZ));from load_entries import load_entries,Q
H=B/'HybridGate_H01_LIFECYCLE';raw=pathlib.Path(os.getenv('RAW_DIR','/tmp/aovl16/raw'));lib=C.CDLL(str(D/'refine.so'));ptr=lambda x:x.ctypes.data
lib.collect.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int];lib.collect.restype=C.c_int
lib.evaluate.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p]
F=44;Y=7;TH=np.array([0,.05,.10,.20,.35,.60]);K=90;names=['economic','risk','ordered','hold500','hold2000'];m=int(sys.argv[1]);
def load(m):
 q=np.memmap(raw/f'month{m:02}.bin',dtype=Q,mode='r');a=load_entries(m,'R99 broad');f=a['fill_ordinal'].copy();s=a['side'].copy();z=np.load(H/f'selective_decisions_{m:02}.npz');r=z['ridge_joint_request'].copy();timer=z['timer28_request'].copy();assert len(r)==len(f);return q,f,s,r,timer

def evaluate(q,f,s,r,co,en):
 out=np.empty((len(f),5,3,6),dtype='i2');lib.evaluate(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(co),ptr(en),ptr(out));return out

def gap(q):
 g=np.zeros(len(q),dtype='i4');g[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');return g

def grade(q,g,f,s,r):
 e=np.clip(f+r.astype('i4')+1,0,len(q)-1);v=np.where(s==0,q['b'][e]-q['a'][f]-2,q['b'][f]-q['a'][e]-2).astype('i8');known=(r>0)&(f+r.astype('i4')+1<len(q))&(q['t'][e]-q['t'][f]<=30000)&(g[e]==g[f]);v[~known]=0;return v,known,e
co=np.zeros((6,Y,F),np.float32);en=np.zeros((6,Y),np.int8);threshold=np.full((5,2,3),-1,np.int8);fit=[];cal=[]
if m>1:
 q,f,s,r,_=load(m-1);days=q['t'][f]//86400000;ds=np.unique(days);split=ds[max(1,int(len(ds)*.65))]*86400000
 tr=np.flatnonzero(q['t'][f]<split-30000)[::4];fc,sc,rc=f[tr].copy(),s[tr].copy(),r[tr].copy();cap=len(fc)*43;x=np.empty((cap,F),np.float32);y=np.empty((cap,Y),np.float32);grp=np.empty(cap,np.int8);kind=np.empty(cap,np.int8);times=np.empty(cap,np.int64);n=lib.collect(ptr(q),len(q),ptr(fc),ptr(sc),ptr(rc),len(fc),ptr(x),ptr(y),ptr(grp),ptr(kind),ptr(times),cap);assert n<cap;print('fit',m,n,flush=True);x=x[:n];y=y[:n];grp=grp[:n];kind=kind[:n];times=times[:n];assert (times<split-30000).all()
 for k in range(6):
  for j in range(Y):
   sel=(grp==k)&(y[:,j]>-99998)&(kind==(j>=5));N=int(sel.sum());fit.append(dict(month=m,side=k//3,state=k%3,head=j,rows=N,fit_end_ms=int(split-30000)))
   if N<200:continue
   xx=x[sel].astype('f8');yy=y[sel,j].astype('f8');yy=np.clip(yy,-10,10) if j in (0,1,5,6) else yy
   reg=np.eye(F)*max(12,N*.0005);reg[0,0]=.01;co[k,j]=np.linalg.solve(xx.T@xx+reg,xx.T@yy);en[k,j]=1
 del x,y,grp,kind,times
 ix=np.flatnonzero(q['t'][f]>=split)[::2];fc,sc,rc=f[ix].copy(),s[ix].copy(),r[ix].copy();cg=gap(q);cv,ck,_=grade(q,cg,fc,sc,rc);cd=q['t'][fc]//86400000;all_days=np.unique(cd);candidates=evaluate(q,fc,sc,rc,co,en)
 for k in range(5):
  for sd in range(2):
   for st in range(3):
    best=(0,-1,0,0.,0)
    for a in range(6):
     v=candidates[:,k,st,a];change=(v!=-1)&(sc==sd);rr=np.where(change,v,rc).astype('i2');vv,vk,_=grade(q,cg,fc,sc,rr);both=change&vk&ck;dd=vv[both]-cv[both];N=int(both.sum());days_change=len(np.unique(cd[both]));daily=np.array([dd[cd[both]==d].sum() for d in all_days]);lcb=float(daily.mean()-daily.std(ddof=1)/np.sqrt(len(daily))) if len(daily)>1 else -np.inf
     if N>=40 and days_change>=3 and lcb>0 and int((change&ck&~vk).sum())==0 and int(dd.sum())>best[0]:best=(int(dd.sum()),a,N,lcb,days_change)
    threshold[k,sd,st]=best[1];cal.append(dict(month=m,policy=names[k],side=sd,state=st,threshold=TH[best[1]] if best[1]>=0 else np.inf,cal_delta_cents=best[0],cal_common=best[2],daily_lcb_cents=best[3],cal_days=best[4]))
 del q,f,s,r,cg,candidates
q,f,s,r,timer=load(m);g=gap(q);cand=evaluate(q,f,s,r,co,en);save={'h01_reference':r.copy(),'timer28':timer.copy()};early=[];delay=[]
for k in range(5):
 by=[]
 for st in range(3):
  aa=threshold[k,s,st];col=cand[np.arange(len(f)),k,st,np.maximum(aa,0)];col=np.where(aa>=0,col,-1).astype('i2');by.append(col)
  if k==2:save['ordered_'+['initial','reclaim','positive'][st]]=np.where(col!=-1,col,r).astype('i2')
 z=np.stack(by,axis=1)
 if k<3:
  out=np.min(np.where(z>0,z,32767),axis=1);out=np.where(out!=32767,out,r).astype('i2');early.append(out);save[names[k]]=out
 else:
  has=(z!=-1).any(1);out=np.where(has,z[np.arange(len(f)),(z!=-1).argmax(1)],r).astype('i2');delay.append(out);save[names[k]]=out
for k in range(2):save['ordered_plus_'+names[k+3]]=np.where(early[2]!=r,early[2],delay[k]).astype('i2')
# Candidate offset -2 = elected hold but no observed request before horizon; -1 = no request.
base,bk,be=grade(q,g,f,s,r);tv,tk,_=grade(q,g,f,s,timer);rows=[]
for p,rq in save.items():
 v,known,e=grade(q,g,f,s,rq)
 for sd in [-1,0,1]:
  mask=np.ones(len(f),bool) if sd<0 else s==sd;z=mask&known;common=z&bk;tc=z&tk;rows.append(dict(month=m,config='R99 broad',policy=p,side=sd,n=int(mask.sum()),known=int(z.sum()),wins=int((z&(v>0)).sum()),net_cents=int(v[z].sum()),gross_win=int(v[z&(v>0)].sum()),gross_loss=int(v[z&(v<0)].sum()),loss2=int((z&(v<=-200)).sum()),loss5=int((z&(v<=-500)).sum()),hold_ms=int((q['t'][e[z]]-q['t'][f[z]]).sum()),changed=int((mask&(rq!=r)).sum()),common=int(common.sum()),delta_cents=int((v[common]-base[common]).sum()),timer_common=int(tc.sum()),timer_delta_cents=int((v[tc]-tv[tc]).sum()),stress20=int(v[z].sum()-20*z.sum()),unresolved_added=int((mask&bk&~known).sum()),delayed=int((mask&(r>0)&((rq>r)|(rq==-2))).sum())))
# Prefix verification of early candidates and completed deferred requests, not actions whose completion is still unobserved.
cut=np.searchsorted(q['t'],q['t'][f[len(f)//2]]+10000,side='right');nf=np.searchsorted(f,cut);c2=evaluate(q[:cut],f[:nf],s[:nf],r[:nf],co,en);c1=cand[:nf];f0=f[:nf,None,None,None];obs=((c1>0)&(f0+c1+1<cut))|((c2>0)&(f0+c2+1<cut));assert np.array_equal(c1[obs],c2[obs]),(m,int((c1[obs]!=c2[obs]).sum()));
np.savez_compressed(D/f'refine_model_{m}.npz',coef=co,enabled=en,threshold=threshold);np.savez_compressed(D/f'refine_decisions_{m}.npz',**save);pd.DataFrame(rows).to_csv(D/f'refine_month_{m}.csv',index=False);pd.DataFrame(fit,columns=['month','side','state','head','rows','fit_end_ms']).to_csv(D/f'refine_fit_{m}.csv',index=False);pd.DataFrame(cal,columns=['month','policy','side','state','threshold','cal_delta_cents','cal_common','daily_lcb_cents','cal_days']).to_csv(D/f'refine_cal_{m}.csv',index=False);(D/f'refine_qa_{m}.json').write_text(json.dumps(dict(month=m,prefix_candidates=int(obs.sum()),entries=len(f),scorecards=len(rows),reference_cents=int(base[bk].sum()),hashes={n:hashlib.file_digest(open(D/n,'rb'),'sha256').hexdigest() for n in [f'refine_model_{m}.npz',f'refine_decisions_{m}.npz',f'refine_month_{m}.csv',f'refine_fit_{m}.csv',f'refine_cal_{m}.csv']}),indent=2));print('refine completed',m,flush=True)
