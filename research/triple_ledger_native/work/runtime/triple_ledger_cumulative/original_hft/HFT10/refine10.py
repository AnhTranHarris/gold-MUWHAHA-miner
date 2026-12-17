"""Action-specific paired gain/loss distributions; same-side hierarchical pooling.
Keep source teacher positive-only and actual historical proposals separate.
"""
import run10 as J
from run10 import D,P,R,V,U,A7,G,B,A,TARGET,LAT,WINDOWS,WEIGHTS,np,pd,sys,json,heapq,collections
import warnings
warnings.filterwarnings('ignore',category=RuntimeWarning)

def xfer_extract(m):
 q=R.raw(m);g=V.gap(q);pre=A7.prefix(q);rows=[]
 for ci in [1,2,3]:
  d=D.parent/'HFT07'/f'widen_req_{m}_{ci}_3.npz'
  if not d.exists():continue
  f,s,r=V.read(m,R.CF[ci],q,g);a=J.load(d);ix=a['ix'];parent=a['persist_fixed_profit'];st=U.baseline(q,f,r)[ix];z,ii=P.proposals(q,pre,f[ix],s[ix],parent,st);rows.append(J.pack(q,z,ci,ix[ii]))
 if rows:np.savez_compressed(D/f'transfer_actual_{m}.npz',**J.cat(rows))
 print('TRANSFER BANK',m,sum(len(a['X']) for a in rows),flush=True)

def wquant(x,w,qs):
 if not len(x) or w.sum()<=0:return np.full(len(qs),np.nan)
 o=np.argsort(x);return x[o[np.minimum(len(o)-1,np.searchsorted(np.cumsum(w[o]),np.array(qs)*w.sum()))]]

def priorbank(m,include_fresh=True):
 a=[]
 for k in range(2,m):
  for prefix in ['actual','transfer_actual']+(['new_actual'] if include_fresh else []):
   p=D/f'{prefix}_{k}.npz'
   if p.exists():a.append(J.load(p))
 return J.cat(a) if a else None

def distribution(z,X,book,teacher,p,ac,ci):
 n=len(X);cash=np.zeros((n,A));gain=cash.copy();loss=cash.copy();pg=cash.copy();cov=cash.copy();bad=cash.copy();tail=cash.copy();qs=np.zeros((n,3));tt=qs.copy();src=qs.copy();prob=np.zeros((n,5));supp=np.zeros(n);joint=np.zeros((n,A,3));teacher_support=np.zeros(n)
 for i,x in enumerate(X):
  side=int(z['s'][i]);mark=z['x'][i,0];a0=ac[i];p0=p[i];ids,w=(J.near(x,side,book,96,np.where(book['ci']==ci,1.,.35)) if book is not None else (np.empty(0,'i4'),np.empty(0)));ti,tw=J.near(x,side,teacher,96)
  # Condition the ledger teacher on same direction/geometry; actual support remains the only new frequency denominator.
  src[i]=wquant(teacher['y'][ti,0],tw,[.25,.5,.9]);teacher_support[i]=tw.sum();sw=w.sum();supp[i]=sw;pro=p0[7:12].copy();
  if sw:
   y=book['y'][ids,0];qs[i]=wquant(y,w,[.25,.5,.9]);tt[i]=wquant(book['y'][ids,1],w,[.25,.5,.9]);freq=np.array([np.average(y>=a,weights=w) for a in [2,3,5,7,10]]);pro=(12*pro+sw*freq)/(12+sw)
  else:qs[i]=p0[0];tt[i]=p0[1]
  prob[i]=np.minimum.accumulate(np.clip(pro,0,1))
  for a in range(A):
   base=a0[a,0]-a0[0,0];n0=max(0,-a0[a,4]);g0=max(0,base+n0);u=(book['ak'][ids,a]&book['ak'][ids,0]) if len(ids) else np.empty(0,bool);jj=ids[u];ww=w[u];den=ww.sum();mix=den/(den+12)
   if den:
    d=book['d'][jj,a];av=book['av'][jj,a].min(1);bv=book['av'][jj,0].min(1);gg=np.average(np.maximum(d,0),weights=ww);ll=np.average(np.maximum(-d,0),weights=ww);pr=np.average(d>0,weights=ww);bl=np.average(d<-.5,weights=ww);tr=np.average((av>=5).astype(float)-(bv>=5).astype(float),weights=ww);joint[i,a]=wquant(d,ww,[.1,.5,.9]);
   else:gg=g0;ll=n0;pr=.5;bl=.5;tr=a0[a,2]-a0[0,2];joint[i,a]=base
   gain[i,a]=(1-mix)*g0+mix*gg;loss[i,a]=(1-mix)*n0+mix*ll;pg[i,a]=(1-mix)*.5+mix*pr;bad[i,a]=(1-mix)*.5+mix*bl;tail[i,a]=(1-mix)*(a0[a,2]-a0[0,2])+mix*tr;cov[i,a]=(den+12*a0[a,5])/(sw+12);cash[i,a]=gain[i,a]-loss[i,a]
 return dict(cash=cash,gain=gain,loss=loss,pg=pg,bad=bad,tail=tail,cov=cov,peak=qs,time=tt,source=src,prob=prob,support=supp,joint=joint,teacher_support=teacher_support)

def make_scores(z,p,ac,d,variant):
 # Compare economically interpretable alternatives: cash, expected loss adjusted, conditional source shape.
 m=z['x'][:,0];prob=d['prob'][:,2];sc=d['cash']+.5*d['tail']
 if variant==1:sc-=.25*d['loss']
 if variant==2:sc-=.25*d['loss'];sc+=.10*prob[:,None]*np.maximum(0,d['source'][:,2:3]-5)*(TARGET[None,:]>=500)
 if variant==3:sc=d['cash']+.5*d['tail']-.25*d['loss']+.15*prob[:,None]*np.maximum(0,d['peak'][:,2:3]-5)*(TARGET[None,:]>=500)
 valid=(np.arange(A)[None,:]>0)&(d['cov']>=.94)&(m[:,None]>=1)&(m[:,None]<5)&((TARGET[None,:]==0)|(TARGET[None,:]>m[:,None]*100+10));return np.where(valid,sc,-1e6)

def replay(q,g,z,ii,parent,d,sc,th=.15,pr=.15,mode=0):
 out=parent.copy();sel=np.zeros(len(parent),'i2');stats=np.zeros(6,'i8');book=[collections.deque() for _ in range(2)];corr=[collections.deque() for _ in range(2)];pending=[];seq=0
 for h in np.argsort(z['j'],kind='stable'):
  j=int(z['j'][h]);now=int(q['t'][j]);s=int(z['s'][h]);m=float(z['x'][h,0]);age=float(z['x'][h,1]);v=sc[h].copy();i=int(ii[h]);
  while pending and pending[0][0]<j:
   mat,_,typ,side,rec=heapq.heappop(pending);(corr if typ else book)[side].append((int(q['t'][mat]),rec));stats[typ]+=1
  if mode:
   for b in (book[s],corr[s]):
    while b and now-b[0][0]>180000:b.popleft()
   for wi,win in enumerate(WINDOWS):
    for typ,b in enumerate((book[s],corr[s])):
     if typ and mode!=2:continue
     sw=np.zeros(A);sv=np.zeros(A)
     for t,(a,m0,age0,res) in reversed(b):
      if now-t>win:break
      # Soft matching by action family instead of exact action only. Fallback remains distinct.
      wt=np.exp(-abs(m0-m)/1.5-abs(age0-age)/8);same=(np.arange(A)==a);fam=(TARGET==TARGET[a])&(TARGET>0);w=wt*(same+.25*(fam&~same));sw+=w;sv+=w*res
     if sw.any():v+=WEIGHTS[wi]*(.5 if not typ else .2)*sv/(sw+6);stats[2+typ]+=int((sw>0).sum())
  valid=(np.arange(A)>0)&(v>=th)&(d['prob'][h,2]>=pr);a=int(np.argmax(np.where(valid,v,-1e9))) if valid.any() else 0;sel[i]=a
  if a:out[i]=z['ar'][h,a]
  if mode and z['ak'][h,a].all():
   vv=z['av'][h,a]/100.;base=z['av'][h,0]/100.;actual=float((vv-base).min());e=U.fill(q,g,z['f'][h:h+1],z['s'][h:h+1],out[i:i+1])[2];seq+=1;heapq.heappush(pending,(int(e.max()),seq,0,s,(a,m,age,float(np.clip(actual-d['cash'][h,a],-5,5)))))
   if mode==2 and z['known'][h] and z['mat'][h]>=0:
    vals=z['av'][h].min(1)/100.;ok=z['ak'][h].all(1)&(vals>max(0,vv.min()))&(TARGET>=500)
    if ok.any():b=int(np.argmax(np.where(ok,vals,-1e9)));seq+=1;heapq.heappush(pending,(max(int(e.max()),int(z['mat'][h])),seq,1,s,(b,m,age,float(min(5,vals[b]-vv.min())))))
 return out,sel,stats

def parent_new(q,g,pre,f,s,r,ix,m):
 # Exact unchanged HFT07 fixed-profit, HFT06 fixed target; no training/evaluation tuning.
 return G.newparent(q,g,f,s,r,ix,m,pre)

def fresh(m,ci=0,n=1800):
 q,g,pre,f,s,r,st=J.data(m,ci);blocks=q['t'][f]//1800000;used=[]
 for fold,pat in [('HFT02',f'*req_{m}_{ci}_*.npz'),('HFT03',f'*req_{m}_{ci}_*.npz'),('HFT04/window',f'req_{m}_{ci}_*.npz'),('HFT05',f'*req_{m}_*.npz'),('HFT06',f'*req_{m}_{ci}_*.npz'),('HFT07',f'*req_{m}_{ci}_*.npz'),('HFT08',f'*req_{m}_{ci}_*.npz'),('HFT09',f'*req_{m}_{ci}_*.npz'),('HFT10',f'fresh_parent_{m}_{ci}_*.npz')]:
  if ci and fold=='HFT05':continue
  for path in (D.parent/fold).glob(pat):
   a=J.load(path)
   if 'ix' in a:used.extend(np.unique(blocks[a['ix']]).tolist())
 pool=np.flatnonzero(~np.isin(blocks,used));ix=B.pick(q,f,pool,n,100060+m+100*ci);assert not np.isin(blocks[ix],used).any();parent,old=parent_new(q,g,pre,f,s,r,ix,m);np.savez_compressed(D/f'fresh_parent_{m}_{ci}_6.npz',ix=ix,parent=parent,HFT06=old,strict=st[ix]);z,ii=P.proposals(q,pre,f[ix],s[ix],parent,st[ix]);
 if ci==0:np.savez_compressed(D/f'new_actual_{m}.npz',**J.pack(q,z,ci,ix[ii]))
 print('FRESH',m,ci,len(ix),len(ii),flush=True)

def evaluate(m,stage,ci=0):
 q,g,pre,f,s,r,st=J.data(m,ci);path=(D/f'fresh_parent_{m}_{ci}_6.npz' if stage==6 else D.parent/'HFT09'/f'req_{m}_{ci}_{stage}.npz');
 if not path.exists():path=D.parent/'HFT09'/f'nl_req_{m}_{ci}_{stage}.npz'
 if not path.exists() and ci>0:
  a=J.load(D.parent/'HFT07'/f'widen_req_{m}_{ci}_3.npz');a.update(parent=a['persist_fixed_profit'],HFT06=a['HFT06_fixed'])
 else:a=J.load(path)
 ix=a['ix'];parent=a['parent'];old=a['HFT06'];ff=f[ix];ss=s[ix];bb=st[ix];z,ii=P.proposals(q,pre,ff,ss,parent,bb);X=J.geom(q,z);mod=np.load(P.D/f'model_{m}.npz');p,ac,t=P.predict(z,mod['tc'],mod['co1'],mod['ac1'],mod['t1'],1);teacher=J.load(D/f'teacher_{m-1}.npz');book=priorbank(m,stage==6);d=distribution(z,X,book,teacher,p,ac,ci);zero=np.zeros(len(ix),'i2');out=dict(ix=ix,parent=parent,strict=bb,HFT06=old);rows=[];fore=[]
 if 'proposal_dual' in a:ref=a['proposal_dual']
 else:ref,_,_=P.replay(q,g,ff,ss,parent,z,ii,p,ac,t,.15,.15,2,2)
 for nm,rr in [('strict',bb),('HFT07',parent),('HFT06',old),('HFT09',ref)]:out[nm]=rr;rows+=P.score(q,g,ff,ss,bb,parent,rr,zero,nm)
 for var in range(4):
  sc=make_scores(z,p,ac,d,var)
  for mode in ([0,1,2] if var==2 else [0]):
   rr,sel,stats=replay(q,g,z,ii,parent,d,sc,mode=mode);nm=f'paired{var}_mem{mode}';out[nm]=rr;out[nm+'_act']=sel;rows+=P.score(q,g,ff,ss,bb,parent,rr,sel,nm,stats)
 known=z['known'];Y=z['y'];ok=z['ak'].all(2)&z['ak'][:,0].all(1)[:,None];loss=np.maximum(0,-(z['av']-z['av'][:,0:1]).min(2)/100.);ok[:,0]=False
 for nm,pr,lp in [('HFT09',p[:,7:12],np.maximum(0,-ac[:,:,4])),('hierarchical',d['prob'],d['loss'])]:
  fore.append(dict(model=nm,n=int(known.sum()),train=0 if book is None else len(book['X']),support=float(d['support'].sum()),brier5=float(((pr[known,2]-Y[known,9])**2).sum()),brier7=float(((pr[known,3]-Y[known,10])**2).sum()),pred5=float(pr[known,2].sum()),obs5=float(Y[known,9].sum()),loss_mae=float(np.abs(lp[ok]-loss[ok]).sum()),loss_n=int(ok.sum()),loss_pred=float(lp[ok].sum()),loss_obs=float(loss[ok].sum())))
 # Quantiles are a new distribution hypothesis. Report only when actual historical support is present.
 for col,name in [('peak','peak'),('time','time')]:
  u=known&(d['support']>0);y=Y[:,0 if col=='peak' else 1];a0=d[col];diff=y[:,None]-a0;qq=np.array([.25,.5,.9]);fore.append(dict(model='quantile_'+name,n=int(u.sum()),pinball=float(np.maximum(qq*diff,(qq-1)*diff)[u].sum()),interval=int(((y>=a0[:,0])&(y<=a0[:,2])&u).sum()),above90=int(((y>a0[:,2])&u).sum())))
 tag=f'{m}_{ci}_{stage}';np.savez_compressed(D/f'paired_req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage,anchors=len(ii)).to_csv(D/f'paired_score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,stage=stage).to_csv(D/f'paired_forecast_{tag}.csv',index=False);(D/f'paired_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),anchors=len(ii),sha=R.sha(D/f'paired_req_{tag}.npz'))));print('PAIRED',tag,len(ix),len(ii),0 if book is None else len(book['X']),flush=True)

if __name__=='__main__':
 m=int(sys.argv[1]);cmd=sys.argv[2];ci=int(sys.argv[3]) if len(sys.argv)>3 else 0
 if cmd=='transfer':xfer_extract(m)
 elif cmd=='fresh':fresh(m,ci)
 else:evaluate(m,int(cmd),ci)
