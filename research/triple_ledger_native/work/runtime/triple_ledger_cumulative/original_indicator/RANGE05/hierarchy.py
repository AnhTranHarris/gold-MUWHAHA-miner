import research as R
import numpy as np,pandas as pd,ctypes as C,pathlib,sys,hashlib,json
D=R.D;B=R.B;T=R.T;O=D/'hierarchy';O.mkdir(exist_ok=True);M=R.M;U=R.U;P=R.P;L=P.L;ptr=P.ptr
L.books.argtypes=[C.c_void_p]*6+[C.c_int,C.c_void_p]

def memory(a,m):
 p=T/f'books{m}.npy'
 if p.exists():return np.load(p)
 t=np.ascontiguousarray(a['ts'],'i8');mat=np.ascontiguousarray(a['time']+32000,'i8');g=np.ascontiguousarray(a['g']*2+a['s'],'i4');k=np.ascontiguousarray(a['k'].all((1,2,3)),'u1');y=np.ascontiguousarray(a['y'][:,:,0,:].min(2),'i4');best=np.ascontiguousarray(a['y'].min(3).max(2),'i4');x=np.zeros((len(t),40),'f4');args=[t,mat,g,k,y,best];assert (np.diff(t)>=0).all() and (np.diff(mat)>=0).all();L.books(*[ptr(z) for z in args],len(t),ptr(x));checks=0
 for i in np.random.default_rng(5510+m).choice(len(t),32,replace=False):
  for w,ms in enumerate([7000,14000,45000,180000]):
   j=np.flatnonzero((mat<t[i])&(mat>=t[i]-ms)&(g==g[i])&k.astype(bool)&(np.arange(len(t))<i));v=y[j]/100.;b=best[j]/100.;den=max(1,len(j));want=np.column_stack([np.full(2,np.log1p(len(j))),v.sum(0)/den,(v>0).sum(0)/den,(b>0).sum(0)/den,np.maximum(b,0).sum(0)/np.maximum(1,(b>0).sum(0))]);np.testing.assert_allclose(x[i].reshape(4,2,5)[w],want,rtol=1e-5,atol=1e-6);checks+=10
 np.save(p,x);(O/f'books_{m}.json').write_text(json.dumps(dict(month=m,paths=len(t),checks=checks,support=[int((x[:,w*10]>0).sum()) for w in range(4)],sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())));return x

def pack(a,s,kind):
 b=R.feat(a,s,'current' if kind=='current' else 'bilateral');
 if kind=='memory':
  v=a['books'].reshape(-1,4,2,5)[:,:,([0,1] if s==0 else [1,0])].reshape(-1,40);b=np.column_stack([b,np.tanh(v)])
 return np.ascontiguousarray(b,'f4')

def label(a,s):
 # Directional attainable robust value: best available action, not a causal return.
 best=a['y'].min(3).max(2)/100.;v=best[:,s];o=best[:,1-s];d=v-o;return np.column_stack([v,d,v>0,v>=2,v>=5,d>0,np.maximum(v,0),np.maximum(-v,0)]).astype('f4')

def load(m):
 a=R.load(m);a['books']=memory(a,m);return a

def train(m):
 p=T/f'htrain{m}.npz'
 if p.exists():return dict(np.load(p))
 a=load(m);tr,ca=M.split(a);idx=np.flatnonzero(tr&a['k'].all((1,2,3))&a['rk'].all(1));idx=np.sort(np.random.default_rng(5590+m).choice(idx,min(18000,len(idx)),replace=False));d={}
 for s in [0,1]:
  d[f'y{s}']=label(a,s)[idx]
  for kind in ['current','bilateral','memory']:d[f'{kind}{s}']=pack(a,s,kind)[idx]
 np.savez(p,**d);return d

def fit(hist,kind):return {str(s):R.solve(np.concatenate([a[f'{kind}{s}'] for a in hist]),np.concatenate([a[f'y{s}'] for a in hist]),.055) for s in [0,1]}

def forecast(a,c,kind):return np.stack([pack(a,s,kind)@c[str(s)] for s in [0,1]],1)

def target_values(a,m,kind,c):
 # Reuse unchanged prior-family target model. No refit after viewing evaluation months.
 p=[];t=[]
 for s in [0,1]:
  x=R.feat(a,s,kind);b=c[f'{kind}_b{s}'].reshape(len(x[0]),15,10)[:,:,[0,1,2,3,4,7]].reshape(len(x[0]),-1);v=(x@b).reshape(-1,15,6);p.append(v)
  tx=np.column_stack([x[:,:239],x[:,245:]]);tt=np.clip(tx@c[f'{kind}_t{s}'],0,1);t.append(tt[:,1:]+.25*tt[:,:1])
 return np.stack(p,1),np.stack(t,1)

def select(a,h,p,t,mode):
 # Select direction first, then target. Pairwise direction margin is antisymmetrized.
 v=h[:,:,1];edge=.5*(v[:,1]-v[:,0]);decomp=np.maximum(h[:,:,6],0)-np.maximum(h[:,:,7],0);edge2=decomp[:,1]-decomp[:,0]
 if mode=='value':ed=edge
 elif mode=='teacher':ed=.6*edge+.4*edge2+.25*(t[:,1].max(1)-t[:,0].max(1))
 elif mode=='probability':ed=.65*edge+.35*(np.clip(h[:,1,5],0,1)-np.clip(h[:,0,5],0,1))+.25*(t[:,1].max(1)-t[:,0].max(1))
 else:raise ValueError(mode)
 s=(ed>0).astype('i1');i=np.arange(len(s));u=p[:,:,:,:3].min(3)+.8*p[:,:,:,4]+.1*p[:,:,:,5]+(.2*t if mode!='value' else 0);j=u[i,s].argmax(1);score=u[i,s,j];# cost of selecting a new direction is learned from expected outcomes, not a fixed timer label.
 return s*15+j,score

def run(m):
 a=load(m);n=len(a['s']);i=np.arange(n);s=a['s'];fallback=(s.copy(),a['rq'].copy(),np.full(n,-1,'i2'));pol={'strict':fallback};z=np.load(D/'menu'/f'decisions_{m}.npz');pol['range04']=tuple(z['range04_'+q] for q in ['side','request','nomination']);z.close();rows=[];co={};fore=[];modes={'current':['value'],'bilateral':['value','teacher'],'memory':['value','teacher','probability']}
 if m>1:
  old=load(m-1);hist=[train(j) for j in range(max(1,m-3),m)];c0=dict(np.load(D/f'fit_{m}.npz'));targets={}
  for kind in modes:
   c=fit(hist,kind);h0=forecast(old,c,kind);h=forecast(a,c,kind);targkind='current' if kind=='current' else 'bilateral'
   if targkind not in targets:targets[targkind]=(target_values(old,m,targkind,c0),target_values(a,m,targkind,c0))
   (p0,t0),(p,t)=targets[targkind];known=a['k'].all((1,2,3));l=np.stack([label(a,si) for si in [0,1]],1);ed=.5*(h[:,1,1]-h[:,0,1]);true=a['y'].min(3).max(2);notie=known&(true[:,0]!=true[:,1]);fore.append(dict(month=m,kind=kind,n=int(known.sum()),best_value_mae=float(np.abs(h[known,:,0]-l[known,:,0]).mean()),direction_accuracy=float(((ed[notie]>0)==(true[notie,1]>true[notie,0])).mean()),positive_brier=float(((np.clip(h[known,:,2],0,1)-l[known,:,2])**2).mean()),tail_brier=float(((np.clip(h[known,:,4],0,1)-l[known,:,4])**2).mean())))
   for mode in modes[kind]:
    name=f'hier_{kind}_{mode}';tab,rr=R.cal(old,select(old,h0,p0,t0,mode),strict=True);j,sc=select(a,h,p,t,mode);use=sc>tab[a['g'],s];pol[name]=(np.where(use,j//15,s).astype('i1'),np.where(use,a['req'][i,j//15,j%15],a['rq']).astype('i4'),np.where(use,j,-1).astype('i2'));co[name+'_threshold']=tab
    for row in rr:row.update(month=m,model=name);rows.append(row)
   for k,v in c.items():co[kind+'_'+k]=v
  np.savez_compressed(O/f'fit_{m}.npz',**co);pd.DataFrame(rows).to_csv(O/f'cal_{m}.csv',index=False);pd.DataFrame(fore).to_csv(O/f'forecast_{m}.csv',index=False)
 else:
  for kind in modes:
   for mode in modes[kind]:pol[f'hier_{kind}_{mode}']=fallback
 U.D=O;U.grade(m,a,pol);files=[O/'menu'/f'{k}_{m}.{e}' for k,e in [('score','csv'),('decisions','npz'),('period','csv.gz'),('side','csv'),('qa','csv')]];(O/f'done_{m}.json').write_text(json.dumps({str(f.relative_to(D)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in files}));print('SEALED HIERARCHY',m,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
