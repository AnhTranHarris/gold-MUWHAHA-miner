"""Independent batch-source and scalar cohort checks on genuine monthly quote prefixes."""
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import ctypes as C, numpy as np, json,sys
from range05_source import Source,QT,ROOT,R,WIDTH,ptr
from range05_callbacks import Binding,population,FRAME,TARGET,P,I,L
src=Source();lib=C.CDLL(str(ROOT/'range05_fixture.so'))
def fn(n,a,r=I):f=getattr(lib,n);f.argtypes=a;f.restype=r;return f
make=fn('make',[P,I,I,P,P,P,I,FRAME,TARGET],P);step=fn('step',[P,P,I]);read=fn('read',[P,I,L,P,P,P]);targets=fn('targets',[P,I,L,P,P,P]);release=fn('release',[P],None)
M=tuple(map(int,sys.argv[1:])) or (1,2,3,4,5,6,7,8,9);results=[]
NAMES=['current_cash','current_teacher','phase_cash','phase_teacher','bilateral_cash','bilateral_teacher','bilateral_competition','hier_current_value','hier_bilateral_value','hier_bilateral_teacher','hier_memory_value','hier_memory_teacher','hier_memory_probability','proposal_current_cash','proposal_current_loss','proposal_temporal_cash','proposal_temporal_loss','proposal_nonlinear_cash','proposal_nonlinear_loss']
for m in M:
 q=np.memmap(ROOT.parent/'work_route/raw'/f'month{m:02}.bin',dtype=QT,mode='r')[:35116];f,pop,s=population(m,q);N=len(f);b=Binding(src);h=make(ptr(q),len(q),m,ptr(f),ptr(pop),ptr(s),N,b.frame,b.target);assert h,b.errors
 try:
  for j in range(1,len(q)):assert step(h,ptr(q),j),b.errors
  a=src.geometry(q,f-1,pop,s,f,m);t=q['t'][f-1];mat=q['t'][f]+32000;teacher=np.searchsorted(q['t'],mat,'right');ys=np.zeros((N,2,15,3),'i4');ks=np.zeros_like(ys,bool);req=np.zeros((N,2,15),'i4');checks=0;rejections=0;policy=0;pred=0;archived_checks=0;mismatches=[];supports=0;admitted=0
  meta=np.zeros(7,'i8');x=np.zeros(WIDTH+1,'f4');v=np.zeros(57,'f8');yt=np.zeros(90,'i4');kt=np.zeros(90,'u1');rt=np.zeros(30,'i4');actual=np.empty((N,WIDTH+1),'f4');pp=np.empty((N,19,3),'f8')
  for i,fi in enumerate(f):
   assert read(h,i,len(q)-1,ptr(meta),ptr(x),ptr(v));assert tuple(meta[[0,1,3,4,5,6]])==(fi-1,fi,pop[i],a['g'][i],s[i],m);actual[i]=x;pp[i]=v.reshape(19,3);assert not read(h,i,int(fi)-2,ptr(meta),ptr(x),ptr(v));rejections+=1
   if teacher[i]<len(q)-1:
    assert targets(h,i,len(q)-1,ptr(yt),ptr(kt),ptr(rt));assert not targets(h,i,int(teacher[i]),ptr(yt),ptr(kt),ptr(rt));rejections+=1
    y,k,r=src.targets(q,int(fi));np.testing.assert_array_equal(yt,y.ravel());np.testing.assert_array_equal(kt,k.ravel());np.testing.assert_array_equal(rt,r.ravel());ys[i]=y;ks[i]=k;req[i]=r;checks+=210
   else:assert not targets(h,i,len(q)-1,ptr(yt),ptr(kt),ptr(rt));rejections+=1
  # Independent scalar implementation of the exact original modeled cohort book.
  books=np.zeros((N,40),'f4');groups=a['g']*2+s;known=ks.all((1,2,3));fixed=ys[:,:,0,:].min(2);best=ys.min(3).max(2)
  for i in range(N):
   for w,ms in enumerate([7000,14000,45000,180000]):
    jj=np.flatnonzero((mat<t[i])&(mat>=t[i]-ms)&(groups==groups[i])&known&(np.arange(N)<i));vv=fixed[jj]/100.;bb=best[jj]/100.;den=max(1,len(jj));want=np.column_stack([np.full(2,np.log1p(len(jj))),vv.sum(0)/den,(vv>0).sum(0)/den,(bb>0).sum(0)/den,np.maximum(bb,0).sum(0)/np.maximum(1,(bb>0).sum(0))]);books[i,w*10:(w+1)*10]=want.ravel();supports+=len(jj)>0
  a['books']=books;expected=np.column_stack([a[k].reshape(N,-1) for k in ['z','lead','fast','path','co','books','adv']]);np.testing.assert_allclose(actual,expected,rtol=1e-5,atol=2e-6);checks+=actual.size
  # Compare against original archive selections on authentic source ordinals. Only admitted nominations are saved.
  files=[R/'menu'/f'decisions_{m}.npz',R/'hierarchy/menu'/f'decisions_{m}.npz',R/'proposals/menu'/f'decisions_{m}.npz'];archives=[np.load(z) for z in files];
  for j,name in enumerate(NAMES):
   arc=archives[0 if j<7 else 1 if j<13 else 2];assert np.array_equal(arc['f'][:N],f);want=arc[name+'_nomination'][:N];got=np.where(pp[:,j,2]==1,pp[:,j,0],-1).astype('i4');ids=np.flatnonzero(want!=got);mismatches.extend([(name,int(f[k]),int(want[k]),int(got[k])) for k in ids]);archived_checks+=N;admitted+=int((got>=0).sum())
  for i in range(N):
   row={k:val[i:i+1] for k,val in a.items()};expected=np.vstack([src.predictions(row,m),src.proposal(row,m)]);np.testing.assert_array_equal(pp[i,:,0],expected[:,0]);np.testing.assert_array_equal(pp[i,:,2],expected[:,2]);np.testing.assert_allclose(pp[i,:,1],expected[:,1],rtol=1e-4,atol=2e-5);policy+=57
  rec=dict(month=m,quotes=len(q),records=N,matured=int((teacher<len(q)-1).sum()),known=int(known.sum()),coordinates=checks,policy_coordinates=policy,cohort_support_cells=supports,early_rejections=rejections,archived_nominations=archived_checks,archived_mismatches=len(mismatches),mismatch_examples=mismatches[:10],admissions=admitted);results.append(rec);print(rec,flush=True)
 finally:release(h)
(ROOT/('range05_frozen_receipt_'+''.join(map(str,M))+'.json')).write_text(json.dumps(dict(status='PASS_NATIVE_FORMULAS' if not any(r['archived_mismatches'] for r in results) else 'ARCHIVE_DISCREPANCY',months=results,fit_called=False,scope='Real recorded monthly 35116-quote prefixes, original historical R64 source population, no new authority or actual-account labeling'),indent=2)+'\n')
