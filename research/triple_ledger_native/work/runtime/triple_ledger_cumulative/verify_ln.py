"""Original LN geometry, frozen head and fusion verification on native lanes.
Original book-specific reference imitation data are regenerated only at the
completed retrospective frontier, never as online/current quote labels."""
import numpy as np, subprocess,gzip,ast,inspect,hashlib,json
from pathlib import Path

def verify(g,l):
 globals().update(g);globals().update(l)
 src=W/'original_ln/original/LN15_LN16';r1src=W/'original_ln/original/LN04_LN12_R1';r1dir=r1src/'trained';gz=W/'ln_quotes.csv.gz'
 with gzip.open(gz,'wt',compresslevel=1) as stream:
  stream.write('time,time_msc,bid,ask\n');np.savetxt(stream,np.c_[q['t']//1000,q['t'],q['b']/100.,q['a']/100.],fmt=['%d','%d','%.2f','%.2f'],delimiter=',')
 def run(name,args,out):
  with (W/out).open('wb') as f:subprocess.run([str(W/name),*map(str,args)],stdout=f,check=True)
 names15=['direct','arrival','direction','formation','barrier'];names16=['rolling_control','fib_grid','lattice','lattice_only'];
 run('ln15_probe',[gz,'score',*[src/(name+'.txt') for name in names15]],'ln15_score.bin');run('ln16_probe',[gz,'score',*[src/(name+'.txt') for name in names16]],'ln16_score.bin');run('ln_r1_original',[W/'quotes.bin','probe'],'ln_r1_probe.bin')
 D=lambda n:np.dtype([('t','i8'),('fill','i8'),('x','f4',(n,)),('p','f4',(8,))]);a=np.fromfile(W/'ln15_score.bin',D(320));b=np.fromfile(W/'ln16_score.bin',D(416));z=np.fromfile(W/'ln_r1_probe.bin',np.dtype([('t','i8'),('fill','i8'),('s','f4',(360,)),('g','f4',(112,))]));assert len(a)==len(b)==len(z);np.testing.assert_array_equal(a['x'],b['x'][:,:320]);np.testing.assert_array_equal(a['t'],z['t']);np.testing.assert_array_equal(a['fill'],z['fill']);
 # Original nonlinear fusion and original LightGBM R1 heads, frozen only.
 env={'np':np,'P':src};nodes=[x for x in ast.parse((src/'grade.py').read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='neural'];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(src/'grade.py'),'exec'),env);fusion=np.column_stack([env['neural'](a['p'],kind) for kind in ('specialists','hybrid')]);import lightgbm as lgb
 score04=lgb.Booster(model_file=str(r1dir/'LN04_R1.lgb')).predict(z['s'],num_threads=1);score12=lgb.Booster(model_file=str(r1dir/'LN12_R1.lgb')).predict(z['g'],num_threads=1)
 frame=B('hg3_ln_source_frame',[P,I,L,P,P,P]);peer=B('hg3_ln_recipient_evidence',[P,I,I,I,I,I,L,P,P,P]);meta=np.empty(18,'i8');X=np.empty(1208,'f4');pred=np.empty(26,'f8');base={};err=0.;coord=scorecoord=rejected=0
 for k,f in enumerate(f0):
  assert frame(h,k,int(f)-1,ptr(meta),ptr(X),ptr(pred)),(k,f);m=meta[:4].copy();j=int(np.searchsorted(a['t'],m[1]));assert j<len(a) and a['t'][j]==m[1] and q['t'][m[0]]==m[1] and m[2]==f-1 and m[3]==q['t'][f-1];assert a['fill'][j]<=q['t'][f]
  expected=np.concatenate([a['x'][j],b['x'][j],z['s'][j],z['g'][j]]);np.testing.assert_array_equal(X,expected);np.testing.assert_allclose(pred[:8],a['p'][j],atol=2e-7,rtol=2e-7);np.testing.assert_allclose(pred[8:16],b['p'][j],atol=2e-7,rtol=2e-7);np.testing.assert_allclose(pred[16:19],score04[j],atol=2e-7,rtol=2e-7);np.testing.assert_allclose(pred[19:22],score12[j],atol=2e-7,rtol=2e-7);np.testing.assert_allclose(pred[22:],fusion[j],atol=2e-6,rtol=2e-6);coord+=len(X);scorecoord+=len(pred);base[k]=(m,X.copy(),pred.copy());assert not frame(h,k,int(f)-2,ptr(meta),ptr(X),ptr(pred));rejected+=1
 own=np.zeros((3,2),'i8');edges=np.zeros((3,3),'i8');lm=np.empty(14,'i8');hh=np.empty(300,'f8');pp=np.empty(24,'f8');rr=np.empty(134,'f4');
 for r in range(3):
  for rs in range(2):
   for t in [-1,*[v for v in range(3) if v!=r]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(lane_count(h,r,rs,t,ts)):
      args=(h,r,rs,t,ts,k)
      if not lane_read(*args,n-1,ptr(lm),ptr(hh),ptr(pp),ptr(rr)):continue
      assert peer(*args,n-1,ptr(meta),ptr(X),ptr(pred));np.testing.assert_array_equal(meta[4:],lm);m,x,p=base[int(lm[0]//2)];np.testing.assert_array_equal(meta[:4],m);np.testing.assert_array_equal(X,x);np.testing.assert_array_equal(pred,p);coord+=len(X);scorecoord+=len(pred);cut=max(lm[5],lm[10]);assert not peer(*args,int(cut),ptr(meta),ptr(X),ptr(pred));rejected+=1
      if t<0:own[r,rs]+=1
      else:edges[t,r]+=1
 assert np.all(own>0) and all(edges[t,r]>0 for t in range(3) for r in range(3) if t!=r)
 # Original reference imitation tasks: preserve all three populations, strict
 # source coverage, exact positive/negative unique membership, and cutoff.
 # Original reference labels are NOT the native source-frame frozen scores.
 ns={'np':np};p=W/'original_ln/ln_source_contracts.py';nodes=[v for v in ast.parse(p.read_text()).body if isinstance(v,ast.FunctionDef) and v.name in ('mix','clocks')];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),ns)
 labs={};refs_out={};Dtrain=lambda n:np.dtype([('y','i4'),('w','i4'),('on','i4'),('barrier','i4'),('x','f4',(n,))]);DR=np.dtype([('t','i8'),('fill','i8'),('y','i4'),('w','i4'),('struct','f4',(360,)),('geom','f4',(112,))]);qt=q[:n-1];qpath=W/'ln_reference_quotes.bin';qt.tofile(qpath)
 # Gzip scanner requires same explicit cutoff as binary scanner.
 with gzip.open(gz,'wt',compresslevel=1) as stream:
  stream.write('time,time_msc,bid,ask\n');np.savetxt(stream,np.c_[qt['t']//1000,qt['t'],qt['b']/100.,qt['a']/100.],fmt=['%d','%d','%.2f','%.2f'],delimiter=',')
 for book_id in range(3):
  rows=[];mat=[]
  for i,br in enumerate(book):
   f=int(br[0]);mt=int(br[6] if book_id==0 else br[10]);
   if mt<0 or mt>=len(qt):continue
   if book_id==0:s=int(br[2]);e=mt
   else:
    if not br[22]:continue
    z0=(book if book_id==1 else loss)[i];v=z0[17:19] if book_id==1 else -z0[17:19]
    if v.max()<=0 or v[0]==v[1]:continue
    s=int(v.argmax());e=int(z0[19+s]);assert f+2<=e<mt
   rows.append([i,f,q['t'][f],q['t'][e],1 if s==0 else -1]);mat.append(mt)
  ref=np.asarray(rows,'i8');assert len(ref)>0 and np.all(np.diff(ref[:,2])>=0);np.savetxt(W/'ln_targets.txt',ref,fmt='%d');
  run('ln15_original',[gz,'train',W/'ln_targets.txt'],'ln15_train.bin');run('ln16_original',[gz,'train',W/'ln_targets.txt'],'ln16_train.bin');run('ln_r1_original',[qpath,'train',W/'ln_targets.txt'],'lnr1_train.bin');A=np.fromfile(W/'ln15_train.bin',Dtrain(320));G=np.fromfile(W/'ln16_train.bin',Dtrain(416));R=np.fromfile(W/'lnr1_train.bin',DR);assert len(A)==len(G) and len(R)>0;np.testing.assert_array_equal(A['x'],G['x'][:,:320]);
  for k in ('y','w','on','barrier'):np.testing.assert_array_equal(A[k],G[k]);
  clock,f,m,y,w,on=ns['clocks'](qt,ref);assert len(clock)==len(A);np.testing.assert_array_equal(y,A['y']);np.testing.assert_array_equal(w,A['w']);np.testing.assert_array_equal(on,A['on']);ok=qt['t'][f]+36000<qt['t'][-1];assert np.all(m[ok]<len(qt));R=R[R['fill']+36000<qt['t'][-1]];rj=np.searchsorted(qt['t'],R['fill'],'left');rk=np.searchsorted(qt['t'],R['t'],'right')-1;assert np.all(rj==rk+1) and np.all(qt['t'][rj]==R['fill']);
  refs_out[f'book{book_id}_refs']=ref;refs_out[f'book{book_id}_maturity']=np.array(mat,'i8');refs_out[f'book{book_id}_ln15_clock']=clock[ok];refs_out[f'book{book_id}_ln15_labels']=np.column_stack([A[k][ok] for k in ('y','w','on','barrier')]);refs_out[f'book{book_id}_ln04_clock']=rk;refs_out[f'book{book_id}_ln04_labels']=np.column_stack([R[k] for k in ('y','w')]);labs[str(book_id)]=dict(reference_events=len(ref),ln15_ln16_eligible_rows=int(ok.sum()),ln04_ln12_eligible_rows=len(R),shared_coordinates=len(A)*320,reference_label_distribution=np.bincount(A['y'][ok],minlength=3).tolist())
 np.savez_compressed(W/'ln_reference_capture.npz',**refs_out)
 return dict(status='PASS_LN_NATIVE_SOURCE_AND_REFERENCE_CONTRACT',native_feature_coordinates=coord,frozen_prediction_coordinates=scorecoord,own=own.tolist(),peers=edges.tolist(),premature_rejections=rejected,original_source_grid_rows=len(a),reference_contracts=labs,original_models=11,original_fusions=2,fit_called=False,fusion_oof_regenerated=False,scope='Frozen mathematical witness only; January replay is in original tree fitting period, not new out-of-fit predictions. Book-specific retrospective source labels independently regenerated only after completed frontier.')
