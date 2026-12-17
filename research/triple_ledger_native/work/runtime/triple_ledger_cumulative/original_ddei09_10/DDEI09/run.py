import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,json,hashlib
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'DDEI07'));import run as A
R=A.R; L=C.CDLL(str(D/'reserve.so'));P=C.c_void_p;ptr=lambda a:a.ctypes.data
L.reserve.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P,P];L.shape.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P]
FAMS=['no_teacher','actual_teacher','ledger_teacher','regret','elastic_regret'];LAT=R.LAT
# All label surfaces are passed only to fit / QA, never to predict.
def augment(q,z):
 f,s,i,o=[np.ascontiguousarray(z[k],d) for k,d in [('f','i4'),('s','i1'),('i','i4'),('o','i4')]];n=len(i);args=[ptr(q),len(q),ptr(f),ptr(s),ptr(i),ptr(o),n];y=np.zeros((n,12),'f4');k=np.zeros(n,'i1');x=np.zeros((n,16),'f4');L.reserve(*args,ptr(y),ptr(k));L.shape(*args,ptr(x));z.update(res=y,resknown=k.astype(bool),shape=x);return z
def make(q,gap,f,s,r,ix):return augment(q,A.make(q,gap,f,s,r,ix))
def build(z,ix,nm,teacher):
 x=A.feature(z,ix,A.MOR);X=A.basis(x)
 if nm in ['actual_teacher','ledger_teacher','regret','elastic_regret']:X=np.column_stack((X,np.tanh(A.proto_pred(x,*teacher)))).astype('f4')
 if nm=='elastic_regret':X=np.column_stack((X,A.basis(np.tanh(z['shape'][ix]))[:,1:])).astype('f4')
 return X
# Separate economic regrets vs reference: positive delta=excessive hold cost, negative delta=premature exit cost for early events; reference extension reverses interpretation.
def targets(z,ix):
 d=np.clip(z['delta'][ix]/100,-15,15);rel=z['rel'][z['i'][ix]];w=d.min(1);a=A.targs(z,ix);return np.column_stack((a,np.maximum(d,0),np.maximum(-d,0),(w<-.25),(w<-1),(w<-2),(w>.25),(w>1),(w>2))).astype('f4')
def fit(z,src):
 days=np.unique(z['day']);c1=int(days[max(1,int(len(days)*.30))])*86400000;c2=int(days[max(2,int(len(days)*.65))])*86400000;T=z['entrytime'][z['i']];Ts=src['entrytime'][src['i']];mods={};teach={}
 for g in range(8):
  sm=(src['group']==g)&src['valid']&src['known']&(Ts<c1-30000);am=(z['group']==g)&z['valid']&z['known']&(T<c1-30000);teach['ledger',g]=A.proto_fit(src,np.flatnonzero(sm));teach['actual',g]=A.proto_fit(z,np.flatnonzero(am));sel=(z['group']==g)&z['valid']&(T>=c1)&(T<c2-30000);ix=np.flatnonzero(sel&z['known']);allix=np.flatnonzero(sel);resix=np.flatnonzero(sel&z['resknown']);
  for nm in FAMS:
   tc=teach['actual' if nm=='actual_teacher' else 'ledger',g];X=build(z,ix,nm,tc);co=A.ridge(X,targets(z,ix));ck=A.ridge(build(z,allix,nm,tc),z['known'][allix,None].astype('f4'));rs=A.ridge(build(z,resix,nm,tc),np.clip(z['res'][resix,:6],0,15));mods[nm,g]=(co,ck,rs)
 return teach,mods,c2
def pred(z,nm,teach,mods):
 p=np.full(len(z['x']),-1e9,'f4');reg=np.zeros((len(p),6),'f4');reserve=np.zeros((len(p),6),'f4');cov=np.zeros(len(p),'f4')
 for g in range(8):
  ix=np.flatnonzero((z['group']==g)&z['valid']);tc=teach['actual' if nm=='actual_teacher' else 'ledger',g];X=build(z,ix,nm,tc);co,ck,rs=mods[nm,g];y=X@co;cv=np.clip((X@ck).ravel(),0,1);rv=np.clip(X@rs,0,15);rp=np.clip(y[:,12:18],0,15);v=y[:,:3].min(1)
  if nm in ['regret','elastic_regret']:
   # expected positive minus negative regret, with extra premature-close cost
   v=(rp[:,:3]-1.25*rp[:,3:]).min(1);v-=.15*np.clip(y[:,19],0,1);v-=.20*np.maximum(0,-y[:,6:9].min(1));
   # reserve warning for early closure only: forecast attainable favorable path, not realized cash
   if g%2==0:v-=.10*rv[:,:3].max(1)
  p[ix]=np.where(cv>=.90,v,-1e9);cov[ix]=cv;reg[ix]=rp;reserve[ix]=rv
 return p,reg,reserve,cov
def gate(q,gap,z,teach,mods,cut):
 mask=z['entrytime']>=cut;gates={};rows=[]
 for nm in FAMS:
  p,*_=pred(z,nm,teach,mods);ths=[]
  for role in range(2):
   best=0;bt=1e9
   for t in [0,.10,.25,.50,1.]:
    a=[1e9]*2;a[role]=t;r=R.choose(z,p,a);sc=[R.score(q,gap,z,r,mask,l) for l in LAT];v=min(x['delta'] for x in sc);n=sc[0]['changes'];lost=max(x['lost'] for x in sc);sup=min(x['sup_delta'] for x in sc);rows.append(dict(model=nm,role=role,t=t,n=n,worst=v,lost=lost,sup=sup));
    if n>=25 and lost==0 and v>best:best=v;bt=t
   ths.append(bt)
  gates[nm]=ths
 return gates,rows
def qa(q,gap,z):
 a,b,c=A.qa(q,gap,z);rng=np.random.default_rng(17);p=0;v=0
 for k in rng.choice(len(z['x']),min(12,len(z['x'])),replace=False):
  j=z['i'][k];f=int(z['f'][j]);o=int(z['o'][k]);side=int(z['s'][j]);at=f+o;small={key:val for key,val in [('f',z['f'][j:j+1]),('s',z['s'][j:j+1]),('i',np.array([0])),('o',z['o'][k:k+1])]};augment(q[:at+1],small);np.testing.assert_array_equal(small['shape'][0],z['shape'][k]);p+=16
  if not z['resknown'][k]:continue
  end=np.searchsorted(q['t'],q['t'][f]+30000,side='right');req=np.arange(at,min(end,np.searchsorted(q['t'],q['t'][f]+29000,side='right')))-f
  for li,l in enumerate(LAT):
   cv,ok=R.grade(q,gap,np.full(len(req),f),np.full(len(req),side),req,l);assert ok[0];expected=[(cv[ok].max()-cv[0])/100,(cv[0]-cv[ok].min())/100,cv[0]/100,cv[ok].max()/100];np.testing.assert_allclose(z['res'][k,li::3],expected,atol=1e-6);v+=4
 return a,b,c,p,v

def new_ix(m,ci,n):
 old=np.r_[*A.choose_indices(m,ci,n),R.sample(m,ci,n,'fit'),R.sample(m,ci,n,'wide')];av=np.setdiff1d(np.arange(n),old);return np.sort(np.random.default_rng(909000+m*100+ci).choice(av,min(len(av),4000 if ci==0 else 1000 if ci<4 else 1500),replace=False))
def main(m):
 q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');scores=[];cal=[];qas=[];fore=[];atlas=[];sv={};gates={};teach={};mods={};par=0
 if m>1:
  pq=R.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4');z=augment(pq,A.loadcache(m-1,'actual'));src=augment(pq,A.loadcache(m-1,'source'));teach,mods,cut=fit(z,src);gates,cal=gate(pq,pg,z,teach,mods,cut)
  # Exact matched teacher coefficients and gate parity, using original frozen training cache.
  with np.load(D.parent/'DDEI07'/f'models_{m}.npz') as p:
   for g in range(8):
    for j in range(2):np.testing.assert_allclose(mods['ledger_teacher',g][j][:,:12] if j==0 else mods['ledger_teacher',g][j],p[f'ledger_morph_{g}_{j}'],rtol=2e-3,atol=3e-5);par+=1
  assert gates['ledger_teacher']==json.loads((D.parent/'DDEI07'/f'gates_{m}.json').read_text())['ledger_morph'];del z,src,pq,pg
 for ci,c in enumerate(R.CF+['source']):
  if c=='source':f,s,r,nver=R.source(m,q,gap)
  else:f,s,r=R.frozen(m,c,q);nver=len(f)
  if m==1:continue
  # exact old wider indices for controlled ablation, followed by new disjoint indices
  for kind,ix in [('matched',A.choose_indices(m,ci,len(f))[2]),('new',new_ix(m,ci,len(f)))]:
   z=make(q,gap,f,s,r,ix);a,b,d,e,v=qa(q,gap,z);qas.append(dict(month=m,config=c,kind=kind,n=len(ix),events=len(z['x']),prefix=a+d+e,exec=b,reserve_checks=v,verified=nver,strict_res=int(z['resknown'].sum()),coefficient_parity=par));
   if c=='source':
    for rel in [-1,1]:
     for role in [0,1]:
      for age in [0,1,2]:
       use=(z['rel'][z['i']]==rel)&((z['group']%4)//2==role)&(np.minimum((z['x'][:,1]*3).astype(int),2)==age)&z['known']&z['resknown']&(z['group']%2==0);dd=z['delta'][use,0]/100;rr=z['res'][use];atlas.append(dict(month=m,kind=kind,rel=rel,role=role,age=age,n=len(dd),premature=np.maximum(-dd,0).sum(),excess=np.maximum(dd,0).sum(),reserve=rr[:,0].sum(),adverse=rr[:,3].sum(),reserve_ge1=(rr[:,0]>=1).sum()))
    continue
   mask=np.ones(len(ix),bool);pol={'reference':z['r']}
   for nm in FAMS:
    p,reg,res,cov=pred(z,nm,teach,mods);a,b=gates[nm];pol[nm+'_profit']=R.choose(z,p,[1e9,b]);pol[nm+'_loss']=R.choose(z,p,[a,1e9]);pol[nm+'_combined']=R.choose(z,p,[a,b]);
    use=z['resknown']&z['valid'];k=z['known']&z['valid'];dr=np.clip(z['delta'][k]/100,-15,15);target=np.column_stack([np.maximum(dr,0),np.maximum(-dr,0)]);fore.append(dict(month=m,config=c,kind=kind,model=nm,n=int(use.sum()),reserve_abs=float(np.abs(res[use]-np.clip(z['res'][use,:6],0,15)).sum()),regret_n=int(k.sum()),regret_abs=float(np.abs(reg[k]-target).sum())))
   if kind=='matched':
    with np.load(D.parent/'DDEI07'/f'decisions_{m}.npz') as zz:
     for role in ['profit','loss','combined']:
      key=c+'_wide_ledger_morph_'+role;exp=z['r'].copy();exp[np.searchsorted(ix,zz[key+'_ix'])]=zz[key+'_r'];np.testing.assert_array_equal(exp,pol['ledger_teacher_'+role])
   for nm,rr in pol.items():
    for lat in LAT:scores.append(dict(month=m,config=c,kind=kind,policy=nm,lat=lat,**R.score(q,gap,z,rr,mask,lat)))
    if nm!='reference':ii=np.flatnonzero(rr!=z['r']);sv[c+'_'+kind+'_'+nm+'_ix']=ix[ii];sv[c+'_'+kind+'_'+nm+'_r']=rr[ii]
   print(m,c,kind,len(ix),len(z['x']),flush=True)
 for name,data in [('score',scores),('cal',cal),('qa',qas),('forecast',fore),('atlas',atlas)]:pd.DataFrame(data).to_csv(D/f'{name}_{m}.csv',index=False)
 (D/f'gates_{m}.json').write_text(json.dumps(gates));np.savez_compressed(D/f'decisions_{m}.npz',**sv);np.savez_compressed(D/f'models_{m}.npz',**{f'{nm}_{g}_{j}':a for (nm,g),v in mods.items() for j,a in enumerate(v)},**{f'{nm}_{g}_t{j}':a for (nm,g),v in teach.items() for j,a in enumerate(v)});files=[D/f'{k}_{m}.{ext}' for k,ext in [('score','csv'),('qa','csv'),('cal','csv'),('forecast','csv'),('atlas','csv'),('gates','json'),('decisions','npz'),('models','npz')]];(D/f'complete_{m}.json').write_text(json.dumps({p.name:R.sha(p) for p in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
