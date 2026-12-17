"""Reproduce source-defined zero-side state, never choose orientation from archived actions.
Compare both explicit orientations solely as a diagnostic; retain the safe zero buffer.
No fit, no calibration, no order authority. Full historical inference, not a live policy test.
"""
import os
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import hashlib,json,sys,weakref,ctypes as C
from pathlib import Path
import numpy as np
from range05_callbacks import population
from range05_source import Source,ROOT,R,QT,ptr,AI,LAT
src=Source();names=['current_cash','current_teacher','phase_cash','phase_teacher','bilateral_cash','bilateral_teacher','bilateral_competition','hier_current_value','hier_bilateral_value','hier_bilateral_teacher','hier_memory_value','hier_memory_teacher','hier_memory_probability','proposal_current_cash','proposal_current_loss','proposal_temporal_cash','proposal_temporal_loss','proposal_nonlinear_cash','proposal_nonlinear_loss']
raw=Path(sys.argv[1]);months=list(map(int,sys.argv[2:]));assert months
pins={Path(p).name:h for h,p in (x.split() for x in (R/'inherited_scratch_cache.sha256').read_text().splitlines()) if '/raw/' in p}
# Safe lifetime witness: no access through released memory, no undefined dereference.
owner=[]
def temporary_ptr(a):owner.append(weakref.ref(a));return a.ctypes.data
unused=temporary_ptr(np.zeros(100,'i1'));assert owner[-1]() is None
# The original archived code explicitly asks for zero orientation, but pointer alone does not retain owner.
source=ROOT/'original_range05/HFT_RANGE03/prepare.py';assert "ptr(np.zeros(len(uni),'i1'))" in source.read_text()

def batch_targets(q,f):
 t=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);a=np.ascontiguousarray(q['a']);gap=np.r_[0,np.cumsum(np.diff(t)>2000,dtype='i4')];n=len(f);ys=[];ks=[];rr=[]
 for side in (0,1):
  sd=np.full(n,side,'i1');anchors=np.full((n,2),-1,'i4');req=np.empty((n,2,21),'i4');timer=np.zeros(n,'i4');src.menu.requests(ptr(q),len(q),ptr(f),ptr(sd),ptr(timer),n,ptr(anchors),ptr(req));req=np.ascontiguousarray(req[:,0,AI]);rt=np.where(req<0,t[f,None]+(-req-1),t[np.maximum(req,0)]);start=np.where(req<0,np.searchsorted(t,rt,'right'),req+1);assert np.all(rt>=t[f,None]);assert np.all(rt-t[f,None]<=26500);v=[];k=[]
  for lat in LAT:
   e=np.maximum(start,np.searchsorted(t,rt+lat));ee=np.minimum(e,len(q)-1);cov=(e<len(q))&(gap[ee]==gap[f,None]);k.append(cov&(t[ee]-t[f,None]<30000));v.append(b[ee]-a[f,None]-2 if side==0 else b[f,None]-a[ee]-2)
  ys.append(np.stack(v,axis=2));ks.append(np.stack(k,axis=2));rr.append(req)
 return np.stack(ys,1),np.stack(ks,1),np.stack(rr,1)

def prediction(a,m):return np.concatenate([src.predictions_batch(a,m),src.proposal_batch(a,m)],axis=1)

def diagnostic_opposite(q,d):
 d=np.ascontiguousarray(d,'i4');n=len(d);side=np.ones(n,'i1');aa=np.ascontiguousarray(np.column_stack([d,np.full(n,-1,'i4')]),'i4');fast=np.zeros((n,2,82),'f4');src.menu.features(ptr(q),len(q),ptr(d),ptr(side),ptr(aa),n,ptr(fast));return fast[:,0,4:]

results=[]
for m in months:
 p=raw/f'month{m:02}.bin';digest=hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert digest==pins[p.name];q=np.memmap(p,QT,'r');f,pop,s=population(m,q);n=len(f);a=src.geometry(q,f-1,pop,s,f,m);y,k,req=batch_targets(q,f);known=k.all((1,2,3));t=np.ascontiguousarray(q['t'][f-1],'i8');mat=np.ascontiguousarray(q['t'][f]+32000,'i8');groups=np.ascontiguousarray(a['g']*2+s,'i4');books=np.zeros((n,40),'f4');args=[t,mat,groups,np.ascontiguousarray(known,'u1'),np.ascontiguousarray(y[:,:,0,:].min(2),'i4'),np.ascontiguousarray(y.min(3).max(2),'i4')];src.geom.books(*[ptr(z) for z in args],n,ptr(books));a['books']=books
 want=np.empty((n,19),'i4')
 for off,lim,folder in [(0,7,'menu'),(7,13,'hierarchy/menu'),(13,19,'proposals/menu')]:
  with np.load(R/folder/f'decisions_{m}.npz') as z:
   np.testing.assert_array_equal(z['f'],f);np.testing.assert_array_equal(z['strict_side'],s)
   for i in range(off,lim):want[:,i]=z[names[i]+'_nomination']
 pred=prediction(a,m);got=np.where(pred[:,:,2]==1,pred[:,:,0],-1).astype('i4');ii,jj=np.where(want!=got);uniq=np.unique(ii);ex=[];explained=0
 if len(uniq):
  row={key:val[uniq].copy() for key,val in a.items()};row['fast']=diagnostic_opposite(q,f[uniq]-1);alt=prediction(row,m);altgot=np.where(alt[:,:,2]==1,alt[:,:,0],-1).astype('i4');ai=np.searchsorted(uniq,ii);match=altgot[ai,jj]==want[ii,jj];explained=int(match.sum());ex=[dict(fill=int(f[i]),policy=names[j],archive=int(want[i,j]),safe=int(got[i,j]),explicit_opposite=int(altgot[h,j]),opposite_matches=bool(k0)) for i,j,h,k0 in zip(ii,jj,ai,match)]
 # The safe forecast is the only production output. Never replace it with an archived action or alternate orientation.
 # Compare scalar callbacks with full-batch values for sampled ordinary and mismatched anchors.
 sample=np.unique(np.r_[np.random.default_rng(5512+m).choice(n,min(48,n),replace=False),uniq]);maxerr=0.;checks=0;scalar_disagreements=0;prefix=0
 for i in sample:
  ai={key:val[i:i+1] for key,val in a.items()};z=np.vstack([src.predictions(ai,m),src.proposal(ai,m)]);np.testing.assert_allclose(z[:,1],pred[i,:,1],rtol=1e-4,atol=3e-5);maxerr=max(maxerr,float(np.max(np.abs(z[:,1]-pred[i,:,1]))));scalar_disagreements+=int(np.sum(z[:,0]!=pred[i,:,0])+np.sum(z[:,2]!=pred[i,:,2]));checks+=57
  np.testing.assert_array_equal(src.fast_state(q[:f[i]],np.array([f[i]-1],'i4')),ai['fast']);prefix+=78
 rec=dict(month=m,quotes=len(q),quote_sha256=digest,anchors=n,known=int(known.sum()),nomination_checks=n*19,archived_mismatches=len(ii),mismatch_source_rows=len(uniq),explicit_opposite_matches=explained,unexplained=len(ii)-explained,scalar_checks=checks,scalar_selection_differences=scalar_disagreements,max_scalar_score_error=maxerr,fast_prefix_checks=prefix,mismatches=ex)
 results.append(rec);print({key:val for key,val in rec.items() if key!='mismatches'},flush=True)
 out=ROOT/f'range05_archive_recovery_{m}.json';out.write_text(json.dumps(dict(status='SOURCE_DEFINED_SAFE_INFERENCE',fit_called=False,archive_unsafe_pointer_confirmed=True,months=[rec]),indent=2)+'\n')
