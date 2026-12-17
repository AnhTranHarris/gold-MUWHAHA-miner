"""One chronological execution loop, original V4 lifecycle and original entry score families.
No current-entry hindsight labels supplied. Online ridge completion is an experimental
engineering extension, not a claim of historically approved coefficients or profitability.
"""
from inference_helpers import *
import argparse,importlib.util
# Load original feature and score definitions directly from preserved sources, not prior summaries.
V=pathlib.Path('/tmp/hg_recover/entry_vaults')
V16=V/'AOVL30_v16_nonlinear_policy_value_research/AOVL30_v16'
V12=V/'AOVL30_v12_independent_buy_sell_research/AOVL30_v12'
def source_module(path,names):
 e={'np':np,'pd':pd,'rng':np.random.default_rng(1624)}
 if path.name=="original_r99_research.py":
  e['A']=e['rng'].normal(0,.15,(158,48)).astype('f4');e['phase']=e['rng'].uniform(-np.pi,np.pi,48).astype('f4')
 original_defs(path,names,e);return e
r99=source_module(D/'original_r99_research.py',{'basis','statefeat','RATE'})
r61=source_module(D/'original_r61_research.py',{'basis','quality','adv','scorepack','apply'})
# Reuse bounded lifecycle forecast provider, without alternate holding/protection logic.
class PathSlice(C.Structure):
 _fields_=[(k,I) for k in ('n7','n9','ne','na')]+[(k,P) for k in ('j7','j9','je','hoff','ch7','kind','ha','ht','sc9','pr9','hp','mask9')]

PATH=C.CFUNCTYPE(I,I,C.POINTER(PathSlice))

class Lazy:
 def __init__(self,q,f,s,m,dual,a):
  self.q=q;self.f=f;self.s=s;self.m=m;self.dual=dual;self.a=a;self.blocks=collections.OrderedDict();self.blocksize=int(os.environ.get('HG_BLOCK','128'));self.nblocks=0;self.calls=0;self.npaths=0;self.refs=[];self.pre=(A.prefix(q),dict(np.load(A.D/f'model_{m}.npz')),dict(np.load(A.D/f'persist_model_{m}.npz')),dict(np.load(M.D/f'model_{m}.npz'))) if m>=2 else None
 def block(self,i):
  lo=(i//self.blocksize)*self.blocksize
  if lo not in self.blocks:
   ff=self.f[lo:lo+self.blocksize];ss=self.s[lo:lo+self.blocksize];z=cache_hft(self.q,ff,ss,self.m,self.dual,self.pre);a=copy.copy(self.a);a.bind(self.q,ff,ss);self.blocks[lo]=(z,a);self.nblocks+=1
   if len(self.blocks)>4:self.blocks.popitem(last=False)
  self.blocks.move_to_end(lo);z,a=self.blocks[lo];return z,a,i-lo
 def path(self,i,out):
  z,a,u=self.block(i);l7,r7=z['off7'][u:u+2];l9,r9=z['off9'][u:u+2];le,re=a.off[u:u+2];h0=h1=0
  if self.dual:h0,h1=z['h7off'][[l7,r7]]
  self.refs=[z['j7'][l7:r7],z['j9'][l9:r9],a.j[le:re],z['h7off'][l7:r7+1]-h0 if self.dual else None,z['ch7'][l7:r7],a.typ[le:re],z['h7act'][h0:h1] if self.dual else None,z['h7trend'][l7:r7] if self.dual else None,z['score9'][l9:r9],z['pred9'][l9:r9],z['h7pred'][h0:h1] if self.dual else None,z['mask9'][l9:r9]]
  assert all(x is None or x.flags.c_contiguous for x in self.refs);out[0]=PathSlice(r7-l7,r9-l9,re-le,h1-h0,*[ptr(x) if x is not None else None for x in self.refs]);self.npaths+=1;return 1
 def pred(self,i,h,j,history):
  z,a,u=self.block(i);h=int(a.off[u])+h;self.calls+=1;return a.pred(u,h,j,history)
lib=C.CDLL(str(D/'stream.so'))
class Feedback(C.Structure):
 _fields_=[('fill_t',C.c_int64),('ready_t',C.c_int64),('offer',I),('side',I),('net',I),('ready_ord',I)]
FB=C.CFUNCTYPE(I,I,I,C.c_int64,C.POINTER(Feedback),I,C.POINTER(Feedback),I,C.POINTER(C.c_double))
EARLY=C.CFUNCTYPE(I,I,I,I,C.POINTER(C.c_int64),I,C.POINTER(C.c_float));RELEASE=C.CFUNCTYPE(I,C.POINTER(C.c_double),I,I)
lib.configure_entry.argtypes=[P,I,I,C.c_double,C.c_double,FB,P];lib.configure_path.argtypes=[P];lib.configure_chain.argtypes=[P];lib.configure_capital.argtypes=[P,P,I];lib.configure_cliff.argtypes=[P,P,P,I,I];lib.configure_release.argtypes=[I,I,I,I,I,P];lib.entry_stat.argtypes=[I];lib.entry_stat.restype=C.c_int64
lib.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[C.c_double]*3+[I,I,I]
orig=D/'reference_v4.py';tree=ast.parse(orig.read_text());node=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Runtime');method=next(x for x in node.body if isinstance(x,ast.FunctionDef) and x.name=='callback');env={'np':np};exec(compile(ast.Module(body=[method],type_ignores=[]),str(orig),'exec'),env);original_callback=env['callback']
class Heads:
 def __init__(self,heads):self.heads=heads
 def __call__(self,x):return np.array([h if isinstance(h,float) else h.predict(x.reshape(1,-1),num_threads=1)[0] for h in self.heads],dtype='f8')

def residual(B,W,x,records,targets,prior_inverse):
 """Exact additional-observation normal equations on original feature basis.
 If G is original regularized training Gram and W the preserved fitted head,
 solve (G + Z'Z)Wnew = G W + Z'Y. Woodbury dual form, no invented score weights.
 Only the currently matured 120-second book rows enter Z/Y. Prior is immutable.
 """
 base=np.asarray(x@W,dtype='f8')
 if not len(records):return base
 z=np.asarray(B[records],dtype='f8');x=np.asarray(x,dtype='f8');W=np.asarray(W,dtype='f8')
 a=z@prior_inverse;k=a@z.T;k.flat[::len(k)+1]+=1.
 return base+(a@x)@np.linalg.solve(k,np.asarray(targets,dtype='f8')-z@W)

class Router:
 def __init__(self,m,offers,fb,frozen=False,book="both",learning="historical-gram"):
  self.learning=learning;self.book=book;self.m=m;self.fallback=fb;self.frozen=frozen;self.errors=[];self.actual_calls=0;self.corrective_calls=0;self.calls=0;self.score_changes=0;self.actual_authority=0;self.corrective_authority=0;self.book_records=[{},{}];self.snapshots=[];self.cold=(fb and m<3)
  n=len(offers);self.offers=offers;self.f=offers['fill'].copy();self.parent=offers['parent'].copy()
  if frozen or self.cold:return
  with np.load(D/f'geometry_{"r61" if fb else "r99"}_{m}.npz',allow_pickle=False) as h:self.GA=[h[f'actual{s}'] for s in (0,1)];self.GV=[h[f'virtual{s}'] for s in (0,1)]
  if not fb:
   with np.load(f'/tmp/aovl16/input{m}.npz',allow_pickle=False) as z:a={k:np.ascontiguousarray(z[k][:n]) for k in ('f','mask','p','dt','t')}
   assert np.array_equal(a['f'],self.f);a['x']=np.memmap(f'/tmp/aovl16/x{m}.bin','f4','r').reshape(-1,140)[:n]
   self.B=[r99['basis'](a,s) for s in (0,1)]
   with np.load(V16/f'policy_heads_1_{m}.npz',allow_pickle=False) as h:self.A=[h[f'actual{s}'] for s in (0,1)];self.V=[h[f'virtual{s}'] for s in (0,1)]
  else:
   # R61 original parent selection + formation-specific calibrated expert. Read
   # regenerated R51 parent proposals; no archived final decisions or future labels.
   R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
   E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
   a=np.memmap(f'/tmp/aovl7/input{m}.bin',R,'r');e=np.memmap(f'/tmp/aovl11/e{m}.events',E,'r');f=np.r_[a['f'],e['f']];g=np.r_[np.zeros(len(a),'i4'),e['reason']];order=np.argsort(f,kind='stable');ii=order[np.searchsorted(f[order],self.f).clip(0,len(f)-1)];assert np.array_equal(f[ii][self.parent>=0],self.f[self.parent>=0])
   # native and event populations can overlap; pick exact original R51 selected source if overlap.
   # The preserved R51 generation gives parent identity; use only the matching source for each R51 offer.
   with np.load(f'/tmp/hg_direction_restore/month_{m:02}.npz',allow_pickle=False) as z:
    r51f=z['R51_opportunity_fill'];r51s=z['R51_opportunity_side'];self.r51=np.full(n,-1,'i1');ix=np.searchsorted(self.f,r51f);keep=ix<n;ix=ix[keep];match=self.f[ix]==r51f[keep];self.r51[ix[match]]=r51s[keep][match]
   assert np.array_equal(self.r51>=0,self.parent>=0),'R51 parent membership'
   self.g=g[ii];dc=np.concatenate([np.memmap(f'/tmp/aovl12/m{m}.native','f4','r').reshape(-1,2,80),np.memmap(f'/tmp/aovl12/m{m}.event','f4','r').reshape(-1,2,80)])[ii];x=np.concatenate([np.memmap(f'/tmp/aovl11/e{m}.native','f4','r').reshape(-1,60),np.memmap(f'/tmp/aovl11/e{m}.features','f4','r').reshape(-1,60)])[ii]
   self.B=[r61['basis'](dc,x,self.g,s) for s in (0,1)];del dc,x
   with np.load(V12/f'heads_1_{m}.npz',allow_pickle=False) as h:
    self.A=[h[f'{s}_actual'] for s in (0,1)];self.V=[h[f'{s}_virtual'] for s in (0,1)];self.probe=[self.B[s]@h[f'{s}_probe'] for s in (0,1)];self.local=[self.probe[s].copy() for s in (0,1)]
    for s in (0,1):
     for k in range(4):j=self.g==k;self.local[s][j]=.45*self.probe[s][j]+.55*(self.B[s][j]@h[f'{s}_local'][k])
   self.table=np.load(V12/f'cal_1_{m}.npz',allow_pickle=False)['R61_competing'];self.base=[(self.probe[s],self.local[s],self.B[s]@self.A[s],np.clip(self.B[s]@self.V[s],0,1)) for s in (0,1)];sc,_=r61['scorepack'](self.base);expected=r61['apply'](self.r51,sc,self.g,self.table)
   # Do not use a guessed formation mapping: fail closed if original side parity is absent.
   assert np.array_equal(expected,self.parent),f'R61 source formation mismatch {(expected!=self.parent).sum()}'
  if learning=="rolling-residual":
   # Re-use original ridge penalty on the rolling residual objective, instead
   # of double-counting historical training evidence in the 120-second learner.
   # The frozen head is the prior; this is a research integration option.
   reg=200. if fb else 220.
   def prior(w):
    g=np.eye(w.shape[0],dtype="f8")/reg;g[0,0]=1.;return g
   self.GA=[prior(w) for w in self.A];self.GV=[prior(w) for w in self.V]
 def callback(self,i,state,now,actual,na,correct,nc,out):
  try:
   self.calls+=1
   if self.frozen or self.cold:return 1
   if self.fallback and self.parent[i]<0:return 1
   aa=[actual[k] for k in range(na)] if self.book!="corrective" else [];cc=[correct[k] for k in range(nc)] if self.book!="actual" else [];assert all(r.offer<i and r.ready_t<=now and r.fill_t>now-120000 and r.ready_ord<self.offers[i]['decision'] for r in aa+cc)
   self.actual_calls+=bool(aa);self.corrective_calls+=bool(cc)
   for book,records in zip(self.book_records,(aa,cc)):
    for r in records:book[r.offer]=(r.side,r.net,r.fill_t,r.ready_t,r.ready_ord)
   self.snapshots.append((i,na,nc,len(aa),len(cc),sum(r.net for r in aa),sum(r.net for r in cc)))
   preds=[];basepred=[];da=np.zeros(2);dv=np.zeros(2)
   for s in (0,1):
    x=self.B[s][i];a=[r for r in aa if r.side==s];ai=[r.offer for r in a];v=[r.offer for r in cc];base=x@self.A[s];bv=x@self.V[s]
    if self.fallback:
     ay=np.array([[r.net>0,np.arcsinh(r.net/100.),r.net>20] for r in a],'f8').reshape(-1,3);vy=np.array([r.side==s for r in cc],'f8');ap=residual(self.B[s],self.A[s],x,ai,ay,self.GA[s]);vp=np.clip(residual(self.B[s],self.V[s],x,v,vy,self.GV[s]),0,1)
     preds.append((self.probe[s][i:i+1],self.local[s][i:i+1],np.asarray(ap).reshape(1,-1),np.asarray(vp).reshape(1)))
     basepred.append((self.probe[s][i:i+1],self.local[s][i:i+1],np.asarray(base).reshape(1,-1),np.clip(np.asarray(bv).reshape(1),0,1)))
    else:
     ay=np.array([[r.net/100.,r.net>0] for r in a],'f8').reshape(-1,2);vy=np.array([[r.side==s] for r in cc],'f8').reshape(-1,1);ap=residual(self.B[s],self.A[s],x,ai,ay,self.GA[s]);vp=residual(self.B[s],self.V[s],x,v,vy,self.GV[s])[0];da[s]=.25*(np.clip(ap[1],0,1)-np.clip(base[1],0,1))+.10*(np.clip(ap[0],-2,8)-np.clip(base[0],-2,8));dv[s]=.20*(np.clip(vp,0,1)-np.clip(bv[0],0,1));out[s]=da[s]+dv[s]
   if self.fallback:
    z=int(self.r51[i]);g=int(self.g[i]);expert,th=self.table[g,z]
    def side(p):
     sc,_=r61['scorepack'](p);return 1-z if sc[0,int(expert)]*(1-2*z)>th else z
    sd=side(preds);without_a=[(p[0],p[1],b[2],p[3]) for p,b in zip(preds,basepred)];without_v=[(p[0],p[1],p[2],b[3]) for p,b in zip(preds,basepred)];self.actual_authority+=sd!=side(without_a);self.corrective_authority+=sd!=side(without_v);out[0]=sd;out[1]=float(bool(aa or cc));return 2
   def pick(d):
    score=self.offers[i]['scores'][state].astype('f8')-self.threshold+d
    return int(np.argmax(score)) if score.max()>0 else -1
   full=pick(da+dv);self.actual_authority+=full!=pick(dv);self.corrective_authority+=full!=pick(da)
   self.score_changes+=bool(out[0] or out[1]);return 1
  except Exception as e:
   import traceback;traceback.print_exc();self.errors.append(repr(e));return 0

def run(m,limit,capital,lat,frozen,book="both",learning="historical-gram"):
 q0=np.memmap(RAW/f'month{m:02}.bin',Q,'r');q=q0[:limit] if limit else q0;nreal=len(q);offers=np.fromfile(OFF/f'offers{m}.bin',OFFER);offers=np.ascontiguousarray(offers[offers['fill']<nreal]);assert len(offers)>0 and np.all(offers['fill']==offers['decision']+1)
 f=np.repeat(offers['fill'],2).astype('i4');s=np.tile(np.array([0,1],'i1'),len(offers));fb,buy,sell=map(float,(OFF/f'args{m}').read_text().split());router=Router(m,offers,bool(fb),frozen,book,learning);router.threshold=np.array([buy,sell]);print('ROUTER READY',m,len(q),len(offers),'fallback',bool(fb),flush=True)
 a=Protection(q,f,s,m);lazy=Lazy(q,f,s,m,False,a) if m>=2 else None
 def path(i,out):
  try:return lazy.path(i,out)
  except Exception as e:a.errors.append(repr(e));return 0
 def early(i,h,j,hist,n,out):
  try:
   history=np.ctypeslib.as_array(hist,shape=(n,)) if n else np.empty(0,'i8');np.ctypeslib.as_array(out,shape=(65,))[:]=lazy.pred(i,h,j,history);return 1
  except Exception as e:a.errors.append(repr(e));return 0
 pc=PATH(path) if lazy else None;cb=EARLY(early) if m>=2 else None;rf=FB(router.callback)
 if m>=4:
  a.pflat={k:Heads(v[0]) for k,v in a.cap.models.items()};a.dflat={k:Heads(v[0]) for k,v in a.cap.direct.models.items()};a.groups={k:len(np.unique(v[1]['g'])) for k,v in a.cap.direct.models.items()};a.n_release=a.n_veto=0;env['IDX']=a.IDX;rb=RELEASE(lambda x,n,stage:original_callback(a,x,n,stage))
 else:rb=None
 lib.configure_entry(ptr(offers),len(offers),int(fb),buy,sell,rf,C.cast(cb,P) if cb else None);lib.configure_path(C.cast(pc,P) if pc else None);lib.configure_chain(ptr(a.chain));xp=np.zeros((1,5),'f4');lib.configure_capital(ptr(a.ep),ptr(xp),int(m>=2));lib.configure_cliff(*((ptr(a.cliff['nodes']),ptr(a.cliff['roots']),ptr(a.cliff['ends']),6,0) if a.cliff else (None,None,None,0,0)));lib.configure_release(-1,-1,-1,0,2,C.cast(rb,P) if rb else None)
 n=len(f);st=np.array([capital*100,capital*100,capital*100,0,0,capital*100,1e20,1e20,0,0,0],'f8');o=np.zeros((n,16),'i8');o[:,1:5]=-1;diag=np.zeros(36,'i8');off=np.zeros(n+1,'i4');empty=np.empty(0,'i4');dummy=np.zeros(65,'f4')
 lib.stream(ptr(q),nreal,nreal,ptr(f),ptr(s),n,ptr(off),ptr(empty),ptr(empty),ptr(off),ptr(empty),ptr(empty),ptr(empty),ptr(empty),2,lat,1,ptr(st),ptr(o),ptr(diag),ptr(off),ptr(empty),ptr(empty),ptr(dummy),0.,a.weight,a.buffer,13 if m>=2 else 0,1,0)
 assert not a.errors and not router.errors,(a.errors,router.errors);u=o[:,14]>0;ff=f[u];ss=s[u];jj=o[u,1];v=o[u,5];assert np.array_equal(v,np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));assert (jj>ff).all() and v.sum()==round(st[0]-capital*100);stats=[lib.entry_stat(i) for i in range(10)];assert stats[0]==len(offers) and stats[2]==int((o[:,0]==1).sum()) and stats[3]==u.sum();assert np.all((o[::2,0]==5)|(o[1::2,0]==5));assert st[9]<=3
 meta=dict(book=book,learning=learning,month=m,quotes=nreal,offers=len(offers),frozen=frozen,cold_start=router.cold,fallback=bool(fb),requests=stats[1],fills=stats[2],closed=stats[3],actual_records=stats[4],positive_corrective_records=stats[5],censored_or_nonpositive=stats[6],feedback_active_decisions=stats[7],changed_decisions=stats[8],expired_requests=stats[9],actual_feedback_calls=router.actual_calls,corrective_feedback_calls=router.corrective_calls,actual_decision_authority=router.actual_authority,corrective_decision_authority=router.corrective_authority,hft07_commits=int(o[:,8].sum()),hft09_selected=int((o[:,9]>0).sum()),early_exits=int(diag[19]),net_cents=int(v.sum()),min_equity=st[2]/100,life_policy='original_V4_mode13_HFT07_HFT09_PLERCI27')
 name=D/f'm{m:02}_{nreal}_{capital}_{lat}_{"frozen" if frozen else "online" if book=="both" else book}{"_rolling" if learning=="rolling-residual" else ""}';np.savez_compressed(name.with_suffix('.npz'),f=f,s=s,o=o,diag=diag,state=st,stats=stats,book_actual=np.array([(k,*v) for k,v in sorted(router.book_records[0].items())],dtype='i8').reshape(-1,6),book_corrective=np.array([(k,*v) for k,v in sorted(router.book_records[1].items())],dtype='i8').reshape(-1,6),book_snapshots=np.array(router.snapshots,dtype='i8').reshape(-1,7));name.with_suffix('.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('month',type=int);p.add_argument('--limit',type=int,default=250000);p.add_argument('--capital',type=int,default=500);p.add_argument('--latency',type=int,default=0);p.add_argument('--frozen',action='store_true');p.add_argument('--book',choices=['both','actual','corrective'],default='both');p.add_argument('--learning',choices=['historical-gram','rolling-residual'],default='historical-gram');a=p.parse_args();run(a.month,a.limit,a.capital,a.latency,a.frozen,a.book,a.learning)
