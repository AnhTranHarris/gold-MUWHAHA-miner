import progress08 as G, run08 as U
import numpy as np,pandas as pd,sys,json,heapq,collections
from pathlib import Path
D,R,V,B,A7,S7=U.D,U.R,U.V,U.B,U.A7,U.S7
LAT=U.LAT
# Tail-specific alternatives: accept the parent's observed override, or keep the still-active frozen reference.
def elig(q,pre,f,s,parent,strict):
 safe=np.maximum(parent,0);bt=np.where(strict>=0,q['t'][np.maximum(strict,0)],q['t'][f]-strict-1)
 mark=np.where(s==0,q['b'][safe]-q['a'][f]-2,q['b'][f]-q['a'][safe]-2)
 u=np.flatnonzero((parent>f)&(q['t'][safe]<bt)&(mark>=50)&(mark<500)&(q['t'][safe]-q['t'][f]<26500)&(pre[2][safe]<=f))
 return u,U.scan(q,pre,f[u],s[u],parent[u])
def ylabels(q,g,z,strict):
 bv,bk,be,*_=U.fill(q,g,z['f'],z['s'],strict);iv=z['val'][:,0];ik=z['k'][:,0].astype(bool);known=(ik&bk).all(1);delta=(bv-iv)/100.;tail=(bv>=500)&(iv<500);damage=(iv>=500)&(bv<500)
 y=np.column_stack([np.clip(delta.min(1),-15,15),np.clip(delta.mean(1),-15,15),tail.mean(1),damage.mean(1),np.maximum(0,-delta.min(1)),(bv.min(1)>=500),known]).astype('f4');return y,known,bv,bk,be

def predict(z,tc,co,kind):
 X=U.design(z,tc,kind);p=np.zeros((len(X),7),'f4')
 for s in [0,1]:
  u=z['s']==s;p[u]=X[u]@co[s]
 p[:,[2,3,5,6]]=np.clip(p[:,[2,3,5,6]],0,1);return p

def select(p,th,pr):return (p[:,0]-.1*np.maximum(0,p[:,4])>=th)&(p[:,2]>=pr)&(p[:,6]>=.94)

def fitmonth(m):
 q=R.raw(m-1);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m-1,R.CF[0],q,g);strict=U.baseline(q,f,r);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.65,.82]];rng=np.random.default_rng(8280+m);tc=np.load(D/f'progress_model_{m}.npz')['teacher'];pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(rng.choice(pool,min(18000,len(pool)),False));z,i,k=G.events(q,pre,f[ix],s[ix],strict[ix]);# first crossing of a lower tier, before reference exit
 mark=z['x'][:,0];u=np.flatnonzero((mark>=.5)&(mark<5));ff=z['f'][u];ss=z['s'][u];jj=z['j'][u];bb=strict[ix][i[u]];del z
 cal=[];old=[]
 if m>2:
  for st in [2,3]:
   d=U.prior(q,m-1,0,f,s,r,st)
   if d is None:continue
   ii,pa,_=d;u,zz=elig(q,pre,f[ii],s[ii],pa,strict[ii]);ti=q['t'][zz['f']];tr=(ti>=a)&(ti<b-32000);ff=np.r_[ff,zz['f'][tr]];ss=np.r_[ss,zz['s'][tr]];jj=np.r_[jj,zz['j'][tr]];bb=np.r_[bb,strict[ii][u][tr]];ca=ti>=c;cal.append((zz['f'][ca],zz['s'][ca],zz['j'][ca],strict[ii][u][ca]));del zz
 z=U.scan(q,pre,ff,ss,jj);y,k,*_=ylabels(q,g,z,bb);out={};rows=[]
 for kind in [0,1]:
  X=U.design(z,tc,kind);co=[]
  for side in [0,1]:
   u=z['s']==side;w=u&k;coef=V.ridge(X[w],y[w]);coef[:,6]=V.ridge(X[u],y[u,6:7])[:,0];co.append(coef)
  out[f'co{kind}']=np.array(co)
 if cal and sum(len(v[0]) for v in cal):
  f2,s2,j2,b2=[np.concatenate([v[i] for v in cal]) for i in range(4)];caltype='archived_parent_exit'
 else:
  ix=B.pick(q,f,np.flatnonzero(q['t'][f]>=c),5000,8281+m);zz,ii,kk=G.events(q,pre,f[ix],s[ix],strict[ix]);u=(zz['x'][:,0]<5);f2,s2,j2,b2=zz['f'][u],zz['s'][u],zz['j'][u],strict[ix][ii[u]];caltype='first_crossing_proxy';del zz
 zz=U.scan(q,pre,f2,s2,j2);p=predict(zz,tc,out['co1'],1);yy,known,bv,bk,_=ylabels(q,g,zz,b2);gate=[1e6,1.1];best=0
 for th in [.0,.10,.25,.50]:
  for pr in [.05,.10,.20,.30]:
   s0=select(p,th,pr);k0=bk&zz['k'][:,0].astype(bool);d=np.where(k0&s0[:,None],bv-zz['val'][:,0],0).sum(0);lost=(s0[:,None]&zz['k'][:,0].astype(bool)&~bk).sum();g5=np.where(k0&s0[:,None],(bv>=500).astype('i4')-(zz['val'][:,0]>=500).astype('i4'),0).sum(0);rows.append(dict(th=th,pr=pr,n=len(f2),selected=int(s0.sum()),d0=int(d[0]),d250=int(d[1]),d1000=int(d[2]),tier5=int(g5[0]),lost=int(lost),caltype=caltype))
   if d.min()>best and s0.sum()>=5 and not lost and g5.min()>=0:best=d.min();gate=[th,pr]
 np.savez_compressed(D/f'guard_model_{m}.npz',teacher=tc,gate=gate,**out);pd.DataFrame(rows).to_csv(D/f'guard_cal_{m}.csv',index=False);(D/f'guard_fit_{m}.json').write_text(json.dumps(dict(rows=len(ff),known=int(k.sum()),cal_n=len(f2),caltype=caltype,gate=gate)));print('GUARD FIT',m,len(ff),len(f2),gate,flush=True)

def replay(q,g,z,strict,p,th,pr,mode=0):
 # Actual books record selected outcome, corrective records mature only after both outcomes/full witness.
 n=len(z['f']);out=z['j'].copy();sel=np.zeros(n,'i2');conf=p[:,2].copy();stats=np.zeros(6,'i8');yy,known,bv,bk,be=ylabels(q,g,z,strict);iv=z['val'][:,0];ik=z['k'][:,0].astype(bool);ie=z['fo'][:,0];pending=[];books=[collections.deque() for _ in range(10)];cor=[collections.deque() for _ in range(10)];seq=0;group=z['s']*5+z['stage'];mark=z['x'][:,0];age=z['x'][:,1];weights=[.4,.3,.2,.1]
 for i in np.argsort(z['j'],kind='stable'):
  j=int(z['j'][i]);now=q['t'][j];gg=int(group[i]);row=p[i].copy()
  while pending and pending[0][0]<j:
   mat,_,which,gr,rec=heapq.heappop(pending);(cor if which else books)[gr].append((q['t'][mat],rec));stats[which]+=1
  if mode:
   for bb in [books[gg],cor[gg]]:
    while bb and now-bb[0][0]>180000:bb.popleft()
   for wi,w in enumerate(U.W):
    # action-specific realized high-tier rates; correct only the probability of a deferred high-tier outcome.
    sw=sv=0.
    for ts,(a,m,ag,hit,pred) in reversed(books[gg]):
     if now-ts>w:break
     if a!=1:continue
     wt=np.exp(-abs(m-mark[i]))*np.exp(-abs(ag-age[i])/5);sw+=wt;sv+=wt*(hit-pred)
    if sw:row[2]=np.clip(row[2]+weights[wi]*sv/(sw+8),0,1);stats[2]+=1
    if mode==2:
     sw=sv=0.
     for ts,(m,ag,benefit) in reversed(cor[gg]):
      if now-ts>w:break
      wt=np.exp(-abs(m-mark[i]))*np.exp(-abs(ag-age[i])/5);sw+=wt;sv+=wt*min(1,benefit/5)
     if sw:row[0]+=.2*weights[wi]*sv/(sw+8);stats[3]+=1
  a=int(select(row[None],th,pr)[0]);sel[i]=a;conf[i]=row[2]
  if a:out[i]=strict[i]
  if mode:
   k=bk[i] if a else ik[i];v=bv[i] if a else iv[i];e=be[i] if a else ie[i]
   if k.all():
    mat=int(e.max());seq+=1;heapq.heappush(pending,(mat,seq,0,gg,(a,mark[i],age[i],float((v>=500).mean()),float(p[i,5]))))
   if mode==2 and z['wit'][i]>=0 and known[i] and not a and (bv[i]>=500).all() and (bv[i]>iv[i]).all():
    seq+=1;heapq.heappush(pending,(int(z['wit'][i]),seq,1,gg,(mark[i],age[i],float((bv[i]-iv[i]).min()/100.))))
 return out,sel,conf,stats

def newparent(q,g,f,s,r,ix,m,pre):
 mod=np.load(A7.D/f'model_{m}.npz');tc=mod['teacher'];model=np.load(A7.D/f'persist_model_{m}.npz');old=np.load(U.P.D/f'model_{m}.npz');a=[];b=[]
 for xx in np.array_split(ix,max(1,int(np.ceil(len(ix)/600)))):
  z=A7.prepare(q,f,s,r,xx,pre);p,rp=A7.predict(z,tc,mod['2_co'],mod['2_ref'],2);p=A7.apply(z,p,mod['2_tab']);pp=S7.apply(z,S7.predict(z,tc,model['co']),model['tab']);p[:,:,1]=pp@np.array([.45,.35,.20],'f4');o=S7.replay(q,z,np.ascontiguousarray(p),rp,[1e6,1.1,.30,.35],4);a.append(o['req']);op=U.P.predict(z,old['teacher'],old['co2'],2);rr=U.P.predref(z,old['teacher'],old['refco']);o=A7.CH.fast_replay(q,z,op,.30,.35,5,refpred=rr);b.append(o['req']);del z,p,pp,op
 return np.concatenate(a),np.concatenate(b)

def evaluate(m,stage,ci=0):
 q=R.raw(m);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m,R.CF[ci],q,g);strict=U.baseline(q,f,r);mod=np.load(D/f'guard_model_{m}.npz');tc=mod['teacher'];d=U.prior(q,m,ci,f,s,r,stage)
 if d is not None:ix,parent,old=d
 else:
  blocks=q['t'][f]//1800000;used=[]
  for fold,pattern in [('HFT07',f'*req_{m}_{ci}_*.npz'),('HFT06',f'*req_{m}_{ci}_*.npz'),('HFT04/window',f'req_{m}_{ci}_*.npz'),('HFT03',f'transfer_req_{m}_{ci}_*.npz')]+([('HFT05',f'*req_{m}_*.npz')] if ci==0 else []):
   for p in (D.parent/fold).glob(pattern):
    with np.load(p) as a:
     if 'ix' in a:used.extend(np.unique(blocks[a['ix']]).tolist())
  pool=np.flatnonzero(~np.isin(blocks,used));ix=B.pick(q,f,pool,2000 if ci==0 else 800,82880+m+100*ci);assert not np.isin(blocks[ix],used).any();parent,old=newparent(q,g,f,s,r,ix,m,pre)
 ff,ss,bb=f[ix],s[ix],strict[ix];u,z=elig(q,pre,ff,ss,parent,bb);p0=predict(z,tc,mod['co0'],0);p1=predict(z,tc,mod['co1'],1);rows=[];out={'ix':ix,'parent':parent,'HFT06':old,'strict':bb};zero=np.zeros(len(ix),'i2');stats0=np.zeros(6,'i8')
 for nm,req in [('parent',parent),('HFT06',old),('strict',bb)]:rows+=U.report(q,g,ff,ss,bb,req,zero,zero,stats0,nm)
 for nm,p,th,pr,mode in [('native',p0,.05,.10,0),('ledger',p1,.05,.10,0),('tail25',p1,.10,.25,0),('actual',p1,.05,.10,1),('dual',p1,.05,.10,2),('calibrated',p1,*mod['gate'],0)]:
  req,sel,cf,stats=replay(q,g,z,bb[u],p,th,pr,mode);rr=parent.copy();rr[u]=req;aa=zero.copy();aa[u]=sel;out[nm]=rr;out[nm+'_act']=aa;sc=U.report(q,g,ff,ss,bb,rr,aa,aa,stats,nm);rp=U.report(q,g,ff,ss,parent,rr,aa,aa,stats,nm)
  for x,y in zip(sc,rp):x.update(parent_delta=y['delta'],parent_lost5=y['lost500'],parent_gain5=y['gain500']);rows.append(x)
 y,known,*_=ylabels(q,g,z,bb[u]);fore=[]
 for nm,p in [('native',p0),('ledger',p1)]:
  for st in range(4):
   a=(z['stage']==st)&known;fore.append(dict(model=nm,tier=st,n=int(a.sum()),pred_tail=float(p[a,2].sum()),observed_tail=float(y[a,2].sum()),tail_brier=float(((p[a,2]-y[a,2])**2).sum()),pred_delta=float(p[a,0].sum()),observed_delta=float(y[a,0].sum())))
 tag=f'{m}_{ci}_{stage}';np.savez_compressed(D/f'guard_req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage,anchors=len(u)).to_csv(D/f'guard_score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,pop=stage).to_csv(D/f'guard_forecast_{tag}.csv',index=False);(D/f'guard_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),anchors=len(u),sha=R.sha(D/f'guard_req_{tag}.npz'))));print('GUARD EVAL',tag,len(ix),len(u),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fitmonth(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 0)
