import os,sys,pathlib,json,ctypes as C,heapq,collections
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'HFT09'))
import run09 as P
from run09 import np,pd,R,V,U,A7,G,B,A,TARGET,LAT,WINDOWS,WEIGHTS
L=C.CDLL(str(D/'trajectory.so'));L.trajectory.argtypes=[C.c_void_p]*4+[C.c_int,C.c_void_p]
# Reduced geometry by blocks: state, fast market, long lookbacks, within-trade trajectory.
def geom(q,z):
 o=np.zeros((len(z['f']),24),'f4');L.trajectory(U.ptr(q),U.ptr(z['f']),U.ptr(z['s']),U.ptr(z['j']),len(o),U.ptr(o));x=P.base(z)[:,:89];return np.ascontiguousarray(np.column_stack([x,o]),'f4')
def pack(q,z,ci,ix):
 v=z['av']/100.;k=z['ak'].all(2);d=v.min(2)-v[:,0,:].min(1)[:,None];# paired worst-delay improvement, not difference of worst fills
 d=(v-v[:,0:1,:]).min(2);return dict(X=geom(q,z),s=z['s'],t=q['t'][z['j']],f=z['f'],j=z['j'],ix=ix,ci=np.full(len(ix),ci,'i1'),y=z['y'],known=z['known'],d=d.astype('f4'),av=v.astype('f4'),ak=k,mat=z['mat'],ar=z['ar'])
def cat(a):return {k:np.concatenate([x[k] for x in a]) for k in a[0]}
def take(a,u):return {k:v[u] for k,v in a.items()}
def data(m,ci=0):
 q=R.raw(m);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m,R.CF[ci],q,g);st=U.baseline(q,f,r);return q,g,pre,f,s,r,st
def extract(m):
 q,g,pre,f,s,r,st=data(m);out=[];seen=set()
 # Reuse exact archived HFT07 requests across all saved R99 populations, excluding duplicate paths.
 for p in sorted((D.parent/'HFT09').glob(f'*req_{m}_0_*.npz')):
  with np.load(p) as a:ix=a['ix'];pa=a['parent'];u=np.array([int(x) not in seen for x in ix]);seen.update(map(int,ix));ix=ix[u];pa=pa[u]
  if not len(ix):continue
  z,i=P.proposals(q,pre,f[ix],s[ix],pa,st[ix]);out.append(pack(q,z,0,ix[i]))
 # Source teacher: first tier crossings and prefix-only geometry, independent target population.
 sf,ss,sr=V.read(m,'source',q,g);rng=np.random.default_rng(10010+m);ix=np.sort(rng.choice(len(sf),min(6000,len(sf)),False));end=sf[ix]+sr[ix]+1;z,i=P.events(q,pre,sf[ix],ss[ix],end,True);src=pack(q,z,-1,ix[i]);ev=end[i];recorded=np.where(z['s']==0,q['b'][ev]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][ev]-2)/100.;src['recorded']=recorded;src=take(src,(recorded>0)&src['known']);np.savez_compressed(D/f'teacher_{m}.npz',**src)
 if out:
  a=cat(out);assert len(np.unique(a['ix']))==len(a['ix']);np.savez_compressed(D/f'actual_{m}.npz',**a);n=len(a['ix'])
 else:n=0
 print('EXTRACT',m,n,len(src['ix']),len(seen),flush=True)
def load(p):
 with np.load(p) as a:return {k:a[k] for k in a.files}
# Geometric nearest path distribution. Weight state/age, fast geometry and both path clocks independently.
# Train actual and positive teacher distributions separately; teacher not a probability denominator.
W=np.r_[np.array([3,3]+[1]*14),np.full(60,.40),np.full(13,.5),np.full(16,1.5),np.full(8,1.0)].astype('f4');assert len(W)==113

def near(x,s,book,limit=64,weight=None):
 ids=np.flatnonzero((book['s']==s)&book['known']);
 if not len(ids):return ids,np.empty(0)
 dist=((book['X'][ids]-x)**2*W).sum(1)/W.sum();k=min(limit,len(ids));p=np.argpartition(dist,k-1)[:k];ids=ids[p];d=dist[p];w=np.exp(-d/max(.025,float(np.median(d))))
 if weight is not None:w*=weight[ids]
 return ids,w

def predict(z,X,book,teacher,prior_p,prior_a,variant):
 n=len(X);scores=np.full((n,A),-1e6);prob=np.zeros((n,5));risk=np.zeros((n,A));loss=np.zeros_like(risk);support=np.zeros(n);srcpeak=np.zeros(n);actualmean=np.zeros(n)
 for i,x in enumerate(X):
  ss=int(z['s'][i]);ids,w=near(x,ss,book,64);ti,tw=near(x,ss,teacher,96);p0=prior_p[i];a0=prior_a[i];mark=z['x'][i,0];
  # positive teacher contributes peak magnitude/timing, not unconditional frequency.
  if len(ti):srcpeak[i]=np.average(teacher['y'][ti,0],weights=tw)
  sw=w.sum();support[i]=sw;pp=np.array([p0[7],p0[8],p0[9],p0[10],p0[11]])
  if len(ids):
   obs=book['y'][ids,0];freq=np.array([np.average(obs>=t,weights=w) for t in [2,3,5,7,10]]);pp=(12*pp+sw*freq)/(12+sw);actualmean[i]=np.average(obs,weights=w)
  prob[i]=pp
  for a in range(1,A):
   base=a0[a,0]-a0[0,0];tail=a0[a,2]-a0[0,2];bad=max(0,-a0[a,4]);u=book['ak'][ids,a]&book['ak'][ids,0] if len(ids) else np.empty(0,bool);ww=w[u];jj=ids[u];den=ww.sum();
   if den:
    d=book['d'][jj,a];v=book['av'][jj,a].min(1);ref=book['av'][jj,0].min(1);gain=np.average(d,weights=ww);neg=np.average(np.maximum(-d,0),weights=ww);pg=np.average((v>=5).astype(float)-(ref>=5).astype(float),weights=ww);pbad=np.average(d<-.5,weights=ww);coverage=(den+12*a0[a,5])/(sw+12)
   else:gain=base;neg=bad;pg=tail;pbad=0.;coverage=a0[a,5]
   mix=den/(den+12);mu=(1-mix)*base+mix*gain;nr=(1-mix)*bad+mix*neg;tr=(1-mix)*tail+mix*pg;loss[i,a]=nr;risk[i,a]=pbad
   if variant==0:sc=mu+.5*tr-.12*nr
   elif variant==1:sc=mu+.5*tr-.35*nr+.12*pp[2]*max(0,srcpeak[i]-5)*(TARGET[a]>=500)
   else:sc=mu+.7*tr-.65*nr+.10*pp[2]*max(0,srcpeak[i]-5)*(TARGET[a]>=500)
   if coverage>=.94 and mark>=1 and mark<5 and (TARGET[a]==0 or TARGET[a]>mark*100+10):scores[i,a]=sc
 return scores,prob,loss,risk,support,srcpeak,actualmean

def replay(q,z,ii,parent,strict,sc,prob,loss,th,pr,mode=0):
 out=parent.copy();sel=np.zeros(len(parent),'i2');stats=np.zeros(6,'i8');books=[collections.deque() for _ in range(2)];cor=[collections.deque() for _ in range(2)];pending=[];seq=0
 # All proposal outcomes, including fallback, enter actual book only after fill. Corrective peak released only after witness.
 for h in np.argsort(z['j'],kind='stable'):
  j=int(z['j'][h]);now=int(q['t'][j]);s=int(z['s'][h]);mark=float(z['x'][h,0]);age=float(z['x'][h,1]);v=sc[h].copy();p=prob[h,2];
  while pending and pending[0][0]<j:
   mat,_,typ,side,record=heapq.heappop(pending);(cor if typ else books)[side].append((int(q['t'][mat]),record));stats[typ]+=1
  for b in (books[s],cor[s]):
   while b and now-b[0][0]>180000:b.popleft()
  if mode:
   for wi,win in enumerate(WINDOWS):
    for typ,b in enumerate((books[s],cor[s])):
     if typ and mode!=2:continue
     sw=np.zeros(A);sv=np.zeros(A)
     for t,(ac,m,ag,res) in reversed(b):
      if now-t>win:break
      wt=np.exp(-abs(m-mark)/1.5-abs(ag-age)/8);sw[ac]+=wt;sv[ac]+=wt*res
     if sw.any():v+=WEIGHTS[wi]*(.2 if typ else .5)*sv/(sw+8);stats[2+typ]+=int((sw>0).sum())
  valid=(np.arange(A)>0)&(v>=th)&(p>=pr);a=int(np.argmax(np.where(valid,v,-1e9))) if valid.any() else 0;i=int(ii[h]);sel[i]=a
  if a:out[i]=z['ar'][h,a]
  if mode and z['ak'][h,a].all():
   vv=z['av'][h,a].min()/100.;base=z['av'][h,0].min()/100.;# actual outcome released by exact selected fill (even fallback)
   f0=z['f'][h:h+1];s0=z['s'][h:h+1];rq=out[i:i+1];_,k,e,*_=U.fill(q,GAP,f0,s0,rq)
   if k.all():seq+=1;heapq.heappush(pending,(int(e.max()),seq,0,s,(a,mark,age,float(np.clip(vv-base-v[a] if a else 0,-5,5)))))
   if mode==2 and z['known'][h] and z['mat'][h]>=0:
    values=z['av'][h].min(1)/100.;ok=z['ak'][h].all(1)&(values>max(0,vv))&(TARGET>=500)
    if ok.any():b=int(np.argmax(np.where(ok,values,-1e9)));seq+=1;heapq.heappush(pending,(max(int(e.max()),int(z['mat'][h])),seq,1,s,(b,mark,age,float(min(5,values[b]-vv)))))
 return out,sel,stats

def evaluate(m,stage,ci=0):
 global GAP
 q,g,pre,f,s,r,st=data(m,ci);GAP=g
 path=D.parent/'HFT09'/f'req_{m}_{ci}_{stage}.npz';nl=D.parent/'HFT09'/f'nl_req_{m}_{ci}_{stage}.npz'
 if not path.exists():path=nl
 a=load(path);ix=a['ix'];parent=a['parent'];old=a['HFT06'];ff=f[ix];ss=s[ix];bb=st[ix];z,ii=P.proposals(q,pre,ff,ss,parent,bb);X=geom(q,z)
 # all prior actual proposals; January has no frozen HFT07 controller, so actual book is empty until March.
 books=[load(D/f'actual_{k}.npz') for k in range(2,m) if (D/f'actual_{k}.npz').exists()];teacher=load(D/f'teacher_{m-1}.npz');book=cat(books) if books else {k:v[:0] for k,v in teacher.items() if k!='recorded'}
 mod=np.load(P.D/f'model_{m}.npz');p,ac,t=P.predict(z,mod['tc'],mod['co1'],mod['ac1'],mod['t1'],1);zero=np.zeros(len(ix),'i2');out=dict(ix=ix,strict=bb,parent=parent,HFT06=old);rows=[];fore=[]
 for nm,rr in [('strict',bb),('HFT07',parent),('HFT06',old),('HFT09',a.get('proposal_dual',a.get('ridge',parent)))]:out[nm if nm!='HFT07' else 'HFT07']=rr;rows+=P.score(q,g,ff,ss,bb,parent,rr,zero,nm)
 for variant in range(3):
  sc,pr,loss,risk,support,srcpeak,amean=predict(z,X,book,teacher,p,ac,variant);known=z['known'];yy=z['y'];fore.append(dict(variant=variant,n=int(known.sum()),train=len(book['X']),support=float(support.sum()),brier5=float(((pr[known,2]-yy[known,9])**2).sum()),pred5=float(pr[known,2].sum()),obs5=float(yy[known,9].sum()),brier7=float(((pr[known,3]-yy[known,10])**2).sum()),pred7=float(pr[known,3].sum()),obs7=float(yy[known,10].sum()),loss_mae=float(np.abs(loss[z['ak'].all(2)&z['ak'][:,0].all(1)[:,None]]-np.maximum(0,-(z['av']-z['av'][:,0:1]).min(2)/100)[z['ak'].all(2)&z['ak'][:,0].all(1)[:,None]]).sum()),loss_n=int((z['ak'].all(2)&z['ak'][:,0].all(1)[:,None]).sum())))
  for mode in ([0,1,2] if variant==1 else [0]):
   rr,sel,stats=replay(q,z,ii,parent,bb,sc,pr,loss,.15,.15,mode);nm=f'geometry{variant}_mem{mode}';out[nm]=rr;out[nm+'_act']=sel;rows+=P.score(q,g,ff,ss,bb,parent,rr,sel,nm,stats)
 # Independent scalar prefix and contract checks.
 checks=0
 for h in range(min(12,len(ii))):
  sub={k:z[k][h:h+1] for k in ['f','s','j','x']};np.testing.assert_allclose(geom(q[:int(z['j'][h])+1],sub)[0],X[h],rtol=1e-6,atol=1e-7);checks+=X.shape[1]
  for ai in range(A):
   v,k,*_=U.fill(q,g,z['f'][h:h+1],z['s'][h:h+1],z['ar'][h,ai:ai+1]);assert np.array_equal(k[0],z['ak'][h,ai].astype(bool));assert np.array_equal(v[0,k[0]],z['av'][h,ai,k[0]]);checks+=3
 tag=f'{m}_{ci}_{stage}';np.savez_compressed(D/f'req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage,anchors=len(ii)).to_csv(D/f'score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,stage=stage).to_csv(D/f'forecast_{tag}.csv',index=False);(D/f'qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),anchors=len(ii),checks=checks,sha=R.sha(D/f'req_{tag}.npz'))));print('EVAL',tag,len(ix),len(ii),len(book['X']),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);extract(m) if sys.argv[2]=='extract' else evaluate(m,int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 0)
