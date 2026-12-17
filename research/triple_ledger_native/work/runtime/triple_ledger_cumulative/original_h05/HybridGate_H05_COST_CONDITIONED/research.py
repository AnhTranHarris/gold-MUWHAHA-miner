import os,sys,ctypes as C,pathlib,hashlib,json
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent; B=D.parent; sys.path.insert(0,str(B/'HybridGate_H04_EXECUTABLE_ECONOMICS'));import research as old
# script invoked as __main__, imported research resolves H04 from inserted path
lib=C.CDLL(str(D/'engine.so')); P=C.c_void_p; I=C.c_int; ptr=lambda a:a.ctypes.data
lib.portfolio.argtypes=[P,I,P,P,P,I,P,P,P];lib.samples.argtypes=[P,I,P,P,P,I,P,P,P,P,I];lib.samples.restype=I;lib.route.argtypes=[P,I,P,P,P,I,P,P,P];lib.route_multi.argtypes=[P,I,P,P,P,I,P,P,I,P]
A=7;F=32;E=44;NA=-1000000000;cfg=old.CONFIGS
names=['reference','cost_target1','cost_target3','cost_trail1','cost_trail2','adaptive_trail','guarded_trail']
def scan(m,c):
 q,f,s,r=old.read(m,c);g=old.gaps(q);x=np.zeros((len(f),F),'f4');rr=np.full((len(f),A),-1,'i2');o=np.full(len(f),NA,'i4');lib.portfolio(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(x),ptr(rr),ptr(o));v=[];k=[]
 for a in range(A):
  vv,kk,_=old.grade(q,g,f,s,rr[:,a]);v.append(vv);k.append(kk)
 return q,f,s,r,g,x,rr,o,np.stack(v,1),np.stack(k,1)
def fit_entry(d,split):
 q,f,s,r,g,x,rr,o,v,k=d;co=np.zeros((2,A,F));enabled=np.zeros((2,A),bool)
 for side in range(2):
  for a in range(A):
   z=(s==side)&(q['t'][f]<split-30000)&k[:,a]&k[:,0];xx=x[z].astype('f8');y=v[z,a]-(v[z,0] if a else 0);N=len(y)
   if N<100:continue
   reg=np.eye(F)*max(10,N*.002);reg[0,0]=.1;co[side,a]=np.linalg.solve(xx.T@xx+reg,xx.T@np.clip(y,-2000,2000));enabled[side,a]=True
 return co,enabled
def entry_pred(x,s,co,en):
 p=np.einsum('nf,naf->na',x,co[s]);p=np.where(en[s],p,-1e9);a=1+p[:,1:].argmax(1);return p[:,0],p[np.arange(len(s)),a],a

def sampled(d,split):
 q,f,s,r,g,x,rr,o,v,k=d;ii=np.flatnonzero(q['t'][f]<split-30000)[::4];f=f[ii].copy();s=s[ii].copy();r=r[ii].copy();N=len(f);cap=N*80;z=np.empty((cap,E),'f4');y=np.empty((cap,5),'i4');group=np.empty(cap,'i4');owner=np.empty(cap,'i4');n=lib.samples(ptr(q),len(q),ptr(f),ptr(s),ptr(r),N,ptr(z),ptr(y),ptr(group),ptr(owner),cap);assert n>=0,'training cap';co=np.zeros((6,5,E));counts=[]
 for c in range(6):
  zc=z[:n][group[:n]==c].astype('f8');yc=y[:n][group[:n]==c].astype('f8');N=len(zc);counts.append(N)
  if N<100:continue
  reg=np.eye(E)*max(10,N*.002);reg[0,0]=.1;co[c]=np.linalg.solve(zc.T@zc+reg,zc.T@np.clip(yc,-2000,2000)).T
 return co,counts

def route(d,co,th):
 q,f,s,r,*_=d;out=np.empty((len(f),3),'i2');lib.route(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(co),ptr(th),ptr(out));return out

def route_multi(d,co,ths):
 q,f,s,r,*_=d;out=np.empty((len(f),len(ths),3),'i2');lib.route_multi(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(co),ptr(ths),len(ths),ptr(out));return out

def calibrate(d,co,en,eco,split):
 q,f,s,r,g,x,rr,o,v,k=d;day=q['t'][f]//86400000;val=q['t'][f]>=split;days=np.unique(day[val]);p,adv,a=entry_pred(x,s,co,en);cal=[];best=[0]*5;th=np.full(5,np.inf);ref=v[:,0];known=k[:,0]
 def test(mask,delta,added,typ,t):
  dd=np.array([delta[mask&(day==i)].sum() for i in days]);lcb=dd.mean()-dd.std(ddof=1)/np.sqrt(len(dd)) if len(dd)>1 else -np.inf;total=int(delta[mask].sum());cal.append((typ,t,int(mask.sum()),total,int(added),float(lcb)));return total if mask.sum()>=40 and added==0 and lcb>0 else 0
 # pre-entry choice among cost scaled policies, and separately abstain based on predicted reference cash
 ix=np.arange(len(f));av=v[ix,a];ak=k[ix,a]
 for t in [0,5,10,20,40,80]:
  sel=val&(adv>t);z=test(sel&known&ak,av-ref,(sel&known&~ak).sum(),'portfolio',t)
  if z>best[0]:best[0]=z;th[0]=t
  sel=val&(p<-t);z=test(sel&known,-ref,(sel&~known).sum(),'abstain_strict',t) # strict: unknown skipped cannot be credited; alternative penalty below
  # use conservative 2$ charge per skipped unknown, not a bound on possible losses
  penal=np.where(known,-ref,-200);z=test(sel,penal,0,'abstain_penalty',t)
  if z>best[1]:best[1]=z;th[1]=t
 # evaluate all three event variants at same threshold then independently select
 # use validation slice, chronological reference shadow, no future cash in scoring
 sub=(q,f[val].copy(),s[val].copy(),r[val].copy());
 ts=[5,10,20,40,80];out_all=route_multi(sub,eco,np.broadcast_to(np.array(ts,dtype='f8')[:,None,None],(len(ts),3,6)).copy())
 for ti,t in enumerate(ts):
  out=out_all[:,ti,:]
  for a0 in range(3):
   vv,kk,_=old.grade(q,g,sub[1],sub[2],out[:,a0]);delta=np.zeros(len(f),'i8');delta[val]=vv-ref[val];mask=np.zeros(len(f),bool);mask[val]=(out[:,a0]!=r[val])&kk&known[val];added=((out[:,a0]!=r[val])&known[val]&~kk).sum();z=test(mask,delta,added,'event'+str(a0),t)
   if z>best[2+a0]:best[2+a0]=z;th[2+a0]=t
 return th,cal

def run(m):
 rows=[];qa=[];cal=[];save={};models={};fit=[]
 for c in cfg:
  co=np.zeros((2,A,F));en=np.zeros((2,A),bool);eco=np.zeros((6,5,E));th=np.full(5,np.inf)
  if m>1:
   d=scan(m-1,c);days=np.unique(d[0]['t'][d[1]]//86400000);split=int(days[int(.65*len(days))]*86400000);co,en=fit_entry(d,split);eco,cnt=sampled(d,split);th,ca=calibrate(d,co,en,eco,split);cal.extend([(c,*a) for a in ca]);fit.extend([(c,i,n) for i,n in enumerate(cnt)]);del d
  d=scan(m,c);q,f,s,r,g,x,rr,o,v,k=d;p,adv,a=entry_pred(x,s,co,en);ix=np.arange(len(f));sel=adv>th[0];requests={'reference':r,'entry_policy_portfolio':np.where(sel,rr[ix,a],r).astype('i2')};out=route_multi(d,eco,np.repeat(th[2:,None],6,axis=1)[None,:,:])[:,0,:];requests.update({f'event{j}':out[:,j] for j in range(3)});requests.update({names[j]:rr[:,j] for j in range(1,A)});requests['abstention']=r;requests['portfolio_abstention']=requests['entry_policy_portfolio'];keep=~(p<-th[1]);
  # Physical prefix checks: same entry context, same observed request decisions before cutoff.
  cut=int(f[len(f)//2]);nn=np.searchsorted(f,cut);short=(q[:cut],f[:nn].copy(),s[:nn].copy(),r[:nn].copy());xx=np.zeros((nn,F),'f4');zz=np.full((nn,A),-1,'i2');oo=np.full(nn,NA,'i4');lib.portfolio(ptr(short[0]),len(short[0]),ptr(short[1]),ptr(short[2]),ptr(short[3]),nn,ptr(xx),ptr(zz),ptr(oo));assert np.array_equal(xx,x[:nn]);sh=route_multi(short,eco,np.repeat(th[2:,None],6,axis=1)[None,:,:])[:,0,:];mask=(out[:nn]>0)&(f[:nn,None]+out[:nn]<cut);assert np.array_equal(sh[mask],out[:nn][mask]);qa.append((c,nn*F,int(mask.sum())))
  for name,rq in requests.items():
   use=keep if name.endswith('abstention') else np.ones(len(f),bool);vv,kk,e=old.grade(q,g,f,s,rq);ss,sk,_=old.grade(q,g,f,s,rq,None,250);kk&=use;sk&=use
   for side in [-1,0,1]:
    mask=np.ones(len(f),bool) if side==-1 else s==side;z=mask&kk;common=z&k[:,0];skipped=mask&~use;oracle_known=skipped&(o!=NA);stress=mask&sk;baseline_stress,bs,_=old.grade(q,g,f,s,r,None,250);sc=stress&bs
    rows.append(dict(month=m,config=c,policy=name,side=side,entries=int(mask.sum()),executed=int((mask&use).sum()),known=int(z.sum()),wins=int((z&(vv>0)).sum()),net=int(vv[z].sum()),loss2=int((z&(vv<=-200)).sum()),loss5=int((z&(vv<=-500)).sum()),common=int(common.sum()),delta=int((vv[common]-v[common,0]).sum()),added_unknown=int((mask&use&k[:,0]&~kk).sum()),skipped_known=int((skipped&k[:,0]).sum()),skipped_unknown=int((skipped&~k[:,0]).sum()),skipped_net=int(v[skipped&k[:,0],0].sum()),skipped_oracle=int(o[oracle_known].sum()),skipped_oracle_wins=int((oracle_known&(o>0)).sum()),stress_known=int(stress.sum()),stress_net=int(ss[stress].sum()),stress_delta=int((ss[sc]-baseline_stress[sc]).sum()),changed=int((mask&use&(rq!=r)).sum())))
   if name in ['reference','entry_policy_portfolio','event0','event1','event2','abstention','portfolio_abstention']:
    key=c.replace(' ','_')+'__'+name;save[key]=rq;save[key+'__keep']=np.packbits(use)
  key=c.replace(' ','_');models[key+'__entry']=co;models[key+'__enabled']=en;models[key+'__event']=eco;models[key+'__threshold']=th
  print(m,c,len(f),th,flush=True);del d
 np.savez_compressed(D/f'decisions_{m}.npz',**save);np.savez_compressed(D/f'model_{m}.npz',**models);pd.DataFrame(rows).to_csv(D/f'month_{m}.csv',index=False);pd.DataFrame(cal,columns=['config','kind','threshold','n','delta','added_unknown','lcb']).to_csv(D/f'cal_{m}.csv',index=False);pd.DataFrame(fit,columns=['config','group','samples']).to_csv(D/f'fit_{m}.csv',index=False);pd.DataFrame(qa,columns=['config','prefix_features','prefix_requests']).to_csv(D/f'qa_{m}.csv',index=False);files=[f'{a}_{m}.{b}' for a,b in [('decisions','npz'),('model','npz'),('month','csv'),('cal','csv'),('fit','csv'),('qa','csv')]];(D/f'completed_{m}.json').write_text(json.dumps({a:hashlib.file_digest(open(D/a,'rb'),'sha256').hexdigest() for a in files},indent=2))
if __name__=='__main__':run(int(sys.argv[1]))
