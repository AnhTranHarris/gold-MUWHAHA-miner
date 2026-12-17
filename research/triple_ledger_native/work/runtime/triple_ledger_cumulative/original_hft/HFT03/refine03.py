import run03 as A
import numpy as np,pandas as pd,ctypes as C,json,sys,hashlib
D=A.D;V,H,R=A.V,A.H,A.R;P=A.P;I=A.I;ptr=A.ptr;L=C.CDLL(str(D/'contracts.so'));L.label3.argtypes=[P,I,P,P,I,P,P,P,P,I,P,P,P];L.overlay3.argtypes=[P,I,P,P,I,P,P,P,P,P,P,I,P,P];NA=8
# Select feature families with explicit HFT observation windows. Context features are directional, not future labels.
F=np.r_[0:16,24:32,36:44,56:72,72:96]
def design(q,z,ids,tc,vc):
 x=z['x'][ids];b=np.tanh(x[:,F]);t,v,s=A.context(q,{k:(z[k][ids] if k in ['x','i','o'] else z[k]) for k in ['x','i','o','f']},vc);g=V.groups(z)[ids];teacher=np.zeros((len(ids),5),'f4');
 for gr in range(4):
  u=np.flatnonzero(g==gr);teacher[u]=np.clip(V.base(x[u],'fast')@tc[gr],0,1)
 phase=(z['r'][z['i'][ids]]==z['o'][ids]).astype('f4');return np.column_stack([np.ones(len(ids)),b,teacher,np.eye(6)[t],v,np.eye(4)[s],phase,teacher[:,2:4]*phase[:,None],b[:,:5]**2,b[:,0:1]*b[:,1:5]]).astype('f4')

def choose_rows(z):
 # pre-baseline only; baseline has not issued a close in the simulation yet, plus request itself.
 r=z['r'][z['i']];return np.flatnonzero(((r<=0)|(z['o']<=r))&((z['o']%5==1)|(z['o']==r)))
def labels(q,z,rows):
 ids=np.ascontiguousarray(z['i'][rows],'i4');rows=np.ascontiguousarray(rows,'i8');y=np.zeros((len(rows),NA,3),'i2');k=np.zeros(y.shape,'u1');tar=np.zeros((len(rows),NA),'i2');L.label3(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(z['f']),ptr(z['off']),ptr(z['o']),ptr(rows),ptr(ids),len(rows),ptr(y),ptr(k),ptr(tar));return y,k,tar

def train(q,g,z,tc,vc,cut):
 rows=choose_rows(z);rows=rows[q['t'][z['f'][z['i'][rows]]]<cut-32000];y,k,tar=labels(q,z,rows);X=design(q,z,rows,tc,vc);G=V.groups(z)[rows];ix=z['i'][rows];base=[];bk=[]
 for l in V.LAT:
  v,u=R.grade(q,g,z['f'],z['s'],z['r'],l);base.append(v[ix]);bk.append(u[ix])
 base=np.stack(base,1);bk=np.stack(bk,1);known=k.all(2)&bk.all(1)[:,None];d=(y-base[:,None,:])/100.;rob=d.min(2);co={}
 for gr in range(4):
  u=np.flatnonzero(G==gr);XX=X[u];c=np.zeros((X.shape[1],NA,5),'f4')
  for a in range(NA):
   w=known[u,a];dd=rob[u,a][w];yy=y[u,a][w];bb=base[u][w];target=tar[u,a][w];Y=np.column_stack([np.clip(dd,-10,10),(dd>=.1),(yy.min(1)>=200),(yy.min(1)>=target),np.minimum(0,dd)*(bb.min(1)>=200)]).astype('f4');c[:,a]=V.ridge(XX[w],Y)
  cov=V.ridge(XX,known[u].astype('f4'));co[gr]=(c,cov)
 return co,len(rows)
def predict(q,z,tc,vc,co):
 n=len(z['x']);score=np.full(n,-100,'f4');act=np.full(n,-1,'i1');G=V.groups(z);r=z['r'][z['i']];rows=np.flatnonzero((r<=0)|(z['o']<=r));# inference only uses current baseline request state
 for g in range(4):
  u=rows[G[rows]==g];c,k=co[g]
  for st in range(0,len(u),12000):
   ids=u[st:st+12000];X=design(q,z,ids,tc,vc);p=(X@c.reshape(len(c),-1)).reshape(-1,NA,5);cov=X@k;v=p[...,0]+.12*np.clip(p[...,1],0,1)+.10*np.clip(p[...,2],0,1)+.20*np.minimum(0,p[...,4]);v=np.where(cov>=.96,v,-100);v[z['o'][ids]==r[ids],0]=-100;aa=v.argmax(1);score[ids]=v[np.arange(len(ids)),aa];act[ids]=aa
 return np.ascontiguousarray(score),np.ascontiguousarray(act)
def replay(q,z,p,th,mode):
 v,a=p;rr=np.full(len(z['f']),-1,'i4');dg=np.zeros(8,'i8');th=np.ascontiguousarray(th,'f4');L.overlay3(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(rr),ptr(z['off']),ptr(z['o']),ptr(z['r']),ptr(v),ptr(a),ptr(th),mode,ptr(rr),ptr(dg));return rr,dg

def fit(m):
 q=R.raw(m-1);g=V.gap(q);tc,old,_=A.load(m);vc=float(np.load(D/f'fit_{m}.npz')['volcut']);f,s,r=V.read(m-1,R.CF[0],q,g);ix=V.sample(m-1,0,len(f))[0];z=V.make(q,f,s,r,ix,True);days=np.unique(q['t'][f[ix]]//86400000);cut=days[int(len(days)*.70)]*86400000;co,n=train(q,g,z,tc,vc,cut);cal=H.subset(z,np.flatnonzero(q['t'][z['f']]>=cut));p=predict(q,cal,tc,vc,co);gates={};rows=[]
 for mode,name in [(1,'recovery'),(2,'profit'),(5,'extend_loss'),(6,'extend_profit')]:
  best=0;bt=10.
  for t in [.05,.15,.30,.50]:
   rr,d=replay(q,cal,p,[t]*4,mode);ss=[H.score(q,g,cal,rr,l) for l in V.LAT];v=min(a['delta']-100*a['lost'] for a in ss);rows.append(dict(policy=name,t=t,worst=v,delta=ss[0]['delta'],changed=int((rr!=cal['r']).sum()),lost=ss[0]['lost']))
   if v>best and (rr!=cal['r']).sum()>=5:best=v;bt=t
  gates[name]=bt
 np.savez_compressed(D/f'contract_model_{m}.npz',**{f'{g}_{i}':v for g,ar in co.items() for i,v in enumerate(ar)});(D/f'contract_gate_{m}.json').write_text(json.dumps(gates));pd.DataFrame(rows).to_csv(D/f'contract_cal_{m}.csv',index=False);print('REFINE FIT',m,n,gates,flush=True)
def evaluate(m,ci,stage):
 q=R.raw(m);g=V.gap(q);tc,_,_=A.load(m);vc=float(np.load(D/f'fit_{m}.npz')['volcut']);c=R.CF[ci];f,s,r=V.read(m,c,q,g);ix,blocks=A.block(q,f,m,ci,stage);z=V.make(q,f,s,r,ix,True);gate=json.loads((D/f'contract_gate_{m}.json').read_text());a=np.load(D/f'contract_model_{m}.npz');co={g:tuple(a[f'{g}_{i}'] for i in range(2)) for g in range(4)};p=predict(q,z,tc,vc,co);rows=[];at=[];out={'ix':ix,'blocks':blocks,'reference':z['r']};dg={};
 for mode,name in [(1,'recovery'),(2,'profit'),(5,'extend_loss'),(6,'extend_profit')]:out[name],dg[name]=replay(q,z,p,[gate[name]]*4,mode)
 out['combined'],dg['combined']=replay(q,z,p,[gate['recovery'],gate['profit']]*2,3)
 for name,rr in out.items():
  if name in ('ix','blocks'):continue
  for l in V.LAT:rows.append(dict(month=m,config=c,stage=stage,policy=name,lat=l,changed=int((rr!=z['r']).sum()),extensions=int(dg.get(name,np.zeros(8))[4]),barriers=int(dg.get(name,np.zeros(8))[5]),**H.score(q,g,z,rr,l)))
  cash,kn=R.grade(q,g,z['f'],z['s'],rr,0);at.append(dict(month=m,config=c,stage=stage,policy=name,large=int((kn&(cash>=200)).sum()),losses=int((kn&(cash<=0)).sum()),grossloss=int(cash[kn&(cash<=0)].sum()),grosswin=int(cash[kn&(cash>0)].sum())))
 # independent scalar label validation on 12 sampled anchors and all actions/latencies.
 qr=choose_rows(z);qr=np.random.default_rng(133+m).choice(qr,min(12,len(qr)),replace=False);y,k,t=labels(q,z,qr);checks=0
 for b,row in enumerate(qr):
  i=z['i'][row];a=z['f'][i];j=a+z['o'][row];s=z['s'][i];e=a
  while e+1<len(q) and q['t'][e+1]<=q['t'][a]+30000 and q['t'][e+1]-q['t'][e]<=2000:e+=1
  cv=lambda u:int(q['b'][u]-q['a'][a]-2 if s==0 else q['b'][a]-q['a'][u]-2);v=cv(j);tier=next((p for p in [50,100,200,300,500,800] if p>v),v+100);tar=[v,v,v,v,v,max(0,v+25),tier if v>0 else max(0,v+50),max(200,tier) if v>0 else 100];stop=[v,v,v,v,v,v-25,v-50,v-75]
  for ac,ms in enumerate([0,100,250,500,1000,2000,3000,5000]):
   assert t[b,ac]==np.clip(tar[ac],-30000,30000);req=j if ac==0 else -1;due=min(q['t'][a]+28000,q['t'][j]+ms)
   if ac:
    for u in range(j+1,e+1):
     if q['t'][u]>=due or ac>=5 and (cv(u)>=tar[ac] or cv(u)<=stop[ac]):req=u;break
   for l,lat in enumerate(V.LAT):
    w=req+1
    while req>=0 and w<=e and q['t'][w]<q['t'][req]+lat:w+=1
    known=req>=0 and w<=e;assert known==bool(k[b,ac,l]);assert not known or y[b,ac,l]==np.clip(cv(w),-30000,30000);checks+=1
 tag=f'{m}_{ci}_{stage}';pd.DataFrame(rows).to_csv(D/f'contract_score_{tag}.csv',index=False);pd.DataFrame(at).to_csv(D/f'contract_tiers_{tag}.csv',index=False);np.savez_compressed(D/f'contract_req_{tag}.npz',**out);(D/f'contract_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),events=len(z['x']),checks=checks,sha=hashlib.sha256((D/f'contract_req_{tag}.npz').read_bytes()).hexdigest())));print('REFINE EVAL',tag,len(ix),checks,flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fit(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),sys.argv[3])
