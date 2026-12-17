"""Full-offer Triple Ledger research runner with original C49–51 native Dual Ledger entry.
All original ordinary-driver consumers retained; no economic projection or observer bypass.
Explicit original specialist mode; not a qualified new policy or a continuous nine-month result.
Native independent Maximum Loss adviser and reciprocal specialist handoff.
Requires independently calibrated full-offer banks; no unqualified authority promotion.
"""
import sys

def run_month(month, nq=-1, *, r99_shadow_provider=None, r99_shadow_sink=None, shadow_authorized=False, ln4344_receiver_sink=None, entry_directory=None, original_mode=0, loss_entry_directory=None, joint_entry_consumer=None, route_entry_directory=None):
    """Run the consolidated native research engine. The default remains
    connection-only. A later separately authorized research caller may supply
    independently fitted native R99 banks and a publication sink; the
    protected execution route is never overridden by these shadow outputs.
    No model fitting occurs in this driver.
    """
    if (r99_shadow_provider is not None or r99_shadow_sink is not None) and not shadow_authorized:
        raise PermissionError('independent R99 shadow inference requires separate authorization')
    if r99_shadow_sink is not None and r99_shadow_provider is None:
        raise ValueError('publication sink requires an independent forecast provider')
    old_argv=sys.argv[:]
    try:
        return _run_month(int(month), int(nq), r99_shadow_provider, r99_shadow_sink, ln4344_receiver_sink, entry_directory, original_mode, loss_entry_directory, joint_entry_consumer, route_entry_directory)
    finally:
        sys.argv[:]=old_argv

def _run_month(month, nq, r99_shadow_provider, r99_shadow_sink, ln4344_receiver_sink=None, entry_directory=None, original_mode=0, loss_entry_directory=None, joint_entry_consumer=None, route_entry_directory=None):
    import os,sys,pathlib,json
    from functools import lru_cache
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
    W=pathlib.Path(__file__).resolve().parent
    cache_root=pathlib.Path(os.environ.get('TL_FULL_CACHE',str(W.parent/'tl_full_v12_cache')))
    output=pathlib.Path(os.environ.get('TL_OUTPUT_DIRECTORY',str(W.parent/'tl_run_results/inherited_full_offer')))
    if entry_directory is None:entry_directory=W.parent/'tl_run_results/inherited_dual_entry'
    if not 0<=original_mode<=16:raise ValueError('original C49 specialist mode 0–16 required')
    if month==1 and original_mode!=0:raise ValueError('January has no original fitted adviser bank; use original cold-start mode 0')
    output.mkdir(parents=True,exist_ok=True)
    protected=W.parent/'V5R03_PROTECTED'
    raw=W.parent/'tl_range05_scratch/raw'
    os.environ['AOVL_V2_SOURCE']=str(W/'original_v2')
    os.environ.pop('V6_SOURCE_STATE_REPLAY',None);os.environ['V16_NATIVE_UNION']='1'
    for key in ('V9','V10','V11','V11_EVENT','V12','V13','V14','V15','V16','V17','V18','V19','V20','V21'):os.environ['ENABLE_'+key]='1'
    sys.argv=[str(W/'run_native.py'),'v8']
    """Original native reciprocal consumer integration verification (real recorded quotes).
    No model fitting or new entry/exit policy. Original scheduled sides, mode 0 lifecycle control.
    """
    import os
    for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
    import sys,ctypes as C,hashlib,json,subprocess,ast,traceback
    from pathlib import Path
    import numpy as np,pandas as pd
    _exact_detail=np.testing.assert_array_equal
    def exact(a,b):
     if not np.array_equal(a,b,equal_nan=True):_exact_detail(a,b)

    W=Path(__file__).resolve().parent
    sys.path.insert(0,str(W/'original_v1'))
    import aovl30 as V1
    P=C.c_void_p; I=C.c_int; L=C.c_int64; F=C.c_double
    ptr=lambda x:x.ctypes.data
    QT=V1.QT
    sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
    # Original source labels and original V1 ledger comparator, not rewritten math.
    H= C.CFUNCTYPE(I,P,I,P); O=C.CFUNCTYPE(I,P,I,I,P,P); G=C.CFUNCTYPE(I,L,I,I,L,L,L,L,P,P,P); R=C.CFUNCTYPE(I,P,I,P); RL=C.CFUNCTYPE(I,P,I,I,P,P)
    errors=[]; counts=dict(history=0,oracle=0,grader=0,r1_infer=0,r1_label=0)
    def arr(p,dtype,n):return np.frombuffer((C.c_char*(np.dtype(dtype).itemsize*n)).from_address(p),dtype,count=n)
    def tape(p,n):return arr(p,QT,n)
    # Native handles borrow one immutable pinned quote tape. Reuse exact
    # original pure-function results only for the identical received prefix.
    @lru_cache(maxsize=8192)
    def _history_received(p,n):
     received=tape(p,n);return V1.history(received['t'],received['b'],received['a'],n-1,V1.CLOCKS).ravel().tobytes()
    @lru_cache(maxsize=8192)
    def _oracle_received(p,n,f):
     received=tape(p,n);z,*m=V1.oracle(received['t'],received['b'],received['a'],f);return z.ravel().tobytes(),tuple(m)
    @H
    def history(p,n,out):
     try:
      v=_history_received(p,n) if p==ptr(q) else _history_received.__wrapped__(p,n)
      arr(out,'f8',300)[:]=np.frombuffer(v,'f8');counts['history']+=1;return 1
     except BaseException:errors.append(traceback.format_exc());return 0
    @O
    def oracle(p,n,f,out,meta):
     try:
      z,m=_oracle_received(p,n,f) if p==ptr(q) else _oracle_received.__wrapped__(p,n,f)
      arr(out,'f8',24)[:]=np.frombuffer(z,'f8');arr(meta,'i8',5)[:]=m;counts['oracle']+=1;return 1
     except BaseException:errors.append(traceback.format_exc());return 0
    GF=['best_trade_cents','best_action_cents','same_side_peak_cents','opposite_side_peak_cents','direction_regret_cents','reference_exit_comparable','exit_regret_cents','total_trade_regret_cents','wait_inclusive_regret_cents','direction_correct_exclusive','strict_continuity']
    @lru_cache(maxsize=32768)
    def _grade_values(id,s,c,ms,es,f,e,zbytes,mbytes):
     z=np.frombuffer(zbytes,'f8');m=np.frombuffer(mbytes,'i8')
     d=pd.DataFrame(dict(original_row=[id],side=['SELL' if s else 'BUY'],aligned_net_cents=[c],reference_hold_ms=[es-ms],entry_time_msc=[ms],exit_time_msc=[es]));return V1.ledger(d,1,np.array([[f,e,1,1]],'i8'),z.reshape(1,2,12),m.reshape(1,5)).iloc[0][GF].to_numpy(dtype='f8').tobytes()
    def grade_values(id,s,c,ms,es,f,e,z,m):
     return np.frombuffer(_grade_values(id,s,c,ms,es,f,e,z.tobytes(),m.tobytes()),'f8')
    @G
    def grade(id,s,c,ms,es,f,e,z,m,out):
     try:arr(out,'f8',11)[:]=grade_values(id,s,c,ms,es,f,e,arr(z,'f8',24),arr(m,'i8',5));counts['grader']+=1;return 1
     except BaseException:errors.append(traceback.format_exc());return 0
    MODE='v8'; ENABLE_V8=MODE=='v8'; ENABLE_V7=MODE in ('v7','v8'); ENABLE_V6=MODE in ('v6','v7','v8'); MODE='v5full' if ENABLE_V6 else MODE; ENABLE_LOCAL=MODE=='v5full'; ENABLE_TRANSITION=MODE in ('v5transition','v5full'); MODE='v5' if ENABLE_TRANSITION else MODE; assert MODE in ('v1','r1','r2','r3','r4','r5a','r5b','r5cde','v4','v5'); ENABLE_R1=MODE!='v1'; ENABLE_R2=MODE in ('r2','r3','r4','r5a','r5b','r5cde','v4','v5'); ENABLE_R3=MODE in ('r3','r4','r5a','r5b','r5cde','v4','v5'); ENABLE_R4=MODE in ('r4','r5a','r5b','r5cde','v4','v5'); ENABLE_R5=MODE in ('r5a','r5b','r5cde','v4','v5'); ENABLE_R5B=MODE in ('r5b','r5cde','v4','v5'); ENABLE_R5CDE=MODE in ('r5cde','v4','v5'); ENABLE_V4=MODE in ('v4','v5'); ENABLE_V5=MODE=='v5'
    if ENABLE_R1:
     import lightgbm as lgb
     src=Path(os.environ.get('AOVL_V2_SOURCE','/mnt/data/recovered_AOVL30_v2')); model_hash={}; weight=json.loads((src/'fit_receipt.json').read_text())['chosen']['r1'];assert weight==4
     models=[]
     for s in range(2):
      row=[]
      for h in ('prob','peak'):
       path=src/'models'/f'r1_{s}_{h}.txt';model_hash[path.name]=sha(path);row.append(lgb.Booster(model_file=str(path)))
      models.append(row)
     scan=C.CDLL(str(W/'scan_r1_received.so'));scan.aovl_r1_feature.argtypes=[P,I,P];scan.aovl_r1_feature.restype=I;scan.aovl_r1_label.argtypes=[P,I,I,P,P];scan.aovl_r1_label.restype=I
     def infer(x):
      out=np.empty((len(x),2,2),'f4')
      for s in range(2):
       for j,m in enumerate(models[s]):out[:,s,j]=m.predict(x,num_threads=1)
      return np.column_stack((out.reshape(-1,4),out[:,:,1]+weight*out[:,:,0])).astype('f4')
     @R
     def r1(p,n,out):
      try:
       x=arr(out,'f4',134);assert scan.aovl_r1_feature(p,n,out)==1;x[128:]=infer(x[:128].reshape(1,128))[0];counts['r1_infer']+=1;return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @RL
     def r1label(p,n,f,out,meta):
      try:assert scan.aovl_r1_label(p,n,f,out,meta)==1;counts['r1_label']+=1;return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    else:r1=R();r1label=RL()
    if ENABLE_R2:
     r2weight=json.loads((src/'fit_receipt.json').read_text())['chosen']['r2'];r2models=[];r2hash={}
     for side in range(2):
      row=[]
      for head in ('prob','peak'):
       path=src/'models'/f'r2_{side}_{head}.txt';r2hash[path.name]=sha(path);row.append(lgb.Booster(model_file=str(path)))
      r2models.append(row)
     scan2=C.CDLL(str(W/'scan_r2_received.so'));scan2.aovl_r2_feature.argtypes=[P,I,P];scan2.aovl_r2_feature.restype=I
     def infer2(x):
      out=np.empty((len(x),2,2),'f4')
      for side in range(2):
       for j,m in enumerate(r2models[side]):out[:,side,j]=m.predict(x,num_threads=1)
      return np.column_stack((out.reshape(-1,4),out[:,:,1]+r2weight*out[:,:,0])).astype('f4')
     @R
     def r2(p,n,out):
      try:
       x=arr(out,'f4',234);assert scan2.aovl_r2_feature(p,n,out)==1;x[228:]=infer2(x[:228].reshape(1,228))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_R3:
     from r34_source import original_functions,target,mem_args
     import inspect
     EF=C.CFUNCTYPE(I,P,I,I,P,P,P); RF=C.CFUNCTYPE(I,P,P); MF=C.CFUNCTYPE(I,P,I,P,I,P,P,P,P,P)
     actual=original_functions(src/'grade.py',{'actual'})['actual']; r3weight=json.loads((src/'fit_receipt.json').read_text())['chosen']['r3']; r3models=[];r3hash={}
     for side in range(2):
      row=[]
      for arm in range(2):
       path=src/'models'/f'r3_{side}_{arm}_execution.txt';r3hash[path.name]=sha(path);row.append(lgb.Booster(model_file=str(path)))
      r3models.append(row)
     def infer3(x):
      e=np.empty((len(x),2,2),'f4')
      for side in range(2):
       for arm,m in enumerate(r3models[side]):e[:,side,arm]=m.predict(x[:,:228],num_threads=1)
      return np.column_stack((e.reshape(-1,4),e.max(axis=2)+r3weight*x[:,232:234])).astype('f4')
     @RF
     def r3(p,out):
      try:arr(out,'f4',6)[:]=infer3(arr(p,'f4',234).reshape(1,234))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @EF
     def execution(p,n,f,x,out,e):
      try:
       q=tape(p,n);net,exit=actual(q['t'],q['b'],q['a'],np.array([f],'i4'),np.array([target(arr(x,'f4',234))],'i4'));arr(out,'f4',4)[:]=net.ravel();arr(e,'i4',4)[:]=exit.ravel();return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     memory_cb=MF()
     if ENABLE_R4:
      mem=original_functions(src/'online.py',{'digit','keys','memory'})['memory']; calibration=json.loads((src/'online_selection.json').read_text())
      def score4(x,v):return np.column_stack((v.reshape(-1,6),infer(x[:,:128])[:,4:6]+calibration['w']*(v[:,:,1]+4*v[:,:,0]+calibration['economic']*v[:,:,2]))).astype('f4')
      @MF
      def memory_cb(p,n,x,k,m,f,y,e,out):
       try:
        q=tape(p,n);xx=arr(x,'f4',234);meta=arr(m,'i8',k*6).reshape(k,6) if k else np.empty((0,6),'i8');features=arr(f,'f4',k*228).reshape(k,228) if k else np.empty((0,228),'f4');labels=arr(y,'f4',k*26).reshape(k,26) if k else np.empty((0,26),'f4');exits=arr(e,'i4',k*2).reshape(k,2) if k else np.empty((0,2),'i4');v=mem(*mem_args(q,n-1,xx,meta,features,labels,exits))[-1:];arr(out,'f4',8)[:]=score4(xx.reshape(1,234),v)[0];return 1
       except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_R5:
     from r5cde_source import OriginalR5CDE
     v3=OriginalR5CDE(W/'original_v3'); R5CB=C.CFUNCTYPE(I,P,I,P,P)
     @R5CB
     def r5a_cb(p,n,x,out):
      try:
       xx=arr(x,'f4',234).reshape(1,234);v=v3.calculate(xx,tape(p,n),[n]);arr(out,'f4',224)[:]=v[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

     @R5CB
     def r5b_cb(p,n,x,out):
      try:
       xx=arr(x,'f4',234).reshape(1,234);v=v3.calculate(xx,tape(p,n),[n],True);arr(out,'f4',383)[:]=v[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_R5CDE:
     R5CDECB=C.CFUNCTYPE(I,P,I,P,P,P)
     @R5CDECB
     def r5cde_cb(p,n,x,b,out):
      try:
       xx=arr(x,'f4',234).reshape(1,234);base=arr(b,'f4',383).reshape(1,383);parent=infer(xx[:,:128])[:,4:6];arr(out,'f4',146)[:]=v3.calculate_extra(xx,tape(p,n),[n],parent,base)[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_V4:
     from v4_source import OriginalV4
     v4=OriginalV4(W/'original_v4');V4CB=C.CFUNCTYPE(I,I,P,P,P,P,P,P,P);V4PATH=C.CFUNCTYPE(I,P,I,I,P)
     @V4CB
     def v4_cb(d,x,c,m,a,b,e,out):
      try:
       xx=arr(x,'f4',234).reshape(1,234);r1raw=infer(xx[:,:128])[:,:4];arr(out,'f4',329)[:]=v4.calculate(xx,r1raw,arr(c,'f4',6).reshape(1,6),arr(m,'f4',8).reshape(1,8),arr(a,'f4',224).reshape(1,224),arr(b,'f4',383).reshape(1,383),arr(e,'f4',146).reshape(1,146),[d])[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V4PATH
     def v4path_cb(p,n,f,out):
      try:
       qq=tape(p,n);y,v=v4.paths(qq['t'],qq['b'],qq['a'],np.array([f],'i4'));arr(out,'i4',12)[:]=np.r_[y.ravel(),v.ravel()];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_V5:
     from v5_source import OriginalV5
     v5=OriginalV5(W/'original_v5',W/'original_v4');V5CB=C.CFUNCTYPE(I,L,I,P,P,P,I,P,P,P,P)
     @V5CB
     def v5_cb(dt,d,x,seq,v,n,m,r,y,out):
      try:
       xx=arr(x,'f4',234).reshape(1,234);s=arr(seq,'f4',210).reshape(1,210);X,raw=v5.raw(xx,s,arr(v,'f4',329).reshape(1,329),[dt]);meta=arr(m,'i8',n*3).reshape(n,3) if n else np.empty((0,3),'i8');prior=arr(r,'f8',n*30).reshape(n,30) if n else np.empty((0,30),'f8');label=arr(y,'i4',n*12).reshape(n,12) if n else np.empty((0,12),'i4');data=np.vstack((prior,raw));X=np.vstack((np.zeros((n,342),'f4'),X));meta=np.vstack((meta,[dt,dt,d+1]));labels=np.vstack((label,np.zeros((1,12),'i4')));arr(out,'f8',492)[:]=v5.authority(X,data,meta,labels[:,:10].reshape(-1,2,5),labels[:,10:].astype(bool))[-1];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_TRANSITION:
     from v5_transition_source import OriginalTransition
     tr=OriginalTransition(W/'original_v5');TRCB=C.CFUNCTYPE(I,P,L,L,P,I,P)
     @TRCB
     def tr_cb(raw,dt,tt,x,k,out):
      try:arr(out,'f8',163)[:]=tr.calculate(arr(raw,'f8',30).reshape(1,30),[dt],[tt],arr(x,'f4',105).reshape(1,105),k)[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_LOCAL:
     from v5_local_source import OriginalLocal
     lc=OriginalLocal(W/'original_v5',W/'original_v4');LCB=C.CFUNCTYPE(I,L,I,P,P,I,P,P,P,P,P);local_cache={}
     @LCB
     def lc_cb(dt,d,raw,seq,n,m,r,s,y,out):
      try:
       x=arr(raw,'f8',30).reshape(1,30);z=arr(seq,'f8',210).reshape(1,210);meta=arr(m,'i8',n*3).reshape(n,3) if n else np.empty((0,3),'i8');pr=arr(r,'f8',n*30).reshape(n,30) if n else np.empty((0,30),'f8');ps=arr(s,'f8',n*210).reshape(n,210) if n else np.empty((0,210),'f8');yy=arr(y,'i4',n*12).reshape(n,12) if n else np.empty((0,12),'i4');yy=np.vstack((yy,np.zeros((1,12),'i4')));arr(out,'f8',129)[:]=lc.prefix_cached(np.vstack((pr,x)),np.vstack((ps,z)),np.vstack((meta,[dt,dt,d+1])),yy[:,:10].reshape(-1,2,5),yy[:,10:].astype(bool),local_cache);return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_V6:
     from v6_source import OriginalV6
     v6=OriginalV6(W/'original_v6',W/'original_v4',W/'original_v5');V6CB=C.CFUNCTYPE(I,P,P,P,P)
     @V6CB
     def v6_cb(v,x,g,out):
      try:
       raw=arr(v,'f8',240)[210:].reshape(1,30);seq=arr(v,'f8',210).astype('f4').reshape(1,210);xx=arr(x,'f4',228).reshape(1,228);d=arr(g,'f4',180).reshape(1,180);arr(out,'f8',460)[:]=v6.calculate(raw,xx,seq,d)[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_V7:
     from v7_source import OriginalV7
     v7=OriginalV7(W/'original_v7');V7CB=C.CFUNCTYPE(I,P,P,P,P)
     @V7CB
     def v7_cb(raw,z,g,out):
      try:arr(out,'f8',314)[:]=v7.calculate(arr(raw,'f8',30).reshape(1,30),arr(z,'f8',524).reshape(1,524),arr(g,'f4',192).reshape(1,192))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_V8:
     from v8_source import OriginalV8
     v8=OriginalV8(W/'original_v8');V8CB=C.CFUNCTYPE(I,I,P,P,P,P)
     @V8CB
     def v8_cb(m,z,y,g,out):
      try:arr(out,'f8',424)[:]=v8.calculate(m,arr(z,'f8',524).reshape(1,524),arr(y,'f8',410).reshape(1,410),arr(g,'f4',72).reshape(1,72))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    if ENABLE_V8 and os.environ.get('ENABLE_V9')=='1':
     from v9_source import OriginalV9,ROW
     v9=OriginalV9(W/'original_v9');V9CB=C.CFUNCTYPE(I,I,P,P,P);V9POL=C.CFUNCTYPE(I,I,I,P,P,P,P,P)
     @V9CB
     def v9_cb(m,x,g,out):
      try:arr(out,'f8',942)[:]=v9.static(m,arr(x,'f8',520).reshape(1,520),arr(g,'f4',64).reshape(1,64))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V9POL
     def v9_policy(m,n,r,p,z,y,out):
      try:arr(out,'f8',78)[:]=v9.policy(m,arr(r,ROW,n),arr(p,'i4',2*n).reshape(n,2),arr(z,'f8',40*n).reshape(n,40),arr(y,'i4',8*n).reshape(n,2,4));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V10')=='1':
     from v10_source import OriginalV10
     v10=OriginalV10(W/'original_v10');V10CB=C.CFUNCTYPE(I,I,I,P,P,P,P,P,P);V10POL=C.CFUNCTYPE(I,I,I,P,P,P,P)
     @V10CB
     def v10_cb(m,n,r,p,x,w,g,out):
      try:arr(out,'f8',1224)[:]=v10.static(m,arr(r,ROW,n),arr(p,'f4',4*n).reshape(n,4),arr(x,'f8',520).reshape(1,520),arr(w,'f8',1020).reshape(1,1020),arr(g,'f4',94).reshape(1,94))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V10POL
     def v10_policy(m,n,r,p,z,out):
      try:arr(out,'f8',34)[:]=v10.policy(m,arr(r,ROW,n),arr(p,'f4',4*n).reshape(n,4),None if m==1 else arr(z,'f4',244*n).reshape(n,244));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V11')=='1':
     from v11_source import OriginalV11
     v11=OriginalV11(W/'original_v11');V11CB=C.CFUNCTYPE(I,I,P,P,P,P,P);V11POL=C.CFUNCTYPE(I,I,I,P,P,P,P)
     @V11CB
     def v11_cb(m,r,p,w,g,out):
      try:arr(out,'f8',1201)[:]=v11.static(m,arr(r,ROW,1),arr(p,'f4',10).reshape(1,10),arr(w,'f8',1258).reshape(1,1258),arr(g,'f4',370).reshape(1,370))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V11POL
     def v11_policy(m,n,r,p,z,out):
      try:arr(out,'f8',18)[:]=v11.policy(m,arr(r,ROW,n),arr(p,'f4',10*n).reshape(n,10),None if m==1 else arr(z,'f4',32*n).reshape(n,32));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V11_EVENT')=='1':
     from v11_event_source import OriginalEvents,E
     ev11=OriginalEvents(W/'original_v11');EVCB=C.CFUNCTYPE(I,I,I,P,P);UNCB=C.CFUNCTYPE(I,I,I,I,I,P,P,P,P,P)
     @EVCB
     def ev_cb(m,reason,g,out):
      try:arr(out,'f8',131)[:]=ev11.static(m,np.array([reason],'i4'),arr(g,'f4',60).reshape(1,60))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @UNCB
     def ev_union(m,nn,ne,kind,r,p,e,s,out):
      try:arr(out,'i4',14)[:]=ev11.policy(m,arr(r,ROW,nn) if nn else np.empty(0,ROW),arr(e,E,ne) if ne else np.empty(0,E),arr(p,'f4',8*nn).reshape(nn,8) if nn else np.empty((0,8),'f4'),arr(s,'f4',12*ne).reshape(ne,12) if ne else np.empty((0,12),'f4'),kind);return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V12')=='1':
     from v12_source import OriginalV12,WIDTH
     v12=OriginalV12();V12CB=C.CFUNCTYPE(I,I,I,P,P,P);V12POL=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P);V12TEACH=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P,P,P)
     @V12CB
     def v12_cb(m,g,dc,x,out):
      try:arr(out,'f8',WIDTH)[:]=v12.static(m,[g],arr(dc,'f4',160),arr(x,'f4',60))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V12POL
     def v12_policy(m,g,dt,t,d,f,x,p,out):
      try:arr(out,'i4',28)[:]=v12.policy(m,g,dt,t,d,f,arr(x,'f8',WIDTH),arr(p,'i4',14));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V12TEACH
     def v12_teach(m,g,dt,t,d,teacher,x,p,o,y,out):
      try:arr(out,'f8',46)[:]=v12.teach(m,g,dt,t,d,teacher,arr(x,'f8',WIDTH),arr(p,'i4',14),arr(o,'i4',28),arr(y,'i4',15));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V13')=='1':
     from v13_source import OriginalV13
     v13=OriginalV13();V13CB=C.CFUNCTYPE(I,I,I,I,P,P);V13POL=C.CFUNCTYPE(I,I,I,I,L,L,I,I,P,P,P);V13TEACH=C.CFUNCTYPE(I,I,I,I,L,L,I,I,P,P,P,P,P)
     @V13CB
     def v13_cb(m,pop,mask,x,out):
      try:arr(out,'f8',264)[:]=v13.static(m,[pop],[mask],arr(x,'f4',52))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V13POL
     def v13_policy(m,pop,mask,dt,t,d,f,x,p,out):
      try:arr(out,'i4',22)[:]=v13.policy(m,pop,mask,dt,t,d,f,arr(x,'f8',264),arr(p,'i4',2));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V13TEACH
     def v13_teach(m,pop,mask,dt,t,d,teacher,x,o,y,near,out):
      try:arr(out,'f8',44)[:]=v13.teach(m,pop,mask,dt,t,d,teacher,arr(x,'f8',264),arr(o,'i4',22),arr(y,'i4',3),arr(near,'i4',8));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V14')=='1':
     from v14_source import OriginalV14
     v14=OriginalV14();V14CB=C.CFUNCTYPE(I,I,I,I,P,P);V14POL=C.CFUNCTYPE(I,I,I,I,L,L,I,I,P,P,P);V14TEACH=C.CFUNCTYPE(I,I,I,I,L,L,I,I,I,P,P,P,P)
     @V14CB
     def v14_cb(m,pop,mask,x,out):
      try:arr(out,'f8',417)[:]=v14.static(m,[pop],[mask],arr(x,'f4',72))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V14POL
     def v14_policy(m,pop,mask,dt,t,d,f,x,p,out):
      try:arr(out,'i4',16)[:]=v14.policy(m,pop,mask,dt,t,d,f,arr(x,'f8',417),arr(p,'i4',4));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V14TEACH
     def v14_teach(m,pop,mask,dt,t,d,teacher,kind,x,o,y,out):
      try:
       z=arr(out,'f8',40);z[36:] = v14.teach(m,pop,mask,dt,t,d,teacher,kind,arr(x,'f8',417),arr(o,'i4',16),arr(y,'i4',3)) if kind else z[36:];
       if not kind:z[:36]=v14.teach(m,pop,mask,dt,t,d,teacher,kind,arr(x,'f8',417),arr(o,'i4',16),arr(y,'i4',3))
       return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V15')=='1':
     from v15_source import OriginalV15
     v15=OriginalV15();V15CB=C.CFUNCTYPE(I,I,I,I,I,P,P,P);V15POL=C.CFUNCTYPE(I,I,I,I,I,L,L,I,I,P,P,P);V15TEACH=C.CFUNCTYPE(I,I,I,I,I,L,L,I,I,I,P,P,P,P)
     @V15CB
     def v15_cb(m,pop,mask,old,x,z,out):
      try:arr(out,'f8',887)[:]=v15.static(m,[pop],[mask],[old],arr(x,'f4',72),arr(z,'f4',84))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V15POL
     def v15_policy(m,pop,mask,old,dt,t,d,f,x,p,out):
      try:arr(out,'i4',30)[:]=v15.policy(m,pop,mask,old,dt,t,d,f,arr(x,'f8',887),arr(p,'i4',4));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V15TEACH
     def v15_teach(m,pop,mask,old,dt,t,d,teacher,kind,x,o,y,out):
      try:
       z=arr(out,'f8',72);a=v15.teach(m,pop,mask,old,dt,t,d,teacher,kind,arr(x,'f8',887),arr(o,'i4',30),arr(y,'i4',3));z[62:] = a if kind else z[62:]
       if not kind:z[:62]=a
       return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V16')=='1':
     from v16_source import OriginalV16,WIDTH as W16,POLICIES as O16,TARGETS as T16
     from r99_operational_port import OperationalR99V16
     v16=OperationalR99V16();v16_fixture=dict(np.load(W/'v16_archive_union_fixture.npz'));v16_index={int(f)-1:i for i,f in enumerate(v16_fixture['f'])};V16O=C.CFUNCTYPE(I,I,I,L,P,P);V16CB=C.CFUNCTYPE(I,I,P,P,P,P);V16POL=C.CFUNCTYPE(I,I,I,L,L,P,P,P,P);V16TEACH=C.CFUNCTYPE(I,I,I,I,P,P)
     @V16O
     def v16_offer(m,d,dt,mask,p):
      try:
       if d not in v16_index:return 0
       i=v16_index[d];assert m==1 and dt==v16_fixture['dt'][i];arr(mask,'i4',2)[:]=v16_fixture['mask'][i];arr(p,'i4',2)[:]=v16_fixture['p'][i];return 1
      except BaseException:errors.append(traceback.format_exc());return -1
     @V16CB
     def v16_cb(m,x,mask,p,out):
      try:arr(out,'f8',W16)[:]=v16.static(m,arr(x,'f4',140),arr(mask,'i4',2),arr(p,'i4',2))[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V16POL
     def v16_policy(m,d,dt,t,mask,p,x,out):
      try:arr(out,'i4',O16)[:]=v16.policy(m,d,dt,t,arr(mask,'i4',2),arr(p,'i4',2),arr(x,'f8',W16));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V16TEACH
     def v16_teach(m,d,kind,y,out):
      try:
       a=v16.teach(m,d,kind,arr(y,'i4',5));
       if kind:arr(out,'f8',T16)[:]=a
       return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V17')=='1':
     from v17_source import OriginalV17,WIDTH as W17,POLICIES as O17,TARGETS as T17
     v17=OriginalV17();V17CB=C.CFUNCTYPE(I,I,I,P,P,P,P);V17POL=C.CFUNCTYPE(I,I,I,L,L,I,P,P,P);V17TEACH=C.CFUNCTYPE(I,I,I,I,P,P)
     @V17CB
     def v17_cb(m,pop,g,t,r,out):
      try:arr(out,'f8',W17)[:]=v17.static(m,arr(g,'f4',72),arr(t,'f4',84),arr(r,'f4',84),[pop])[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V17POL
     def v17_policy(m,d,dt,t,pop,p,x,out):
      try:arr(out,'i4',O17)[:]=v17.policy(m,d,dt,t,pop,arr(p,'i4',2),arr(x,'f8',W17));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V17TEACH
     def v17_teach(m,d,kind,y,out):
      try:
       a=v17.teach(m,d,kind,arr(y,'i4',3));
       if kind:arr(out,'f8',T17)[:]=a
       return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V18')=='1':
     from v18_source import OriginalV18,WIDTH as W18,POLICIES as O18
     v18=OriginalV18();V18CB=C.CFUNCTYPE(I,I,I,L,L,I,P,P,P,P,P);V18TEACH=C.CFUNCTYPE(I,I,P)
     @V18CB
     def v18_cb(m,d,dt,t,pop,p,g,x,out,pol):
      try:
       z,o=v18.received(m,d,dt,t,pop,arr(p,'i4',2),arr(g,'f8',W17),arr(x,'f4',96));arr(out,'f8',W18)[:]=z;arr(pol,'i4',O18)[:]=o;return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V18TEACH
     def v18_teach(d,y):
      try:v18.teach(d,arr(y,'i4',3));return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V19')=='1':
     from v19_source import OriginalV19,WIDTH as W19,POLICIES as O19
     v19=OriginalV19();V19CB=C.CFUNCTYPE(I,I,I,I,I,L,L,L,I,I,P,P,P,P,P)
     @V19CB
     def v19_cb(m,origin,d,k,dt,decision,t,pop,eligible,p,x,out,pol,pr):
      try:
       a,o,v=v19.stage(m,origin,d,k,dt,decision,t,pop,eligible,arr(p,'i4',2),arr(x,'f4',72));arr(out,'f8',W19)[:]=a;arr(pol,'i4',O19)[:]=o;arr(pr,'f4',O19)[:]=v;return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':
     from v20_source import OriginalV20,WIDTH as W20,POLICIES as O20
     v20=OriginalV20();V20CB=C.CFUNCTYPE(I,I,I,I,I,L,L,L,I,I,P,P,P,P,P,P,P)
     @V20CB
     def v20_cb(m,origin,d,k,dt,decision,t,pop,eligible,p,x,reg,px,out,pol,pr):
      try:
       a,o,v=v20.stage(m,origin,d,k,dt,decision,t,pop,eligible,arr(p,'i4',2),arr(x,'f4',72),arr(reg,'f4',84),arr(px,'f4',104));arr(out,'f8',W20)[:]=a;arr(pol,'i4',O20)[:]=o;arr(pr,'f4',O20)[:]=v;return 1
      except BaseException:errors.append(traceback.format_exc());return 0
    if ENABLE_V8 and os.environ.get('ENABLE_V21')=='1':
     from v21_source import OriginalV21,WIDTH as W21,POLICIES as O21
     v21=OriginalV21();V21CB=C.CFUNCTYPE(I,I,I,I,I,I,I,P,P,P,P,P,P,P,P);V21TARGET=C.CFUNCTYPE(I,P,P)
     @V21CB
     def v21_cb(m,origin,k,state,eligible,pop,p,r131,du,reg,morph,out,pol,pr):
      try:
       a,o,v=v21.stage(m,origin,k,state,eligible,pop,arr(p,'i4',2),arr(r131,'i4',2),arr(du,'f4',60),arr(reg,'f4',84),arr(morph,'f4',96));arr(out,'f8',W21)[:]=a;arr(pol,'i4',O21)[:]=o;arr(pr,'f4',O21)[:]=v;return 1
      except BaseException:errors.append(traceback.format_exc());return 0
     @V21TARGET
     def v21_target(y,out):
      try:arr(out,'f4',32)[:]=v21.r['payload'](arr(y,'f4',24)[None,:])[0];return 1
      except BaseException:errors.append(traceback.format_exc());return 0

    from v12_stream_runtime import V12StreamingRuntime as V12Runtime
    from v12_signed_economic_inputs import SignedEconomicLearnerInputs as LearnerInputs
    # Reuse the inherited V5 config/settlement routines exactly, with a separate
    # extended evidence binding instead of the base V1-only binding for candidate.
    D=W/'original_plerci'
    from original_plerci.native_trail_bridge import DT
    from original_plerci.transport_callback import make
    PARENT=pathlib.Path(os.environ.get('TL_PARENT_ENGINE',str(W/'engine_aovl_source_state_research.so')))
    assert PARENT.exists()
    new=C.CDLL(str(W/'engine_aovl_triple_full_offer_native.so'));old=C.CDLL(str(PARENT));F=C.c_double;L=C.c_int64
    RELEASE=C.CFUNCTYPE(I,C.POINTER(F),I,I)
    window=np.ascontiguousarray(np.loadtxt(D/'session_windows_2026.csv',delimiter=',',skiprows=1,dtype='i8'))
    prior=D/'trail_trajectory_prior.bin';assert sha(prior)==json.loads((D/'trail_prior_receipt.json').read_text())['model_sha256']
    def B(lib,name,args,ret=I):a=getattr(lib,name);a.argtypes=args;a.restype=ret;return a
    def config(lib,month,capital,lev,q,f,z,e,entry,mode,shadow,extended=False,inherit_entry=True):
     N=len(f);xp=np.zeros((1,5),'f4');scores=np.zeros((N//2,14),'f4');th=np.zeros(2,'f8');s0=z['chosen'][:N//2]
     B(lib,'configure_governor',[I,P,I],None)(2,ptr(window),len(window));B(lib,'configure_watchdog',[I],None)(1);B(lib,'configure_leverage',[F],None)(float(lev));B(lib,'configure_hold',[P,P,P,P,I],None)(*([ptr(z[k]) for k in ['h7off','h7act','h7trend','h7pred']] if month>=2 else [None]*4),3 if month>=2 else 0);B(lib,'configure_chain',[P],None)(ptr(e['chain']));B(lib,'configure_capital',[P,P,I],None)(ptr(e['ep']),ptr(xp),int(month>=2))
     B(lib,'configure_cliff',[P,P,P,I,I],None)(*((ptr(protection.cliff['nodes']),ptr(protection.cliff['roots']),ptr(protection.cliff['ends']),6,0) if protection.cliff is not None else (None,None,None,0,0)))
     protection.errors=[];protection.n_release=protection.n_veto=0
     cbfn,counts0,err,sup=make(month,protection,release_callback,lambda v:B(lib,'hg_plerci_note_transport',[P,I])(ptr(v),len(v)) if extended else None)
     cb=RELEASE(cbfn) if month>=4 or (month>=3 and sup['models']) else None
     B(lib,'configure_release',[I,I,I,I,I,P],None)(-1,-1,-1,0,2,C.cast(cb,P) if cb else None)
     B(lib,'hg_trail_set_variant',[I,F],None)(7 if month>=3 else 4,float(e['weight']));assert B(lib,'hg_trail_load_prior',[C.c_char_p])(os.fsencode(prior)) if month>=3 else True
     assert B(lib,'hg_trail_configure',[I,P,I,P,I,C.c_char_p])(mode,ptr(entry),N,ptr(shadow) if shadow is not None else None,len(shadow) if shadow is not None else 0,None)
     st=np.array([capital*100]*3+[0,0,capital*100,1e20,1e20,0,0,0],'f8');out=np.zeros((N,17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8')
     begin=B(lib,'hg_event_begin',[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I],P)
     h=begin(ptr(q),len(q),len(q),ptr(f),ptr(z['s'][:N]),N,*[ptr(z[k]) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']],2,0,1,ptr(st),ptr(out),ptr(diag),*[ptr(e[k]) for k in ['off','j','kind','p']],0.,float(e['weight']),float(e['buffer']),13 if month>=2 else 0,1,int(f[0]));assert h
     assert B(lib,'cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th))
     for fn in ('dl41_enable','hg42_enable','hg3_enable'):assert B(lib,fn,[P])(h)
     if inherit_entry and inherited_entry is not None:inherited_entry.bind(lib,h)
     if extended and inherit_entry:
      enable_peers(lib,h)
      if independent_loss is not None:independent_loss.bind(lib,h)
     assert B(lib,'hg_aovl_bind',[P,H,O,G,R,RL])(h,history,oracle,grade,r1 if extended else R(),r1label if extended else RL());pass # journals are not execution policy
     return h,(st,out,diag,xp,scores,th,s0,cb,err,counts0,sup,entry,shadow)
    def run(lib,h,keep,n):
     st,out,diag,*_=keep;assert B(lib,'hg_event_advance',[P,I])(h,n),errors;assert B(lib,'hg_event_finish',[P])(h) and B(lib,'hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag));assert not keep[8],keep[8]
     stat=B(lib,'hg_event_stat',[P,I,I],L);ss=[stat(h,0,i) for i in range(24)];hs=[stat(h,1,i) for i in range(8)];gov=[stat(h,2,i) for i in range(2)];wd=stat(h,3,0);N=B(lib,'hg_event_episode_count',[P])(h);ep=np.zeros(N,DT)
     if N:assert B(lib,'hg_event_episodes',[P,P,I])(h,ptr(ep),N)
     return (st.copy(),out.copy(),diag.copy(),np.array(ss),np.array(hs),np.array(gov),wd,ep)
    def exact_run(a,b):
     for x,y in zip(a[:-1],b[:-1]):np.testing.assert_array_equal(x,y)
     # ctypes layout contains padding; compare semantic fields, not padding.
     assert len(a[-1])==len(b[-1]);
     for k in DT.names:np.testing.assert_array_equal(a[-1][k],b[-1][k])

    assert not hasattr(new,'hg_aovl_v6_enable_source_state_replay')
    assert not hasattr(new,'hg_range05_full_bind') and not hasattr(new,'hg_range05_full_bind_with_reference')
    from inherited_dual_entry.lifecycle import prepare,prepare_original_sources
    from inherited_dual_entry.source import NativeHandoff
    from inherited_dual_entry.triple_handoff import LossHandoff,enable_peers,collect
    prepare_original_sources((month,))
    from r66_r68_connection import HistoricalV12
    source_tape=raw/f'month{month:02}.bin';auth=HistoricalV12(source_tape,month);q=np.memmap(source_tape,QT,'r');q=q if nq<0 else q[:nq];auth.verify_prefix(q);del auth;n=len(q)
    from r5_historical_source import ensure as ensure_r5_source
    r5_original_source=ensure_r5_source(month,source_tape,n,output/'r5_original_source_history')
    z,e,entry,protection,release_callback,entry_bank=prepare(month,q,W.parent/'tl_gram_scratch',cache_root/f'inherited_m{month:02}_{n}',protected,entry_directory);f=z['f'];N=len(f);assert N>0
    inherited_entry=NativeHandoff(entry_bank,f[::2],mode=original_mode) if entry_bank is not None else None
    loss_directory=pathlib.Path(loss_entry_directory) if loss_entry_directory is not None else pathlib.Path(entry_directory)
    loss_bank=loss_directory/f'm{month:02}_loss_entry.npz';independent_loss=None
    route_directory=pathlib.Path(route_entry_directory) if route_entry_directory is not None else loss_directory
    route_bank=route_directory/f'm{month:02}_route_entry.npz'
    prior_independent_route=route_directory/'independent_loss'/route_bank.name
    if prior_independent_route.is_file():route_bank=prior_independent_route
    # If the independently learned July bank is available, apply unchanged
    # coefficients to authenticated later sources. Never train or extrapolate
    # backwards. Both native banks must exist before creating the engine.
    frozen_prior=loss_directory/'m07_loss_entry.json'
    model_root=W/'original_r99'/'frozen_loss_models'
    if month>=7 and entry_bank is not None and not loss_bank.exists() and frozen_prior.is_file():
     loss_paths=(model_root/'policy_heads_1_7.npz',model_root/'r61_loss_heads.npz')
     if all(x.is_file() for x in loss_paths):
      from inherited_dual_entry.build_route_bank import from_restored
      from inherited_dual_entry.frozen_loss_bank import build as export_loss
      # Do not overwrite a previously saved publication; write a separate
      # frozen model source file if the existing route has only dual evidence.
      if not route_bank.exists():route_bank=from_restored(month,source_tape,route_directory,loss_paths=loss_paths,loss_receipt=frozen_prior)
      else:
       route_proof=json.loads(route_bank.with_suffix('.json').read_text())
       if len(route_proof['source_model_sha256'])!=4:
        route_bank=from_restored(month,source_tape,route_directory/'independent_loss',loss_paths=loss_paths,loss_receipt=frozen_prior)
      export_loss(route_bank,entry_bank,source_tape,frozen_prior,loss_bank)
    if loss_bank.exists():independent_loss=LossHandoff(loss_bank,f[::2],q,mode=original_mode,quote_sha256=sha(source_tape),profit_bank=entry_bank,mode5_calibration=os.environ.get('TL_INDEPENDENT_MODE5_CALIBRATION'))

    from r05_native_connection import enable as enable_r05,capture as capture_r05,publish as publish_r05
    from r08_native_connection import publish as publish_r08, capture_h3_commits
    from r08_financial_connection import enable as enable_r08_financial, capture as capture_r08_financial
    prior_memory_states=()
    prior_hypothesis_states=()
    prior_surface_states=None
    prior_atlas_states=None
    from plerci_family_history import load_prior as load_plerci_prior, paths as plerci_history_path, publish as publish_plerci_history
    prior_book_feedback,plerci_prior_proof=load_plerci_prior(output,raw,month,int(q['t'][0]))
    handles=[];forward_writer=None
    try:
     # R05's actual decision-state observer cannot supply an opposite-side
     # holding/protection state. Use the protected engine's existing paired
     # BUY/SELL schedules in isolated reference accounts. Their cash and
     # decisions never enter the Actual account or alter its chosen schedule.
     r05_refs={};r08_refs={};r08_policy_runs={};r08_financial_runs={}
     for ref_side in (0,1):
      rz=dict(z,chosen=np.where(z['chosen']>=0,ref_side,z['chosen']).astype('i1'))
      rh,rk=config(old,month,500,500,q,f,rz,e,entry,1 if month>=2 else 0,None,inherit_entry=False);handles.append((old,rh));ref_obs=run(old,rh,rk,n)
      ref_shadow=np.ascontiguousarray(ref_obs[-1][np.argsort(ref_obs[-1]['i'].astype('i8')*36+ref_obs[-1]['group'],kind='stable')]);ref_mode=4 if len(ref_shadow) else (1 if month>=2 else 0);ref_shadow=ref_shadow if ref_mode==4 else None
      B(old,'hg_event_free',[P],None)(rh);handles.pop()
      rh,rk=config(new,month,500,500,q,f,rz,e,entry,ref_mode,ref_shadow,inherit_entry=False);handles.append((new,rh));enable_r05(new,rh);enable_r08_financial(new,rh);ref_result=run(new,rh,rk,n)
      r05_refs[ref_side]=(ref_result[1],capture_r05(new,rh,n-1))
      r08_refs[ref_side]=(ref_result[1],ref_result[-1])
      r08_financial_runs[ref_side+1]=capture_r08_financial(new,rh,n-1)
      if month>=3 and ref_mode==4:r08_policy_runs[ref_side+1]=(ref_obs[-1],ref_result[-1],capture_h3_commits(new,rh))
      B(new,'hg_event_free',[P],None)(rh);handles.pop()
      del ref_obs,ref_result,ref_shadow,rk,rz
     h,k=config(old,month,500,500,q,f,z,e,entry,1 if month>=2 else 0,None);handles.append((old,h));obs=run(old,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);mode=4 if len(shadow) else (1 if month>=2 else 0);shadow=shadow if mode==4 else None
     B(old,'hg_event_free',[P],None)(h);handles.pop()
     # When no protective episodes were emitted, the first protected run
     # already used the exact same configuration as the control baseline.
     if shadow is None:baseline=obs
     else:
      h,k=config(old,month,500,500,q,f,z,e,entry,mode,shadow);handles.append((old,h));baseline=run(old,h,k,n)
      B(old,'hg_event_free',[P],None)(h);handles.pop()
     r08_actual_base=obs[-1] if month>=3 and mode==4 else None
     del obs
     h,k=config(new,month,500,500,q,f,z,e,entry,mode,shadow,True);handles.append((new,h));lib=new
     enable_r05(new,h)
     enable_r08_financial(new,h)
     # Bind each inherited V1–V21 callback in its original order. No research
     # source-state override; V16 obtains its own native nine-source identities.
     if ENABLE_R5:assert B(lib,'hg_aovl_r5_bind',[P,R5CB])(h,r5a_cb)
     if ENABLE_R5B:assert B(lib,'hg_aovl_r5b_bind',[P,R5CB])(h,r5b_cb)
     if ENABLE_R5CDE:assert B(lib,'hg_aovl_r5cde_bind',[P,R5CDECB])(h,r5cde_cb)
     if ENABLE_V4:assert B(lib,'hg_aovl_v4_bind',[P,V4CB,V4PATH])(h,v4_cb,v4path_cb)
     if ENABLE_V5:assert B(lib,'hg_aovl_v5_bind',[P,V5CB])(h,v5_cb)
     if ENABLE_TRANSITION:assert B(lib,'hg_aovl_transition_bind',[P,TRCB])(h,tr_cb)
     if ENABLE_LOCAL:assert B(lib,'hg_aovl_local_bind',[P,LCB])(h,lc_cb)
     if ENABLE_V6:assert B(lib,'hg_aovl_v6_bind',[P,V6CB,F])(h,v6_cb,v6.threshold)
     if ENABLE_V6 and os.environ.get('V6_SOURCE_STATE_REPLAY')=='1':assert B(lib,'hg_aovl_v6_enable_source_state_replay',[P])(h)
     if ENABLE_V7:assert B(lib,'hg_aovl_v7_bind',[P,V7CB])(h,v7_cb)
     if ENABLE_V8:assert B(lib,'hg_aovl_v8_bind',[P,V8CB])(h,v8_cb)
     if ENABLE_V8 and os.environ.get('ENABLE_V9')=='1':assert B(lib,'hg_aovl_v9_bind',[P,V9CB,V9POL])(h,v9_cb,v9_policy)
     if ENABLE_V8 and os.environ.get('ENABLE_V10')=='1':assert B(lib,'hg_aovl_v10_bind',[P,V10CB,V10POL])(h,v10_cb,v10_policy)
     if ENABLE_V8 and os.environ.get('ENABLE_V11')=='1':assert B(lib,'hg_aovl_v11_bind',[P,V11CB,V11POL])(h,v11_cb,v11_policy)
     if ENABLE_V8 and os.environ.get('ENABLE_V11_EVENT')=='1':assert B(lib,'hg_aovl_v11_event_bind',[P,EVCB,UNCB])(h,ev_cb,ev_union)
     runtime=V12Runtime(lib,h,q,month,raw/f'month{month:02}.bin');v12=runtime.source
     if ENABLE_V8 and os.environ.get('ENABLE_V13')=='1':assert B(lib,'hg_aovl_v13_bind',[P,V13CB,V13POL,V13TEACH])(h,v13_cb,v13_policy,v13_teach)
     if ENABLE_V8 and os.environ.get('ENABLE_V14')=='1':assert B(lib,'hg_aovl_v14_bind',[P,V14CB,V14POL,V14TEACH])(h,v14_cb,v14_policy,v14_teach)
     if ENABLE_V8 and os.environ.get('ENABLE_V15')=='1':assert B(lib,'hg_aovl_v15_bind',[P,V15CB,V15POL,V15TEACH])(h,v15_cb,v15_policy,v15_teach)
     if ENABLE_V8 and os.environ.get('ENABLE_V16')=='1':assert B(lib,'hg_aovl_v16_bind',[P,V16O,V16CB,V16POL,V16TEACH])(h,V16O() if os.environ.get('V16_NATIVE_UNION')=='1' else v16_offer,v16_cb,v16_policy,v16_teach)
     if ENABLE_V8 and os.environ.get('ENABLE_V17')=='1':assert B(lib,'hg_aovl_v17_bind',[P,V17CB,V17POL,V17TEACH])(h,v17_cb,v17_policy,v17_teach)
     if ENABLE_V8 and os.environ.get('ENABLE_V18')=='1':assert B(lib,'hg_aovl_v18_bind',[P,V18CB,V18TEACH])(h,v18_cb,v18_teach)
     if ENABLE_V8 and os.environ.get('ENABLE_V19')=='1':assert B(lib,'hg_aovl_v19_bind',[P,V19CB])(h,v19_cb)
     from r132_native_connection import R132Runtime
     r132=R132Runtime(lib,h,q,month)
     from r145_native_connection import R145Runtime
     r145=R145Runtime(lib,h,q,month,v21,v21_cb,v21_target)
     if ENABLE_R3:assert B(lib,'hg_aovl_r34_bind',[P,R,RF,EF,MF])(h,r2,r3,execution,memory_cb),errors
     elif ENABLE_R2:assert B(lib,'hg_aovl_r2_bind',[P,R])(h,r2)
     from ln_fusion_connection import LNRuntime,FusionConsumer,scan_reference,sha,SIDES
     ln=LNRuntime(new,h,q,month)
     from inherited_dual_entry.route_handoff import RouteHandoff,JointEntryPort
     # Reuse full original source inputs where restored; never synthesize missing loss heads.
     if month>=2 and not route_bank.exists() and independent_loss is None:
      from inherited_dual_entry.build_route_bank import from_restored
      route_bank=from_restored(month,source_tape,route_directory)
     if joint_entry_consumer is not None and month>=2 and not route_bank.exists():raise FileNotFoundError('source-exact joint entry route bank unavailable; no unverified decision consumer')
     route=RouteHandoff(f[::2],q,route_bank if route_bank.exists() else None,quote_sha256=sha(source_tape),loss_manifest=independent_loss.manifest if independent_loss is not None else None)
     route.bind(new,h)
     from inherited_dual_entry.cooperative_entry import CooperativeEntry
     cooperative_entry=CooperativeEntry(N//2,joint_entry_consumer)
     joint=JointEntryPort(new,h,cooperative_entry,authority=False)
     from e07_native_connection import E07Runtime
     e07=E07Runtime(new,h,q,month)
     from range05_ordinary_connection import Range05Ordinary
     range05=Range05Ordinary(new,h,q,month)
     if month>=2:
      from lifecycle_ordinary_consumers import LifecycleConsumers,activate
      activate(new,h)
      print('ordinary cumulative lifecycle recipients configured',month,n,N,flush=True)
      from h06r4r_event_consumer import EventConsumer, EconomicSource, RaceSource
      live4r=EventConsumer(new,h,EconomicSource(RaceSource(source_tape,month)),retain_witness=(os.environ.get('TL_4R_EVENT_AUDIT')=='1'))
      from h06r4s_event_connection import TransferEventConsumer
      live4s=TransferEventConsumer(live4r.source,live4r.journal);live4r.sink=live4s.receive
      from h06r4t_event_connection import verify_downstream
      from h06r4hi_connection import ClockFillConsumer as R61FillConsumer
      live4t=R61FillConsumer(new,h,source_tape,month,n)
      from h06r4w_runtime_connection import CompleteMemoryConsumer
      live4u=CompleteMemoryConsumer(new,h,source_tape,month,n,live4t,live4r.source.race.trace)
      for prior_state in prior_memory_states:live4u.bind_memory_bank(prior_state)
      from h06r4n_event_connection import HypothesisEvent
      live4n=HypothesisEvent(new,h,source_tape,month,n,prior_hypothesis_states)
      from h06r4b_native_folds import untrained_states
      from h06r4b_probability_runtime import ProbabilityReceiver as NativeReceiver
      from h06r4g_incremental_connection import IncrementalEvent as NativePolicyEvent
      live4b=NativePolicyEvent(new,h,source_tape,month,n,states=tuple(untrained_states(month)),surface_states=prior_surface_states)
      from h06r4e_runtime_connection import CompleteAtlasEvent,AtlasReceiver
      live4e=CompleteAtlasEvent(new,h,month,n,prior_atlas_states)
      from h06r4f_sequence_connection import SequenceEvent,SequenceSource
      from h06r4f_runtime_shape_connection import SequenceReceiver
      live4f=SequenceEvent(new,h,live4e.q,month,n)
     from r99_operational_port import OperationalR99Port
     from r99_chronological_assembly import ChronologicalR99,ForwardR99
     from r99_state_transport import FullStateCarryStore as CarryStore,FullStateCalibration as NativeCalibration,preceding_calibration
     r99_store=CarryStore(os.environ.get('TL_R99_CARRY_DIRECTORY',str(source_tape.parent/'r99_native_carries')),source_tape.parent)
     v16.r99_port=OperationalR99Port(new,h,q,month,f,z['s'][:len(f)],carry_store=r99_store)
     cooperative_entry.attach(v16.r99_port)
     if r99_shadow_provider is not None:
      forward_writer=r99_store.forward_writer(month,r99_shadow_sink)
      v16.r99_port.bind_future_provider(r99_shadow_provider,publication_sink=forward_writer,authorized=True)
     try: candidate=run(new,h,k,n)
     except Exception:
      if month>=2:print('4R event consumer error',live4r.error,flush=True)
      raise
     assert not runtime.errors,runtime.errors;assert not protection.errors,protection.errors;exact_run(baseline,candidate)
     if month>=2:print('4R native event callbacks',live4r.calls,flush=True)
     from r99_r61_ordinary_consumers import OrdinaryConsumers
     nb=B(new,'dl41_count',[P])(h);book=np.zeros((nb,23),'i8');assert B(new,'dl41_read',[P,P,I])(h,ptr(book),nb)
     result={}
     result['joint_route_source']=route.receipt(new,h)
     journal=joint.journal(N//2);jp=output/f'joint_entry_m{month:02}_{n}_journal.npy';np.save(jp,journal)
     cooperative_path=output/f'cooperative_entry_m{month:02}_{n}_variants.npz'
     np.savez_compressed(cooperative_path,frontiers=cooperative_entry.frontiers,decisions=cooperative_entry.decisions)
     result['cooperative_entry']=dict(cooperative_entry.receipt(),journal_sha256=sha(cooperative_path))
     result['native_offer_coverage']=joint.coverage()
     result['joint_entry_consumer']={'bound':True,'calls':joint.calls,'source_consumer_supplied':joint_entry_consumer is not None,'authority_promoted':False,'journal_sha256':sha(jp)}
     if inherited_entry is not None:
      trace,top=inherited_entry.read(new,h)
      tpath=output/f'inherited_dual_entry_m{month:02}_{n}_trace.npz'
      np.savez_compressed(tpath,f=f[::2],trace=trace,topology=top)
      result['inherited_dual_entry']={'original_mode':original_mode,'all_offer_rows':len(trace),'mature_actual_visible_queries':int((trace[:,3]>0).sum()),'mature_virtual_visible_queries':int((trace[:,4]>0).sum()),'side_changes':int((trace[:,1]!=trace[:,2]).sum()),'trace_sha256':sha(tpath),'original_adviser_bank_sha256':sha(entry_bank),'independent_loss_adviser_bank_bound':independent_loss is not None,'joint_three_book_authority':False,'research_mode_not_production_qualified':original_mode!=0}
     else:result['inherited_dual_entry']={'original_cold_start':True,'all_offer_rows':N//2,'original_fitted_adviser_bank_available':False,'joint_three_book_authority':False}
     packet=collect(new,h,f[::2]);loss_trace_path=output/f'triple_entry_m{month:02}_{n}_trace.npz'
     np.savez_compressed(loss_trace_path,f=f[::2],**packet)
     result['native_triple_entry']={'original_dual_and_loss_same_parent':True,'four_independent_native_evaluations':packet['available'].sum(axis=0).tolist(),'independent_loss_adviser_bank_bound':independent_loss is not None,'peer_source_learning_active':bool(packet['available'][:,2:].any()),'trace_sha256':sha(loss_trace_path),'joint_three_book_authority':False,'training_executed':False}
     from plerci_opportunity_teacher_connection import native_book_records
     loss_book=np.empty_like(book);assert B(new,'ml_read',[P,P,I])(h,ptr(loss_book),len(book))
     opportunity_records=native_book_records(q,f,z['s'][:len(f)],candidate[1],book,loss_book)
     result['r99_corrected_connection']=v16.connect_native_books(q,month,opportunity_records,int(q['t'][-1]))
     r99_native=v16.r99_connection
     r99_reciprocal=v16.r99_reciprocal
     from r99_original_source_history import OriginalHistory
     r99_original_history=OriginalHistory(source_tape.parent,r99_native.math)
     from r99_month_carry import complete_native_month,save as save_r99_carry
     r99_native.complete_native_month=complete_native_month(r99_native,source_tape)
     result['r99_corrected_connection']['complete_native_month']=r99_native.complete_native_month
     r99_chronology=ChronologicalR99(r99_native,r99_store)
     from r99_original_source_history import OriginalReferenceHandoff
     result['r99_original_reference_handoff']=OriginalReferenceHandoff(r99_original_history,month).attach(r99_chronology)
     r99_calibration=NativeCalibration(r99_native)
     r99_forward=ForwardR99(r99_chronology)
     from functools import partial
     r99_forward.preceding_calibration=partial(preceding_calibration,r99_store,month)
     result['r99_full_state_transport']={'schema':'r99-native-carry-v2','original_policy_outputs':32,'reservation_slots':[2,2,3],'preceding_calibration_bound':True,'fit_called':False,'authority_changed':False}

     result['r99_chronology']=r99_chronology.receipt()
     from r99_state_transport import policy_state
     r99_source_state=policy_state(r99_native.rows)
     result['r99_source_state']={k:list(v.shape) for k,v in r99_source_state.items()}
     result['r99_cumulative_native_connection']=True
     # This is a received-frontier diagnostic, never eligible for fitting or
     # monthly carry. Use the same native payload as the authenticated full store.
     if os.environ.get('TL_R99_SAVE_FRONTIER')=='1' and not r99_native.complete_native_month:
      from r99_state_transport import _payload,FORMAT
      path=output/f'r99_native_m{month:02}_{n}_diagnostic.npz'
      np.savez_compressed(path,format=FORMAT,month=month,domain='bounded ordinary native diagnostic',frontier=n-1,complete_native_month=False,quote_hash=hashlib.sha256(memoryview(q)).hexdigest(),**_payload(r99_native))
      result['r99_frontier_artifact']={'path':str(path),'sha256':sha(path),'offers':len(r99_native.d),'native_records':len(r99_native.original_native_records),'training_eligible':False}
     # Earlier native populations remain required even if the current month is complete.
     # Materialize only one lane's original fit arguments at a time; no fitting.
     if r99_native.complete_native_month and all(r99_store.availability(month).values()) and month>1:
      result['r99_chronology']['bound_prior_lane_jobs']=sum(len(j) for _,_,j in r99_chronology.plans())
     # R66–R68: deliver the ordinary native ledger to the inherited V12
     # learner and chronological consumer; do not re-run the trade engine.
     origin_index={(int(fi),int(si)):i for i,(fi,si) in enumerate(zip(f,z['s'][:N]))};assert len(origin_index)==N
     ids={origin_index[(int(a[0]),int(a[2]))]:k for k,a in enumerate(book)};assert len(ids)==nb
     book_inputs=runtime.learners(ids)
     lane_count=B(new,'hg_aovl_lane_count',[P,I,I,I,I])
     v12_inputs=LearnerInputs(book_inputs,lambda b,s,t,ts:lane_count(h,b,s,t,ts),n-1)
     from v12_reference_handoff import V12ReferenceHandoff
     result['v12_reference_handoff']=V12ReferenceHandoff(month,source_tape.parent,output,int(q['t'][0])).attach(v12_inputs)
     from v12_native_chronological import capture_native
     v12_history_dir=output/'v12_native_history';v12_history_dir.mkdir(parents=True,exist_ok=True)
     v12_complete=n==len(v12._q)
     if v12_complete and month>1 and result['v12_reference_handoff']['native_prior_months_available']:
      result['v12_reference_handoff']['bound_prior_recipient_plans']=sum(1 for mode in (0,1) for _ in v12_inputs.chronological.plans(mode))
     v12_history=v12_history_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz')
     # A failed downstream run cannot publish a completed monthly history.
     v12_pending=v12_history.with_suffix('.pending.npz')
     v12_proof=capture_native(runtime,v12_inputs,n-1,v12_pending)
     assert v12_proof['complete_month']==v12_complete
     result['r66_r68_native']={**v12_proof,'recipient_lanes':len(v12_inputs.own),'directed_side_paths':len(v12_inputs.pairs),'fit_argument_jobs':[{'book':j.book,'side':j.side,'name':j.name,'rows':len(j.X)} for j in v12_inputs.jobs],'history':str(v12_history),'fit_called':False}
     # R61 consumes the same committed native V12 history, preserving its
     # own original fit, residual, score and competing calibration callables.
     from v12_native_chronological import NativeHistory
     from r61_historical_gram import R61NativeConsumer
     r61_native=R61NativeConsumer(NativeHistory([v12_pending],source_tape.parent))
     result['r61_native']=r61_native.receipt(month+1,int(q['t'][-1])+1)
     result['r61_native'].update(history=str(v12_history),complete_month=v12_complete)
     # R132 and R145 use the already-bound ordinary native callbacks. The
     # complete original stage/candidate histories feed their own and peer
     # recipient consumers; no synthetic prior forecasts or fitting.
     from r132_native_connection import save_recipient_history
     native_publications=[]
     # Original V3 R5A–E: native independent book recipients plus separate
     # original clock/event capture-policy learner; no new training or authority.
     from r5_family_connection import Family as R5Family
     r5_family=R5Family()
     r5_family.capture(new,h,book_inputs,n-1)
     r5_family.capture_probes(new,h,q,n-1)
     result['r5_original_source']=r5_original_source.attach(r5_family,n-1)
     from r5_original_fold import OriginalFold
     fold_source=pathlib.Path(os.environ.get('TL_R5_SOURCE_DIRECTORY',str(W.parent/'tl_run_results/r5_original_source_history')))
     r5_fold=OriginalFold(fold_source,source_tape.parent,month)
     result['r5_original_fold']=r5_fold.attach(r5_family)
     r5_dir=output/'r5_native_history';r5_dir.mkdir(parents=True,exist_ok=True)
     r5_path=r5_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');r5_pending=r5_path.with_suffix('.pending.npz')
     result['r5_family_native']=dict(r5_family.publish(r5_pending,month,n-1,v12_complete,source_tape),history=str(r5_path),complete_month=v12_complete)
     native_publications.append(('r5_family',r5_pending,r5_path))
     # January is an original teacher-only HFT10 month. No prediction bank.
     if month==1:
      from hft10_january_teacher_connection import publish_january
      jdir=output/'hft10_january_native_history';jdir.mkdir(parents=True,exist_ok=True)
      jpath=jdir/(f'month01.npz' if v12_complete else f'month01_{n}_diagnostic.npz');jpending=jpath.with_suffix('.pending.npz')
      result['hft10_january_native']=dict(publish_january(q,r5_family.lanes,n-1,v12_complete,jpending),history=str(jpath))
      native_publications.append(('hft10_january',jpending,jpath))
      # Original H01 January teachers exist, even though its frozen models
      # begin in February. Publish its native cold-start inputs before carry.
      from h00_h01_january_connection import connect_january
      h01dir=output/'h00_h01_native_history';h01dir.mkdir(parents=True,exist_ok=True)
      h01path=h01dir/(f'month01.npz' if v12_complete else f'month01_{n}_diagnostic.npz');h01pending=h01path.with_suffix('.pending.npz')
      h00_h01,result['h00_h01_native']=connect_january(q,r5_family.lanes,n-1,v12_complete,h01pending)
      result['h00_h01_native']['history']=str(h01path)
      native_publications.append(('h00_h01',h01pending,h01path))
      from hft01_native_history import january_receiver,publish as publish_hft01
      hj,hjproof=january_receiver(q,r5_family.lanes,n-1)
      hd=output/'hft01_native_history';hd.mkdir(parents=True,exist_ok=True)
      hp=hd/(f'month01.npz' if v12_complete else f'month01_{n}_diagnostic.npz');ht=hp.with_suffix('.pending.npz')
      result['hft01_native']=dict(hjproof|publish_hft01(hj,ht,v12_complete,source_tape),history=str(hp))
      native_publications.append(('hft01',ht,hp))
      # Original H06R January teacher-only history: no January fitted state.
      from h06r_prior_handoffs import january as h06r_january,publish as publish_h06r
      hj=h06r_january(q,r5_family.lanes,n-1)
      hd=output/'h06r_cycles_grid_native_history';hd.mkdir(parents=True,exist_ok=True)
      hp=hd/(f'month01.npz' if v12_complete else f'month01_{n}_diagnostic.npz');ht=hp.with_suffix('.pending.npz')
      result['h06r_cycles_grid_native']=dict(publish_h06r(hj,source_tape,ht,v12_complete),history=str(hp),january_teacher_only=True)
      native_publications.append(('h06r_cycles_grid',ht,hp))
      # LN31 original January–April geometry/episode teacher clock is 1s.
      # No May–September state bank is fabricated for January.
      from ln31_native_journal import NativeJournal
      from ln31_complete_connection import NativeLearningInputs
      ln31_journal=NativeJournal(q,f,z['s'][:len(f)],candidate[1],opportunity_records,complete_journal=True)
      ln31_early=NativeLearningInputs(month,q,ln31_journal)
      ln31_cut=int(q['t'][-1])+1
      ln31_early_jobs={k:ln31_early.read(k[0] if k[2]<0 else k[2],k[1] if k[2]<0 else k[3],ln31_cut) for k in r5_family.lanes}
      result['ln31_january_teacher']={'recipient_lanes':len(ln31_early_jobs),'candidate_rows':len(ln31_early.t),'original_fit_bindings':sum(v['original_contract']['arguments'] is not None for jobs in ln31_early_jobs.values() for v in jobs.values()),'fit_called':False,'authority_changed':False,'state_forecasts':False}
     from protection_prior_handoffs import R05PriorHistory,R08PriorHistory
     prior_r05=R05PriorHistory(output,source_tape.parent,month,int(q['t'][0]))
     prior_r08=R08PriorHistory(output,source_tape.parent,month,int(q['t'][0]))
     r05_dir=output/'r05_native_history';r05_dir.mkdir(parents=True,exist_ok=True)
     r05_path=r05_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');r05_pending=r05_path.with_suffix('.pending.npz')
     result['r05_native']={**publish_r05(q,f,z['s'][:len(f)],candidate[1],capture_r05(new,h,n-1),r05_refs,opportunity_records,month,n-1,source_tape,r05_pending,prior_history=prior_r05),'history':str(r05_path)}
     native_publications.append(('r05',r05_pending,r05_path))
     r08_dir=output/'r08_native_history';r08_dir.mkdir(parents=True,exist_ok=True)
     r08_path=r08_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');r08_pending=r08_path.with_suffix('.pending.npz')
     if r08_actual_base is not None:r08_policy_runs[0]=(r08_actual_base,candidate[-1],capture_h3_commits(new,h))
     r08_financial_runs[0]=capture_r08_financial(new,h,n-1)
     result['r08_native']={**publish_r08(q,f,z['s'][:len(f)],candidate[1],candidate[-1],r08_refs,opportunity_records,month,n-1,source_tape,r08_pending,policy_runs=r08_policy_runs,financial_runs=r08_financial_runs,prior_history=prior_r08),'history':str(r08_path)}
     native_publications.append(('r08',r08_pending,r08_path))
     from e07_native_connection import publish as publish_e07
     e07_directory=output/'e07_native_history';e07_directory.mkdir(parents=True,exist_ok=True)
     e07_path=e07_directory/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz')
     e07_pending=e07_path.with_suffix('.pending.npz')
     result['e07_native']={**publish_e07(e07,n-1,source_tape,e07_pending),'history':str(e07_path)}
     native_publications.append(('e07',e07_pending,e07_path))
     # Complete original E01–E12 family: original early-exit and first-passage
     # source receivers consume the same authenticated E07 evidence; no policy
     # runs on the Actual account and no fitting is authorized here.
     from early_exit_family_connection import Family as EarlyExitFamily,original_source_population,historical_arguments
     early_family=EarlyExitFamily()
     early_dir=output/'early_exit_family_native_history';early_dir.mkdir(parents=True,exist_ok=True)
     early_path=early_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');early_pending=early_path.with_suffix('.pending.npz')
     with np.load(e07_pending,allow_pickle=False) as early_z:
      early_data={k:early_z[k] for k in early_z.files}
     result['early_exit_family_native']=dict(early_family.publish(early_data,q,early_pending),history=str(early_path))
     native_publications.append(('early_exit_family',early_pending,early_path))
     # The original source-only 24-coordinate teacher retains its independent
     # mapped-source domain; it is never a manufactured Actual observation.
     if v12_complete and month>=2:
      merged=W.parent/'TL_V16_MASK_REPAIR_WORK/archives/R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip'
      early_source=original_source_population(source_tape,month,merged)
      src_dir=output/'early_exit_source_native_history';src_dir.mkdir(parents=True,exist_ok=True)
      src_path=src_dir/f'month{month:02}.npz';src_pending=src_path.with_suffix('.pending.npz')
      np.savez_compressed(src_pending,**early_source)
      result['early_exit_source_native']={'history':str(src_path),'complete_month':True,'source_paths':early_source['source_rows'],'source_landmarks':len(early_source['x']),'deferred_source_heads':sum(len(historical_arguments(early_source,s,month+1)) for s in (0,1)) if month<9 else 0,'fit_called':False,'authority_changed':False}
      native_publications.append(('early_exit_source',src_pending,src_path))
     for name,mechanism in [('r132',r132),('r145',r145)]:
      inputs=mechanism.capture(n-1)
      complete=inputs.base['complete_month'];assert complete==v12_complete
      directory=output/(name+'_native_history');directory.mkdir(parents=True,exist_ok=True)
      path=directory/(f'month{month:02}.npz' if complete else f'month{month:02}_{n}_diagnostic.npz')
      pending=path.with_suffix('.pending.npz')
      connections=[]
      for recipient in [(b,s) for b in range(3) for s in range(2)]:
       for teacher in [recipient,*[(b,s) for b in range(3) if b!=recipient[0] for s in range(2)]]:
        for mode in (0,1):
         prepared=inputs.prepare(recipient,teacher,mode,month+1,diagnostic=not complete)
         connections.append(dict(recipient=recipient,teacher=teacher,mode=mode,domain=prepared['domain'],deferred=prepared.get('reason')))
      save_recipient_history(pending,inputs,name.upper())
      result[name+'_native']={**inputs.receipt,'recipient_connections':connections,'history':str(path),'complete_month':complete,'fit_called':False}
      native_publications.append((name,pending,path))
     # Deliver the LN15/LN16 original nonlinear specialist and grid/lattice
     # native evidence to its existing chronological learning consumer.
     from ln_fusion_connection import publish_native_reference
     ln_dir=output/'ln_native_history';ln_dir.mkdir(parents=True,exist_ok=True)
     ln_path=ln_dir/(f'month{month:02}.npz' if n==source_tape.stat().st_size//16 else f'month{month:02}_{n}_diagnostic.npz')
     ln_pending=ln_path.with_suffix('.pending.npz')
     ln_proof=publish_native_reference(ln,n-1,source_tape,ln_pending)
     result['ln15_ln16_native']={**ln_proof,'history':str(ln_path)}
     native_publications.append(('ln15_ln16',ln_pending,ln_path))
     # LN14_R1 recovery: one shared candidate geometry tape, independent
     # native book/side labels and 30 own/peer learning bank identities.
     # Historical R9 roles are auxiliary reference data only. No fitting.
     from ln14_r1_connection import publish as publish_ln14_r1
     from ln31_native_journal import NativeJournal
     ln14_journal=NativeJournal(q,f,z['s'][:len(f)],candidate[1],opportunity_records,complete_journal=True)
     ln14_archive=W.parent/'TL_V16_MASK_REPAIR_WORK/archives'/('R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip' if month==1 else 'R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip')
     ln14_dir=output/'ln14_r1_native_history';ln14_dir.mkdir(parents=True,exist_ok=True)
     ln14_path=ln14_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');ln14_pending=ln14_path.with_suffix('.pending.npz')
     result['ln14_r1_native']=dict(publish_ln14_r1(ln14_journal,month,source_tape,n-1,ln14_pending,role_archive=ln14_archive if ln14_archive.is_file() else None),history=str(ln14_path))
     native_publications.append(('ln14_r1',ln14_pending,ln14_path))
     # LN02_R1: isolated reconstruction, no training or authority; reuse the same pending causal geometry tape.
     from ln02_r1_connection import publish as publish_ln02_r1
     ln02_dir=output/'ln02_r1_native_history';ln02_dir.mkdir(parents=True,exist_ok=True)
     ln02_path=ln02_dir/ln14_path.name;ln02_pending=ln02_path.with_suffix('.pending.npz')
     result['ln02_r1_native']=dict(publish_ln02_r1(ln14_journal,ln14_pending,n-1,ln02_pending),history=str(ln02_path),geometry_history=str(ln14_path))
     native_publications.append(('ln02_r1',ln02_pending,ln02_path))
     if month>=2:
      lifecycle=LifecycleConsumers(new,h,q,f,z['s'][:N],book_inputs)
      result.update(lifecycle.capture(n-1))
      result.update(status='PASS_ORDINARY_LIFECYCLE_RECIPIENT_CONNECTION',month=month,quotes=n,closed=int(candidate[2][1]),execution_parity=True,actual_cash_cents=int(candidate[1][:,5].sum()),authority_changed=False)
      # RANGE05 source binding remains active; use prior completed history receipt,
      # not a redundant multi-month replay or re-fit.
      result['range05_native']=range05.capture_native(n-1)
      from ordinary_h02_connection import connect_h02_native
      h02_reference,h02_learning,result['h02']=connect_h02_native(new,h,book_inputs,source_tape,month,n-1)
      from ordinary_h03_connection import connect_h03_native
      h03_source,h03_learning,result['h03']=connect_h03_native(new,h,book_inputs,source_tape,month,n-1)
      from holding_h04_h05_h06_connection import connect_h04_h05_h06
      holding_histories,result['h04_h05_h06']=connect_h04_h05_h06(new,h,book_inputs,source_tape,month,n-1)
      from holding_h06r4c_4j_connection import connect_h06r4c_4j
      h06r_histories,result['h06r4c_4j']=connect_h06r4c_4j(new,h,book_inputs,source_tape,month,n-1)
      from h06r4p_pretraining import connect_h06r4p_native
      trace_source,trace_receiver,result['h06r4p']=connect_h06r4p_native(new,h,book_inputs,source_tape,month,n-1)
      from h06r4q_pretraining import connect_h06r4q_native
      race_source,race_receiver,result['h06r4q']=connect_h06r4q_native(new,h,book_inputs,source_tape,month,n-1,candidate[1],trace_source)
      from h06r4r_pretraining import connect_h06r4r_native
      economic_source,economic_receiver,result['h06r4r']=connect_h06r4r_native(race_source,race_receiver)
      result['h06r4r_event_handoff']=live4r.connect_matured(economic_receiver)
      result['h06r4r_native_event']=live4r.receipt()
      from h06r4s_pretraining import connect_h06r4s_native
      transfer_source,transfer_receiver,result['h06r4s']=connect_h06r4s_native(economic_source,economic_receiver)
      result['h06r4s_native_event']=live4s.connect_matured(transfer_receiver)
      live4r.close()
      from h06r4t_pretraining import connect_h06r4t_native
      r61_trace,r61_receiver,result['h06r4t']=live4t.connect(book_inputs,n-1)
      from h06r4u_pretraining import connect_h06r4u_native
      contract_source,contract_receiver,result['h06r4u']=live4u.connect(r61_receiver,candidate[1])
      from h06r4v_pretraining import connect_h06r4v_native
      ledger_contract_source,ledger_contract_receiver,result['h06r4v']=live4u.connect_ledger(contract_receiver,trace_source,r61_trace)
      from h06r4w_pretraining import connect_h06r4w_native
      memory_source,memory_receiver,result['h06r4w']=live4u.connect_memory(ledger_contract_receiver)
      from h06r4x_runtime_connection import connect_h06r4x_event
      full_contract_source,full_contract_receiver,result['h06r4x']=connect_h06r4x_event(memory_receiver,candidate[1])
      hypothesis_receiver=live4n.connect(full_contract_receiver)
      result['h06r4n']=hypothesis_receiver.receipt()
      from h06r4o_runtime_connection import FullHypothesisTransfer
      full_hypothesis_receiver=FullHypothesisTransfer(hypothesis_receiver)
      print('4F/4G native paths available',len(full_hypothesis_receiver.cache),flush=True)
      result['h06r4f_event']=live4f.finish()
      receiver4f=SequenceReceiver(full_hypothesis_receiver,live4f,live4e.states,SequenceSource(full_hypothesis_receiver.source.source))
      result['h06r4f_runtime']=receiver4f.consume()
      assert result['h06r4f_runtime']['recipient_origins']==54
      from h06r4f_sequence_connection import FrozenSequence
      bank=FrozenSequence(month);num=0
      assert result['h06r4f_runtime']['nonempty']>0 and result['h06r4f_event']['rows']>0
      for key,lane in receiver4f.lanes.items():
       if len(lane['times']):
        req=bank.requests(lane['data'],lane['own'][0]);num+=sum(len(v) for k,v in req.items() if k.endswith('_shadow'))
      result['h06r4f_runtime']['frozen_reference_requests']=num
      assert num>0
      print('4F native sequence recipients',result['h06r4f_runtime'],flush=True)
      # Intermediate receiver result is retained in the final cumulative receipt.

      from h06r4g_incremental_connection import IncrementalReceiver,IncrementalSource
      receiver4g=IncrementalReceiver(full_hypothesis_receiver,live4b,live4e.states,IncrementalSource(full_hypothesis_receiver.source.source))
      result['h06r4g_runtime']=receiver4g.consume()
      assert result['h06r4g_runtime']['recipient_origins']==54 and result['h06r4g_runtime']['events']>0
      print('4G native incremental recipients',result['h06r4g_runtime'],flush=True)
      from h06r4hi_connection import ClockTargetReceiver
      from h06r4k_connection import PairedReceiver
      from h06r4lm_connection import AdverseReceiver,StructuralReceiver
      # Retain all prior recipient consumers and append the new three mechanisms.
      try:
       clock_target=ClockTargetReceiver(full_hypothesis_receiver,live4t,live4e.states,month)
       result['h06r4h_runtime'],result['h06r4i_runtime']=clock_target.consume()
       paired=PairedReceiver(full_hypothesis_receiver,live4t,live4e.states,month,live4b)
       result['h06r4k_runtime']=paired.consume()
       adverse=AdverseReceiver(paired);result['h06r4l_runtime']=adverse.consume()
       structural=StructuralReceiver(paired);result['h06r4m_runtime']=structural.consume()
       from h06r_cycles123_connection import Cycle123Receiver
       inherited_cycles=Cycle123Receiver.from_frontier(full_hypothesis_receiver,live4e.states,month)
       # H00/H01 original complete foundational lifecycle mechanism group.
       # Native observed/retrospective book evidence, no fitted authority.
       from h00_h01_lifecycle_connection import LifecycleReceiver
       h00_h01=LifecycleReceiver(inherited_cycles,v12_complete)
       result['h00_h01_native']=h00_h01.connect()
       from native_prior_handoffs import LifecyclePriorHistory
       result['h00_h01_prior_history']=LifecyclePriorHistory(output,source_tape.parent,month,int(q['t'][0])).attach(h00_h01)
       h00_h01_dir=output/'h00_h01_native_history';h00_h01_dir.mkdir(parents=True,exist_ok=True)
       h00_h01_path=h00_h01_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz')
       h00_h01_pending=h00_h01_path.with_suffix('.pending.npz')
       result['h00_h01_native'].update(h00_h01.publish(h00_h01_pending),history=str(h00_h01_path))
       native_publications.append(('h00_h01',h00_h01_pending,h00_h01_path))
       from ddei06_event_transition_connection import DDEI06Receiver
       ddei06=DDEI06Receiver(inherited_cycles,v12_complete)
       result['ddei06_native']=ddei06.connect()
       ddei06_dir=output/'ddei06_native_history';ddei06_dir.mkdir(parents=True,exist_ok=True)
       ddei06_path=ddei06_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');ddei06_pending=ddei06_path.with_suffix('.pending.npz')
       result['ddei06_native'].update(ddei06.publish(ddei06_pending),history=str(ddei06_path))
       native_publications.append(('ddei06',ddei06_pending,ddei06_path))
       from ddei07_08_morphology_connection import DDEI0708Receiver
       ddei0708=DDEI0708Receiver(ddei06)
       result['ddei07_08_native']=ddei0708.connect()
       ddei0708_dir=output/'ddei07_08_native_history';ddei0708_dir.mkdir(parents=True,exist_ok=True)
       ddei0708_path=ddei0708_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');ddei0708_pending=ddei0708_path.with_suffix('.pending.npz')
       result['ddei07_08_native'].update(ddei0708.publish(ddei0708_pending),history=str(ddei0708_path))
       native_publications.append(('ddei07_08',ddei0708_pending,ddei0708_path))
       from ddei09_10_reserve_connection import DDEI0910Receiver
       ddei0910=DDEI0910Receiver(ddei0708)
       result['ddei09_10_native']=ddei0910.connect()
       ddei0910_dir=output/'ddei09_10_native_history';ddei0910_dir.mkdir(parents=True,exist_ok=True)
       ddei0910_path=ddei0910_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');ddei0910_pending=ddei0910_path.with_suffix('.pending.npz')
       result['ddei09_10_native'].update(ddei0910.publish(ddei0910_pending),history=str(ddei0910_path))
       native_publications.append(('ddei09_10',ddei0910_pending,ddei0910_path))
       from ddei11_13_competing_connection import DDEI111213Receiver
       ddei111213=DDEI111213Receiver(ddei06)
       result['ddei11_13_native']=ddei111213.connect()
       ddei111213_dir=output/'ddei11_13_native_history';ddei111213_dir.mkdir(parents=True,exist_ok=True)
       ddei111213_path=ddei111213_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');ddei111213_pending=ddei111213_path.with_suffix('.pending.npz')
       result['ddei11_13_native'].update(ddei111213.publish(ddei111213_pending),history=str(ddei111213_path))
       native_publications.append(('ddei11_13',ddei111213_pending,ddei111213_path))
       # All remaining DDEI01A–05 and DDEI14–15 join the same original
       # book-owned native histories. No fit or independent authority invoked.
       from ddei_family_connection import DDEIFamilyReceiver
       ddei_family=DDEIFamilyReceiver(ddei06,ddei111213)
       result['ddei_family_native']=ddei_family.connect()
       ddei_family_dir=output/'ddei_family_native_history';ddei_family_dir.mkdir(parents=True,exist_ok=True)
       ddei_family_path=ddei_family_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');ddei_family_pending=ddei_family_path.with_suffix('.pending.npz')
       result['ddei_family_native'].update(ddei_family.publish(ddei_family_pending),history=str(ddei_family_path))
       native_publications.append(('ddei_family',ddei_family_pending,ddei_family_path))
       for cycle in (1,2,3):
        result[f'h06r_cycle{cycle}_runtime']=inherited_cycles.connect(cycle)
       # Cycle 4A is an independent source mechanism; its four bases and
       # 25 policies must not be inferred from the 4C harvest subset.
       from h06r4a_native_connection import GridReceiver
       grid4a=GridReceiver(inherited_cycles)
       grid4a_receipt=grid4a.connect()
       grid4a_cut=int(inherited_cycles.q['t'][-1])+1
       grid4a_bindings=0;grid4a_calibration_bindings=0
       for lane_key,lane in grid4a.lanes.items():
        days=np.unique([int(inherited_cycles.q['t'][p['meta']['fill']])//86400000 for p in lane['packets']])
        # Native earlier-month split, retaining the source's 65% day boundary.
        # A bounded prefix is only an argument-binding witness, not a fit population.
        split=int(days[int(len(days)*.65)]*86400000) if len(days) else grid4a_cut
        contract=grid4a.deferred(lane_key,grid4a_cut,split)
        calibration=grid4a.calibration_arguments(lane_key,grid4a_cut,split)
        grid4a_bindings+=len(contract['fits'])+1
        grid4a_calibration_bindings+=len(calibration['policies'])
       result['h06r4a_runtime']=dict(grid4a_receipt,deferred_original_bindings=grid4a_bindings,calibration_policy_bindings=grid4a_calibration_bindings,training_eligible=False,complete_native_month=v12_complete,fit_called=False)
       # Cycles 1–3 and the independent original APEEG 4A learner consume
       # the preceding committed native history, not the current month's labels.
       from h06r_prior_handoffs import H06RPrior,publish as publish_h06r
       result['h06r_cycles_grid_prior']=H06RPrior(output,source_tape.parent,month,int(q['t'][0])).attach(inherited_cycles,grid4a)
       hd=output/'h06r_cycles_grid_native_history';hd.mkdir(parents=True,exist_ok=True)
       hp=hd/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');ht=hp.with_suffix('.pending.npz')
       result['h06r_cycles_grid_native']=dict(publish_h06r(inherited_cycles,source_tape,ht,v12_complete),history=str(hp))
       native_publications.append(('h06r_cycles_grid',ht,hp))
       from hft02_03_connection import HFTReceiver
       from hft04_05_connection import HFT45Receiver
       from hft06_connection import HFT6Receiver
       from hft08_connection import HFT8Receiver
       inherited_hft=HFTReceiver(inherited_cycles)
       for mechanism in (2,3):
        result[f'hft{mechanism:02d}_runtime']=inherited_hft.connect(mechanism)
       inherited_hft45=HFT45Receiver(inherited_hft)
       for mechanism in (4,5):
        result[f'hft{mechanism:02d}_runtime']=inherited_hft45.connect(mechanism)
       inherited_hft6=HFT6Receiver(inherited_hft)
       result['hft06_runtime']=inherited_hft6.connect()
       inherited_hft8=HFT8Receiver(inherited_hft)
       result['hft08_runtime']=inherited_hft8.connect()
       from hft08_parent_memory_connection import HFT8ParentMemoryReceiver
       inherited_hft8_parent=HFT8ParentMemoryReceiver(inherited_hft8)
       result['hft08_parent_memory_runtime']=inherited_hft8_parent.connect()
       from hft01_endpoint_memory_connection import HFT1EndpointReceiver as HFT1Receiver
       from hft01_07_learner_connection import HFT7LearnerReceiver
       inherited_hft1=HFT1Receiver(inherited_hft)
       result['hft01_learner_runtime']=inherited_hft1.connect()
       from hft01_original_fold import OriginalHFT01Fold
       result['hft01_original_reference_fold']=OriginalHFT01Fold(source_tape.parent,month,int(q['t'][0])).attach(inherited_hft1)
       from hft01_native_history import HFT01Prior,publish as publish_hft01
       result['hft01_native_prior']=HFT01Prior(output,source_tape.parent,month,int(q['t'][0])).attach(inherited_hft1)
       hd=output/'hft01_native_history';hd.mkdir(parents=True,exist_ok=True)
       hp=hd/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');ht=hp.with_suffix('.pending.npz')
       result['hft01_native']=dict(publish_hft01(inherited_hft1,ht,v12_complete,source_tape),history=str(hp))
       native_publications.append(('hft01',ht,hp))
       inherited_hft7=HFT7LearnerReceiver(inherited_hft)
       result['hft07_learner_runtime']=inherited_hft7.connect()
       from hft09_learner_connection import HFT9Receiver
       inherited_hft9=HFT9Receiver(inherited_hft8_parent)
       result['hft09_learner_runtime']=inherited_hft9.connect()
       from hft10_trajectory_connection import HFT10Receiver
       hft10=HFT10Receiver(inherited_hft9,v12_complete)
       from native_prior_handoffs import HFT10PriorHistory
       result['hft10_prior_history']=HFT10PriorHistory(output,source_tape.parent,month,int(q['t'][0])).attach(hft10)
       result['hft10_native']=hft10.connect()
       hft10_dir=output/'hft10_native_history';hft10_dir.mkdir(parents=True,exist_ok=True)
       hft10_path=hft10_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');hft10_pending=hft10_path.with_suffix('.pending.npz')
       result['hft10_native'].update(hft10.publish(hft10_pending),history=str(hft10_path))
       native_publications.append(('hft10',hft10_pending,hft10_path))
       from hft08_active_guard_connection import ActiveGuardReceiver
       active_guard=ActiveGuardReceiver(new,h,q,np.memmap(source_tape,QT,'r'),month,candidate[1])
       result['hft08_active_guard_runtime']=active_guard.connect(n-1)
       from plerci_sequence_connection import SequenceReceiver
       from plerci_capital_connection import ActualChain,CapitalReceiver
       seqref={tuple(p['identity']):np.asarray(p['grades']['reference']['exit']).reshape(-1) for p in full_hypothesis_receiver.cache.values() if p is not None}
       plerci_seq=SequenceReceiver(inherited_cycles,f[::2],seqref)
       result['plerci08_09_runtime']=plerci_seq.connect()
       from plerci01_03_connection import InitialReceiver,source_arguments
       plerci_initial=InitialReceiver(plerci_seq)
       plerci_initial.source_teacher_arguments=source_arguments
       result['plerci01_03_runtime']=plerci_initial.connect()
       from range01_native_connection import Range01Receiver
       range01_receiver=Range01Receiver(plerci_seq)
       result['range01_runtime']=range01_receiver.connect()
       from range01_teacher_connection import Range01Learning
       range01_learning=Range01Learning(range01_receiver)
       range01_teacher_receipt=range01_learning.prepare()
       range01_teacher_cut=int(plerci_seq.q['t'][-1])+1
       range01_teacher_receipt.update(teacher_bindings=sum(range01_learning.teacher_arguments(k,range01_teacher_cut) is not None for k in range01_learning.jobs),progression_bindings=sum(range01_learning.progression_arguments(k,range01_teacher_cut,range01_receiver.cut) is not None for k in range01_learning.jobs),fit_called=False,authority_changed=False)
       result['range01_independent_teacher']=range01_teacher_receipt

       from range02_connection import Range02Receiver
       range02_receiver=Range02Receiver(plerci_seq)
       result['range02_runtime']=range02_receiver.connect()
       from range03_04_connection import Range0304Receiver
       range03_04_receiver=Range0304Receiver(plerci_seq)
       result['range03_04_runtime']=range03_04_receiver.connect()
       from range05_independent_connection import Range05Independent
       from range_directional_teacher_connection import DirectionalTeachers
       range05_independent=Range05Independent(range03_04_receiver)
       result['range05_independent']=range05_independent.prepare()
       range_directional_teachers=DirectionalTeachers(range05_independent)
       result['range_directional_teachers']=range_directional_teachers.build()
       from range05_proposal_receiver import ProposalReceiver
       range05_proposals=ProposalReceiver(range05_independent,v12_complete)
       result['range05_proposal_native']=range05_proposals.connect()
       proposal_dir=output/'range05_proposal_native_history';proposal_dir.mkdir(parents=True,exist_ok=True)
       proposal_path=proposal_dir/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');proposal_pending=proposal_path.with_suffix('.pending.npz')
       result['range05_proposal_native'].update(range05_proposals.publish(proposal_pending),history=str(proposal_path))
       native_publications.append(('range05_proposal',proposal_pending,proposal_path))
       from ln17_25_connection import LN1725Receiver
       ln17_25_receiver=LN1725Receiver(inherited_cycles)
       result['ln17_25_runtime']=ln17_25_receiver.connect(legacy_teacher=False)
       from ln26_29_connection import LN2629Receiver
       from ln26_33_teacher_connection import TeacherReceiver,LaterReceiver
       ln26_29_receiver=LN2629Receiver(inherited_cycles)
       result['ln26_29_runtime']=ln26_29_receiver.connect()
       ln26_29_teacher=TeacherReceiver(inherited_cycles,ln26_29_receiver.teacher_streams,ln26_29_receiver.lanes)
       result['ln26_29_teacher']=ln26_29_teacher.connect()
       from ln31_native_journal import NativeJournal
       ln31_journal=NativeJournal(ln26_29_receiver.q,f,z['s'][:len(f)],candidate[1],opportunity_records,complete_journal=True)
       from ln17_19_journal_learning import LN1719JournalLearning
       ln17_19_learning=LN1719JournalLearning(ln31_journal,inherited_cycles.lane_map)
       result['ln17_19_original_learning']=ln17_19_learning.connect()
       from ln20_25_journal_learning import LN2025JournalLearning
       ln20_25_learning=LN2025JournalLearning(ln31_journal,inherited_cycles.lane_map)
       result['ln20_25_original_learning']=ln20_25_learning.connect()
       ln17_25_receiver.journal_learning={17:ln17_19_learning,18:ln17_19_learning,19:ln17_19_learning,**{n:ln20_25_learning for n in range(20,26)}}
       # Deferred original source callable interfaces; never invoke fitting here.
       from functools import partial
       ln17_19_fold_callables={key:partial(ln17_19_learning.prepare_fold,key) for key in ln17_19_learning.routes}
       ln20_25_fold_callables={key:partial(ln20_25_learning.prepare_fold,key) for key in ln20_25_learning.routes}
       ln22_innovation_callables={key:partial(ln20_25_learning.prepare_innovation,key) for key in ln20_25_learning.routes}
       ln17_19_calibration_callables={key:partial(ln17_19_learning.prepare_calibration,key) for key in ln17_19_learning.routes}
       ln20_25_calibration_callables={key:partial(ln20_25_learning.prepare_calibration,key) for key in ln20_25_learning.routes}
       result['ln17_19_original_learning']['deferred_recipient_fold_callables']=len(ln17_19_fold_callables)
       result['ln20_25_original_learning']['deferred_recipient_fold_callables']=len(ln20_25_fold_callables)
       from ln26_authority_learning import LN26AuthorityLearningReceiver
       ln26_authority_learning=LN26AuthorityLearningReceiver(ln26_29_receiver,journal=ln31_journal)
       result['ln26_original_authority_learning']=ln26_authority_learning.connect()
       from ln27_28_competing_learning import LN2728LearningReceiver
       ln27_28_learning=LN2728LearningReceiver(ln26_29_receiver,journal=ln31_journal)
       result['ln27_28_original_learning']=ln27_28_learning.connect()
       from functools import partial
       ln26_native_fold_callables={b:partial(ln26_authority_learning.prepare_native_fold,b,month) for b in range(3)}
       ln27_28_native_fold_callables={b:partial(ln27_28_learning.prepare_native_fold,b,month) for b in range(3)}
       result['ln26_original_authority_learning']['deferred_book_fold_callables']=len(ln26_native_fold_callables)
       result['ln27_28_original_learning']['deferred_book_fold_callables']=len(ln27_28_native_fold_callables)
       from ln29_expert_learning_connection import LN29ExpertReceiver
       from ln30_original_admission import LN30AdmissionReceiver
       ln29_expert_learning=LN29ExpertReceiver(ln26_29_receiver,journal=ln31_journal)
       result['ln29_individual_expert_learning']=ln29_expert_learning.connect()
       from functools import partial
       ln29_native_fold_callables={b:partial(ln29_expert_learning.prepare_native_fold,b,month) for b in range(3)}
       result['ln29_individual_expert_learning']['deferred_book_fold_callables']=len(ln29_native_fold_callables)
       ln29_reference_fold_callable=ln29_expert_learning.prepare_source_fold
       result['ln29_individual_expert_learning']['original_reference_fold_callable']=True
       from ln31_complete_connection import LN31CompleteReceiver
       ln31=LN31CompleteReceiver(ln26_29_receiver,journal=ln31_journal)
       result['ln31_family_connection']=ln31.connect()
       ln31_cut=int(ln26_29_receiver.q['t'][-1])+1
       result['ln31_family_connection']['native_original_fit_bindings']=sum(v['original_contract']['arguments'] is not None for key in ln31.routes for v in ln31.read(key,ln31_cut)['learners'].values())
       ln30_original_admission=LN30AdmissionReceiver(ln26_29_receiver)
       result['ln30_original_admission']=ln30_original_admission.connect()
       from ln30_composite_connection import LN30CompositeReceiver
       ln30_composite=LN30CompositeReceiver(ln26_29_receiver,ln30_original_admission,journal=ln31_journal)
       result['ln30_composite_connection']=ln30_composite.connect()
       from ln30_composite_learning import prepare as prepare_ln30_composite_learning
       ln30_composite_learning={b:prepare_ln30_composite_learning(ln30_composite,b,int(ln26_29_receiver.q['t'][-1])+1) for b in range(3)}
       result['ln30_composite_connection']['deferred_book_learner_bindings']=sum(v['arguments'] is not None for z in ln30_composite_learning.values() for v in z.values())
       # Original R9 leg identities are reference-only. Expose the original
       # role and structural learning functions separately from native books.
       ln30_reference_role_fold=ln30_composite.prepare_reference_role_fold
       result['ln30_composite_connection']['original_reference_role_fold_callable']=callable(ln30_reference_role_fold)
       ln30_33_receiver=LaterReceiver(ln26_29_receiver,ln31=ln31,ln30=ln30_composite)
       result['ln30_33_runtime']=ln30_33_receiver.connect()
       from ln34_45_connection import LN3445Receiver
       from ln34_45_policy_connection import LN3445PolicyReceiver
       ln34_45_receiver=LN3445Receiver(inherited_cycles,ln30_33_receiver)
       result['ln34_45_runtime']=ln34_45_receiver.connect()
       from ln35_complete_connection import LN35Receiver,prepare_recipient_learning as prepare_ln35_learning
       ln35_receiver=LN35Receiver(inherited_cycles.q,month,ln31_journal,{k:v['source'] for k,v in ln26_29_receiver.lanes.items()},source_rows=ln34_45_receiver.ln35_source_rows)
       result['ln35_learning_connection']=ln35_receiver.connect()
       ln35_fit_callable=prepare_ln35_learning
       ln35_fixed_reference=ln35_receiver.fixed_parent_reference()
       result['ln35_learning_connection']['original_fixed_reference_parents']=list(ln35_fixed_reference)
       ln34_45_policy_receiver=LN3445PolicyReceiver(ln34_45_receiver)
       result['ln34_45_policy_runtime']=ln34_45_policy_receiver.connect()
       from ln01_r1_connection import LN01R1Receiver
       ln01_r1_receiver=LN01R1Receiver(inherited_cycles)
       result['ln01_r1_runtime']=ln01_r1_receiver.connect()
       from ln43_44_complete_connection import LN4344CompleteReceiver
       from ln45_fold_connection import LN45FoldReceiver
       ln43_44_teacher_receiver=LN4344CompleteReceiver(inherited_cycles,policy=ln34_45_policy_receiver)
       result['ln43_44_teacher_runtime']=ln43_44_teacher_receiver.connect()
       ln43_44_learning={k:ln43_44_teacher_receiver.complete_inputs(k,int(inherited_cycles.q['t'][-1])+1) for k in ln43_44_teacher_receiver.lanes}
       result['ln43_44_teacher_runtime']['original_fit_ready_packets']=sum(sum(len(x['y'])>0 for x in j['backward'].hazard.values())+sum(len(x['y'])>0 for n in ('event','risk','intervention','entry_and_action') for x in j[n].values()) for j in ln43_44_learning.values())
       if ln4344_receiver_sink is not None:ln4344_receiver_sink(ln43_44_teacher_receiver)
       ln45_fold_receiver=LN45FoldReceiver(ln43_44_teacher_receiver)
       result['ln45_fold_runtime']=ln45_fold_receiver.connect()


       if range05_independent.month>1:
        proposal_ref_rows=0
        proposal_ref_known=0
        for lane_key in range05_independent.lanes:
         proposal_packet=range05_independent.proposal_packet(lane_key,dict(heads=range05_independent.source.head[range05_independent.month]),diagnostic=True)
         proposal_ref_rows+=len(proposal_packet['f'])
         proposal_ref_known+=int(proposal_packet['valid'].sum())
        result['range05_proposal_reference']=dict(rows=proposal_ref_rows,known=proposal_ref_known,reference_only=True,fit_called=False)


       from plerci_recovery_connection import RecoveryReceiver,historical_arguments
       from plerci_recovery_policy_reference import RecoveryPolicyReference
       recovery=RecoveryReceiver(plerci_seq)
       recovery.source_teacher_arguments=historical_arguments
       result['plerci04_07_runtime']=recovery.connect()
       recovery.policy_reference=None
       if month>=2:
        recovery.policy_reference=RecoveryPolicyReference(q,z,e,month)
        result['plerci04_07_runtime']['original_policy_interfaces']=list(recovery.policy_reference.interfaces())

       actual_chain=ActualChain(q,f,candidate[1],month,complete_journal=True)
       plerci_capital=CapitalReceiver(plerci_seq,actual_chain)
       result['plerci10_12_runtime']=plerci_capital.connect()
       from plerci_longitudinal_feedback import BookFeedback,attach_capital_feedback,NativeBranchSupport
       longitudinal=BookFeedback(inherited_cycles,prior_book_feedback)
       result['plerci_longitudinal_runtime']=longitudinal.connect()
       result['plerci_longitudinal_runtime']['capital_consumer']=attach_capital_feedback(longitudinal,plerci_capital)
       # Persist original native directional evidence only; never virtual collateral.
       plerci_path=plerci_history_path(output,month,n,v12_complete)
       plerci_pending=plerci_path.with_suffix('.pending.npz')
       result['plerci_longitudinal_native']=dict(publish_plerci_history(longitudinal,source_tape,n,plerci_pending,complete=v12_complete),prior=plerci_prior_proof,history=str(plerci_path))
       native_publications.append(('plerci_longitudinal',plerci_pending,plerci_path))
       from plerci_opportunity_teacher_connection import MatureOpportunity,AffordableTeacher,native_book_records,source_bindings
       from plerci_source_capital_sequence_teachers import original_capital_sequence_bindings
       from plerci_daily_teacher_reference import saved_daily_source_arguments


       opportunity_population=MatureOpportunity(q,f,z['s'][:len(f)],candidate[1],opportunity_records,complete_journal=True)
       opportunity_cut=int(q['t'][-1])+1
       result['plerci03_opportunity_teacher_runtime']=opportunity_population.attach(plerci_initial,opportunity_cut)
       affordable_teacher=AffordableTeacher(opportunity_population,plerci_capital.lanes,month)
       result['plerci11_affordable_teacher_runtime']=affordable_teacher.connect(opportunity_cut)
       plerci_capital.affordable_teacher=affordable_teacher
       plerci_capital.opportunity_teacher_arguments=affordable_teacher.opportunity
       plerci_capital.wait_teacher_arguments=affordable_teacher.wait
       plerci_capital.original_opportunity_teacher_arguments=source_bindings
       plerci_capital.original_capital_sequence_teacher_arguments=original_capital_sequence_bindings
       plerci_seq.original_source_teacher_arguments=original_capital_sequence_bindings
       from plerci_month_daily_teacher_connection import complete_source_daily_arguments
       from plerci_episode_branch_native_teachers import native_episode_arguments,native_action_arguments,native_release_arguments
       from plerci01_03_connection import source_arguments as initial_source_arguments
       from plerci_recovery_connection import historical_arguments as recovery_source_arguments
       plerci_capital.original_daily_source_arguments=complete_source_daily_arguments
       plerci_initial.original_source_teacher_arguments=initial_source_arguments
       plerci_initial.original_recovery_source_arguments=recovery_source_arguments
       result['plerci_full_teacher_interfaces']={'daily_source_forward_months':list(range(3,10)),'isolated_episode_domains':['predicted','buy-only','sell-only'],'branch_domain':'predicted','reserve_scenarios':['natural','stress'],'fit_called':False,'authority_changed':False,'independent_account_population_claim':False}


       from plerci_cliff_connection import CliffReceiver
       from plerci_episode_connection import EpisodeReceiver
       from plerci_branch_release_connection import BranchReleaseReceiver
       cliff=CliffReceiver(new,h,q,f,z['s'][:len(f)],candidate[1],month,latency=0,leverage=500.,schedule_side=z['chosen'])
       result['plerci13_15_runtime']=cliff.connect(n-1)
       episode=EpisodeReceiver(q,f,month)
       episode.native_reference_teacher_arguments=native_episode_arguments
       result['plerci16_19_runtime']=episode.connect(n-1)
       branch_release=BranchReleaseReceiver(new,h,q,month)
       branch_release.native_action_reference_teacher_arguments=native_action_arguments
       branch_release.native_release_reference_teacher_arguments=native_release_arguments
       result['plerci20_27_runtime']=branch_release.connect(n-1)
       from plerci_reserve_source_completion import SourceCompleteReserveReceiver
       reserve=SourceCompleteReserveReceiver(new,h,q,month)
       from plerci_native_branch_teacher import NativeAccountBranches
       from functools import partial
       from verify_plerci_native_veto import NativeMaturityBranches,veto_pairs
       reserve.isolated_reference_factory=partial(NativeMaturityBranches,month,q,z,e)
       reserve.isolated_veto_pairs=veto_pairs

       result['plerci28_39_runtime']=reserve.connect(n-1)
       reserve.native_branch_support=NativeBranchSupport.saved(month,int(q['t'][0]))
       result['plerci_native_branch_support_runtime']=reserve.native_branch_support.attach(reserve)
       from plerci_account_teacher_router import AccountTeacherRouter
       account_teacher_router=AccountTeacherRouter(month,int(q['t'][0]))
       result['plerci_account_teacher_runtime']=account_teacher_router.attach(plerci_capital,episode,branch_release,reserve)
       from native_prior_handoffs import PLERCIPriorAccounts
       result['plerci_prior_native_accounts']=PLERCIPriorAccounts(output,source_tape.parent,month,int(q['t'][0])).attach(account_teacher_router)
       if month>=4:
        result['plerci_book_account_cohort_runtime']=account_teacher_router.connect_native_cohorts(month,q,z,e,candidate[1],opportunity_records)
        d=output/'plerci_book_account_inputs';p=d/(f'month{month:02}.npz' if v12_complete else f'month{month:02}_{n}_diagnostic.npz');pending=p.with_suffix('.pending.npz')
        result['plerci_book_account_inputs_native']=dict(account_teacher_router.native_cohorts.publish(pending,source_tape,complete=v12_complete),history=str(p))
        native_publications.append(('plerci_book_account_inputs',pending,p))


      finally:live4t.release_clock()
     else:
      result.update(month=month,quotes=n,closed=int(candidate[2][1]),execution_parity=True,actual_cash_cents=int(candidate[1][:,5].sum()),original_cold_start=True,authority_changed=False)
     # Only publish a full R99 month after all inherited downstream consumers
     # have returned successfully. A failed lifecycle cannot authorize carry.
     if r99_native.complete_native_month:
      result['r99_carry']=r99_store.commit(r99_native,source_tape,frontier=n-1,offer_count=v16.r99_port.calls,record_count=len(opportunity_records),execution_finished=True,execution_parity=True)
      if forward_writer is not None:result['r99_forward_evidence']=forward_writer.commit(r99_native,result['r99_carry'])
     elif forward_writer is not None:
      result['r99_forward_evidence']={'received_offers':forward_writer.count,'training_eligible':False,'published':False}
     # Publish the native history only after all cumulative consumers return.
     os.replace(v12_pending,v12_history)
     result['r66_r68_native']['history_sha256']=sha(v12_history)
     result['r61_native']['history_sha256']=result['r66_r68_native']['history_sha256']
     for name,pending,path in native_publications:
      os.replace(pending,path);result[name+'_native']['history_sha256']=sha(path)
     out=output/f'inherited_dual_entry_m{month}_{n}_receipt.json'
     tmp=out.with_suffix('.json.tmp');tmp.write_text(json.dumps(result,indent=2)+'\n');os.replace(tmp,out);print(json.dumps(result),flush=True)

    finally:
     if forward_writer is not None:forward_writer.close()
     for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)

    return result

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('month',type=int);p.add_argument('quotes',type=int);p.add_argument('--original-mode',type=int,required=True);p.add_argument('--entry-directory');p.add_argument('--loss-entry-directory');a=p.parse_args()
    run_month(a.month,a.quotes,entry_directory=a.entry_directory,original_mode=a.original_mode,loss_entry_directory=a.loss_entry_directory)
