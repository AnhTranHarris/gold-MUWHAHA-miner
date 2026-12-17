"""First-passage, one-proposal-per-trade confidence and expected cash calibration."""
import run05 as U
import numpy as np,pandas as pd,sys,json,hashlib,heapq
from collections import deque
D=U.D;R=U.R;V=U.V;A=U.A;TH=[.10,.25,.50];W=[7000,14000,45000,180000]

def proposal(q,z,p,th):
 sc=p[:,:,0]-.6*np.maximum(0,p[:,:,3])+.15*p[:,:,4]+.12*(p[:,:,5]-.5);sc=np.where(p[:,:,2]>=.97,sc,-1e9);a=sc.argmax(1);h=np.arange(len(a));good=sc[h,a]>=th;row=np.full(len(z['f']),len(a),'i4');np.minimum.at(row,z['i'][good],h[good]);sel=row<len(a);row[~sel]=-1;ac=np.full(len(row),-1,'i4');ac[sel]=a[row[sel]];return row,ac

def key(q,z,p,h,a):
 age=q['t'][z['ord'][h]]-q['t'][z['f'][z['i'][h]]];g=z['gr'][h];b=np.searchsorted([2000,8000],age,side='right');r=np.minimum(4,(p[h,a,1]*5).astype(int));return g,b,a,r

def train_table(q,z,p,th):
 row,ac=proposal(q,z,p,th);i=np.flatnonzero(row>=0);h=row[i];a=ac[i];k=z['k'][h,a].all(1)&z['bk'][i].all(1);i=i[k];h=h[k];a=a[k];g,b,a,r=key(q,z,p,h,a);d=(z['val'][h,a]-z['bv'][i]).min(1)/100;loss=(z['bv'][i].min(1)>=200)&(z['val'][h,a].min(1)<200);Y=np.column_stack([np.ones(len(i)),d>=.1,np.clip(d,-15,15),loss]);co=np.zeros((4,3,A,5,4));np.add.at(co,(g,b,a,r),Y);return co

def posterior(co,g,b,a,r):
 # disjoint local and remaining group support, no fictitious high-confidence prior for empty bins
 local=co[g,b,a,r];parent=co[g,:,:,r].sum((0,1))-local;allg=co[g].sum((0,1,2))-local-parent
 prior=(parent[1:]+.15*allg[1:])/(parent[0]+.15*allg[0]+12);return (local[1:]+12*prior)/(local[0]+12),local[0]+min(12,parent[0]+.15*allg[0])

def simulate(q,z,p,co,th,gate,mode):
 row,ac=proposal(q,z,p,th);ids=np.flatnonzero(row>=0);ids=ids[np.argsort(z['ord'][row[ids]],kind='stable')];out=np.full(len(row),-1,'i4');act=out.copy();conf=np.zeros(len(row),'f4');pending=[];serial=0;books=[deque() for _ in range(4)];corr=[deque() for _ in range(4)];dg=np.zeros(4,'i8');proposed=np.zeros(len(row),'f4');support=np.zeros(len(row),'f4')
 for i in ids:
  h=row[i];a=ac[i];j=z['ord'][h];g,b,a,r=map(int,key(q,z,p,h,a));post,n=posterior(co,g,b,a,r);pr,ev,damage=post;now=int(q['t'][j]);
  while pending and pending[0][0]<j:
   o,_,kind,gg,aa,tr,bn,v,success,age,pc=heapq.heappop(pending);(corr if kind else books)[gg].append((int(q['t'][o]),aa,tr,bn,v,success,age,pc));dg[kind]+=1
  for book in (books[g],corr[g]):
   while book and now-book[0][0]>180000:book.popleft()
  if mode>=1:
   for w,mix in zip(W,[.4,.3,.2,.1]):
    sw=sy=sr=0.;cw=cy=0.;
    for ts,aa,tr,bn,v,suc,age,pc in reversed(books[g]):
     if now-ts>w:break
     if aa!=a or abs(bn-z['bn'][h])>1:continue
     wt=1. if tr==z['trend'][h] else .25;sw+=wt;sy+=wt*(suc-pc);sr+=wt*v
    for ts,aa,tr,bn,v,suc,age,pc in reversed(corr[g]):
     if now-ts>w:break
     if abs(bn-z['bn'][h])>1:continue
     wt=1. if tr==z['trend'][h] else .25;cw+=wt;cy+=wt*(aa==a)
    pr+=mix*sy/(sw+12);ev+=mix*sr/(sw+12);dg[2]+=sw>0;dg[3]+=cw>0
    if mode==2:ev+=.10*mix*(cy-cw/A)/(cw+12) # positive corrective suggestion, not confidence denominator
  pr=float(np.clip(pr,0,1));proposed[i]=pr;support[i]=n;role=g%2;emin,pmin,dmax=gate[role];accept=n>=5 and ev>=emin and pr>=pmin and damage<=dmax
  known=z['k'][h,a].all() and z['bk'][i].all();
  if accept:
   out[i]=h;act[i]=a;conf[i]=pr
   if known:
    d=(z['val'][h,a]-z['bv'][i]).min()/100;mat=int(max(z['fo'][h,a].max(),z['bf'][i].max()));serial+=1;heapq.heappush(pending,(mat,serial,0,g,a,int(z['trend'][h]),int(z['bn'][h]),float(np.clip(d-post[1],-3,3)),int(d>=.1),0,float(post[0])))
  # corrective suggestions mature only after complete horizon, independent of accept/reject.
  if z['wit'][i]>=0 and z['bk'][i].all() and (not accept or known):
   v=z['val'][h].min(1);k=z['k'][h].all(1);cur=z['val'][h,a].min() if accept else z['bv'][i].min();best=int(np.argmax(np.where(k,v,-999999)));vv=v[best]
   if vv>0 and vv>cur:
    serial+=1;heapq.heappush(pending,(int(z['wit'][i]),serial,1,g,best,int(z['trend'][h]),int(z['bn'][h]),0.,1,0,0.))
 return out,act,conf,dg,proposed,support

def main(m):
 mod=np.load(D/f'model_{m}.npz');co=mod['co'];tc=U.loadtc(m);q=R.raw(m-1);g=V.gap(q);f,s,r=V.read(m-1,R.CF[0],q,g);t=q['t'][f];days=np.unique(t//86400000);b,c=[days[int(len(days)*x)]*86400000 for x in [.65,.82]];ix=U.pick(q,f,np.flatnonzero((t>=b)&(t<c-32000)),1500,m+705);z=U.prepare(q,f,s,r,ix);p=U.predict(q,z,tc,co);tabs=np.stack([train_table(q,z,p,h) for h in TH]);del z,p
 ix=U.pick(q,f,np.flatnonzero(t>=c),1500,m+706);z=U.prepare(q,f,s,r,ix);p=U.predict(q,z,tc,co);gates={};rows=[]
 for mode in range(3):
  best=0;chosen=[0,[[1e6,1,0],[1e6,1,0]]]
  for ti,th in enumerate(TH):
   for role in [0,1]:
    # independent role gates; choose the best whole candidate pair below
    pass
   for eg,pg,dm in [(0,.10,.15),(.05,.15,.10),(.10,.20,.05),(.20,.25,.03)]:
    gate=[[eg,pg,dm],[eg,pg,dm]];row,act,cf,dg,*_=simulate(q,z,p,tabs[ti],th,gate,mode);ss=U.scores(q,z,row,act,cf);worst=min(v['delta'] for v in ss);rows.append(dict(mode=mode,th=th,emin=eg,pmin=pg,damage=dm,worst=worst,selected=ss[0]['selected'],lost=max(v['lost'] for v in ss),large=ss[0]['large_lost']-ss[0]['large_gain']))
    if worst>best and ss[0]['selected']>=5 and max(v['lost'] for v in ss)==0 and ss[0]['large_lost']<=ss[0]['large_gain']+2:best=worst;chosen=[ti,gate]
  gates[str(mode)]=chosen
 np.savez_compressed(D/f'proposal_model_{m}.npz',tabs=tabs);(D/f'proposal_gate_{m}.json').write_text(json.dumps(gates));pd.DataFrame(rows).to_csv(D/f'proposal_cal_{m}.csv',index=False);print('PROPOSAL FIT',m,gates,flush=True)

def evaluate(m,st):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[0],q,g);b=q['t'][f]//1800000;used=np.concatenate([U.U.blocks(q,f,m,0,v)[1] for v in range(3)]+[np.load(D/f'req_{m}_0_{v}.npz')['blocks'] for v in range(2)]);pool=np.flatnonzero(~np.isin(b,used));ix0=U.pick(q,f,pool,500,7500+m);pool=pool[~np.isin(b[pool],np.unique(b[ix0]))];ix=ix0 if st==0 else U.pick(q,f,pool,2200,7600+m);z=U.prepare(q,f,s,r,ix);mod=np.load(D/f'model_{m}.npz');p=U.predict(q,z,U.loadtc(m),mod['co']);tabs=np.load(D/f'proposal_model_{m}.npz')['tabs'];gates=json.loads((D/f'proposal_gate_{m}.json').read_text());out={'ix':ix,'blocks':np.unique(b[ix])};rows=[]
 for mode,name in enumerate(['first_passage','actual_cal','dual_cal']):
  ti,gate=gates[str(mode)];row,a,cf,dg,pr,ns=simulate(q,z,p,tabs[ti],TH[ti],gate,mode);ss=U.scores(q,z,row,a,cf);sel=row>=0;req=np.full(len(ix),-999999,'i4');req[sel]=z['req'][row[sel],a[sel]];out[name+'_req']=req;out[name+'_action']=a;out[name+'_conf']=cf;out[name+'_proposed_conf']=pr;out[name+'_support']=ns;rows.extend(dict(policy=name,actual=int(dg[0]),corrective=int(dg[1]),actual_hits=int(dg[2]),corrective_hits=int(dg[3]),**v) for v in ss)
 tag=f'{m}_{st}';np.savez_compressed(D/f'proposal_req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,stage=st,events=len(z['ord'])).to_csv(D/f'proposal_score_{tag}.csv',index=False);(D/f'proposal_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),sha=hashlib.sha256((D/f'proposal_req_{tag}.npz').read_bytes()).hexdigest(),disjoint=bool(not np.isin(b[ix],used).any()))));print('PROPOSAL EVAL',m,st,len(ix),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);main(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]))
