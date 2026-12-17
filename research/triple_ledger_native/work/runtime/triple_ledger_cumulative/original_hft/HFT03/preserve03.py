import refine03 as B
import run03 as A
import numpy as np,pandas as pd,json,sys,hashlib
D=A.D;V,H,R=A.V,A.H,A.R;NA=B.NA
# New heads predict explicit losses/gains in large-profit tiers and monetary damage.
# The original source teacher is retained in B.design, not used as a future label.
def fitheads(q,g,z,tc,vc,cut):
 rows=B.choose_rows(z);rows=rows[q['t'][z['f'][z['i'][rows]]]<cut-32000];y,k,tar=B.labels(q,z,rows);X=B.design(q,z,rows,tc,vc);G=V.groups(z)[rows];ix=z['i'][rows];base=[];bk=[]
 for l in V.LAT:
  v,u=R.grade(q,g,z['f'],z['s'],z['r'],l);base.append(v[ix]);bk.append(u[ix])
 base=np.stack(base,1);bk=np.stack(bk,1);known=k.all(2)&bk.all(1)[:,None];co={};bm=base.min(1);outcome=y.min(2);delta=(y-base[:,None,:]).min(2)/100.
 for gr in range(4):
  u=np.flatnonzero(G==gr);XX=X[u];c=np.zeros((X.shape[1],NA,7),'f4')
  for ac in range(NA):
   w=known[u,ac];uu=u[w];v=outcome[uu,ac];b=bm[uu];dd=delta[uu,ac];Y=np.column_stack([(b>=200)&(v<200),(b<200)&(v>=200),(b>=100)&(v<100),(b<100)&(v>=100),np.maximum(0,-dd)*(b>=200),np.maximum(0,dd)*(b<0),np.maximum(0,-dd)*(b<0)]).astype('f4');c[:,ac]=V.ridge(XX[w],Y)
  co[gr]=c
 return co,len(rows)

def predict(q,z,tc,vc,baseco,extra):
 n=len(z['x']);res={k:(np.full(n,-100,'f4'),np.full(n,-1,'i1')) for k in ['soft','protected','ledger']};G=V.groups(z);r=z['r'][z['i']];rows=np.flatnonzero((r<=0)|(z['o']<=r));
 for g in range(4):
  u=rows[G[rows]==g];c,k=baseco[g];ex=extra[g]
  for st in range(0,len(u),12000):
   ids=u[st:st+12000];X=B.design(q,z,ids,tc,vc);p=(X@c.reshape(len(c),-1)).reshape(-1,NA,5);cov=X@k;a=(X@ex.reshape(len(ex),-1)).reshape(-1,NA,7);loss,gain,loss1,gain1=[np.clip(a[...,i],0,1) for i in range(4)];damage=np.maximum(0,a[...,4]);recovery=np.maximum(0,a[...,5]);worsen=np.maximum(0,a[...,6]);teacher=np.clip(V.base(z['x'][ids],'fast')@tc[g],0,1)[:,2,None]
   # Dollar-equivalent weights deliberately test separate magnitude and preservation hypotheses.
   v=p[...,0]+.12*np.clip(p[...,1],0,1)+.10*np.clip(p[...,2],0,1)+.20*np.minimum(0,p[...,4]);v=v+.50*(gain-loss)+.20*(gain1-loss1)-.50*damage
   if g%2==0:v=v+.15*recovery-.25*worsen
   v=np.where(cov>=.96,v,-100);v[z['o'][ids]==r[ids],0]=-100
   variants={'soft':v,'protected':np.where((loss<=gain+.025)&(loss1<=gain1+.05),v,-100),'ledger':v-(.50+teacher)*loss-1.0*teacher*damage}
   for name,vv in variants.items():
    aa=vv.argmax(1);res[name][0][ids]=vv[np.arange(len(ids)),aa];res[name][1][ids]=aa
 return res

def load(m):
 tc,_,_=A.load(m);vc=float(np.load(D/f'fit_{m}.npz')['volcut']);a=np.load(D/f'contract_model_{m}.npz');co={g:tuple(a[f'{g}_{i}'] for i in range(2)) for g in range(4)};return tc,vc,co

def fit(m):
 q=R.raw(m-1);g=V.gap(q);tc,vc,co=load(m);f,s,r=V.read(m-1,R.CF[0],q,g);ix=V.sample(m-1,0,len(f))[0];z=V.make(q,f,s,r,ix,True);days=np.unique(q['t'][f[ix]]//86400000);cut=days[int(len(days)*.70)]*86400000;ex,n=fitheads(q,g,z,tc,vc,cut);cal=H.subset(z,np.flatnonzero(q['t'][z['f']]>=cut));pred=predict(q,cal,tc,vc,co,ex);gates={};rows=[]
 bas,bk=R.grade(q,g,cal['f'],cal['s'],cal['r'],0)
 for name,p in pred.items():
  for mode,role in [(1,'loss'),(2,'profit')]:
   best=0;bt=1e9
   for t in [.05,.15,.30,.50]:
    rr,d=B.replay(q,cal,p,[t]*4,mode);ss=[H.score(q,g,cal,rr,l) for l in V.LAT];v=min(a['delta']-100*a['lost'] for a in ss);cash,kn=R.grade(q,g,cal['f'],cal['s'],rr,0);common=kn&bk;large=int((common&(cash>=200)).sum()-(common&(bas>=200)).sum());changed=int((rr!=cal['r']).sum());rows.append(dict(policy=name,role=role,t=t,worst=v,delta=ss[0]['delta'],changed=changed,large_delta=large))
    # Explicit target retention constraint; never grant authority from total cash alone.
    if v>best and changed>=5 and large>=0 and max(a['lost'] for a in ss)==0:best=v;bt=t
   gates[name+'_'+role]=bt
 np.savez_compressed(D/f'preserve_model_{m}.npz',**{str(g):v for g,v in ex.items()});(D/f'preserve_gate_{m}.json').write_text(json.dumps(gates));pd.DataFrame(rows).to_csv(D/f'preserve_cal_{m}.csv',index=False);print('PRESERVE FIT',m,n,gates,flush=True)

def newblocks(q,f,m,ci):
 b=q['t'][f]//1800000;old=[]
 for st in ['initial','wide']:old.extend(A.block(q,f,m,ci,st)[1])
 u,n=np.unique(b,return_counts=True);rng=np.random.default_rng(84103+m*17+ci);chosen=[];total=0;old=set(old)
 for j in rng.permutation(len(u)):
  if u[j] in old:continue
  chosen.append(u[j]);total+=n[j]
  if total>=(2200 if ci==0 else 700):break
 return np.flatnonzero(np.isin(b,chosen)),np.array(chosen)

def evaluate(m,ci,stage):
 q=R.raw(m);g=V.gap(q);tc,vc,co=load(m);c=R.CF[ci];f,s,r=V.read(m,c,q,g);ix,blocks=newblocks(q,f,m,ci) if stage=='new' else A.block(q,f,m,ci,stage);z=V.make(q,f,s,r,ix,True);ex0=np.load(D/f'preserve_model_{m}.npz');ex={g:ex0[str(g)] for g in range(4)};gate=json.loads((D/f'preserve_gate_{m}.json').read_text());pred=predict(q,z,tc,vc,co,ex);old=B.predict(q,z,tc,vc,co);og=json.loads((D/f'contract_gate_{m}.json').read_text());out={'reference':z['r']};dg={}
 for mode,role in [(1,'loss'),(2,'profit')]:
  out['prior_'+role],dg['prior_'+role]=B.replay(q,z,old,[og['recovery' if role=='loss' else 'profit']]*4,mode)
  for name,p in pred.items():out[name+'_'+role],dg[name+'_'+role]=B.replay(q,z,p,[gate[name+'_'+role]]*4,mode)
 for name,p in pred.items():out[name+'_combined'],dg[name+'_combined']=B.replay(q,z,p,[gate[name+'_loss'],gate[name+'_profit']]*2,3)
 rows=[];tiers=[]
 for name,rr in out.items():
  for l in V.LAT:rows.append(dict(month=m,config=c,stage=stage,policy=name,lat=l,changed=int((rr!=z['r']).sum()),**H.score(q,g,z,rr,l)))
  cash,kn=R.grade(q,g,z['f'],z['s'],rr,0);bas,bk=R.grade(q,g,z['f'],z['s'],z['r'],0);common=kn&bk;tiers.append(dict(month=m,config=c,stage=stage,policy=name,n=len(rr),large=int((kn&(cash>=200)).sum()),large_lost=int((common&(bas>=200)&(cash<200)).sum()),large_gained=int((common&(bas<200)&(cash>=200)).sum()),losses=int((kn&(cash<=0)).sum()),grossloss=int(cash[kn&(cash<=0)].sum()),grosswin=int(cash[kn&(cash>0)].sum())))
 tag=f'{m}_{ci}_{stage}';pd.DataFrame(rows).to_csv(D/f'preserve_score_{tag}.csv',index=False);pd.DataFrame(tiers).to_csv(D/f'preserve_tiers_{tag}.csv',index=False);np.savez_compressed(D/f'preserve_req_{tag}.npz',ix=ix,blocks=blocks,**out);(D/f'preserve_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),events=len(z['x']),sha=hashlib.sha256((D/f'preserve_req_{tag}.npz').read_bytes()).hexdigest())));print('PRESERVE EVAL',tag,len(ix),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fit(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),sys.argv[3])
