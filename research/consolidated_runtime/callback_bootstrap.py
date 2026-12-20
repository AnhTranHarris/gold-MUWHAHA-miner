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
@H
def history(p,n,out):
 try:
  q=tape(p,n);arr(out,'f8',300)[:]=V1.history(q['t'],q['b'],q['a'],n-1,V1.CLOCKS).ravel();counts['history']+=1;return 1
 except BaseException:errors.append(traceback.format_exc());return 0
@O
def oracle(p,n,f,out,meta):
 try:
  q=tape(p,n);z,*m=V1.oracle(q['t'],q['b'],q['a'],f);arr(out,'f8',24)[:]=z.ravel();arr(meta,'i8',5)[:]=m;counts['oracle']+=1;return 1
 except BaseException:errors.append(traceback.format_exc());return 0
GF=['best_trade_cents','best_action_cents','same_side_peak_cents','opposite_side_peak_cents','direction_regret_cents','reference_exit_comparable','exit_regret_cents','total_trade_regret_cents','wait_inclusive_regret_cents','direction_correct_exclusive','strict_continuity']
def grade_values(id,s,c,ms,es,f,e,z,m):
 d=pd.DataFrame(dict(original_row=[id],side=['SELL' if s else 'BUY'],aligned_net_cents=[c],reference_hold_ms=[es-ms],entry_time_msc=[ms],exit_time_msc=[es]));return V1.ledger(d,1,np.array([[f,e,1,1]],'i8'),z.reshape(1,2,12),m.reshape(1,5)).iloc[0][GF].to_numpy(dtype='f8')
@G
def grade(id,s,c,ms,es,f,e,z,m,out):
 try:arr(out,'f8',11)[:]=grade_values(id,s,c,ms,es,f,e,arr(z,'f8',24),arr(m,'i8',5));counts['grader']+=1;return 1
 except BaseException:errors.append(traceback.format_exc());return 0
MODE=sys.argv[1]; ENABLE_V8=MODE=='v8'; ENABLE_V7=MODE in ('v7','v8'); ENABLE_V6=MODE in ('v6','v7','v8'); MODE='v5full' if ENABLE_V6 else MODE; ENABLE_LOCAL=MODE=='v5full'; ENABLE_TRANSITION=MODE in ('v5transition','v5full'); MODE='v5' if ENABLE_TRANSITION else MODE; assert MODE in ('v1','r1','r2','r3','r4','r5a','r5b','r5cde','v4','v5'); ENABLE_R1=MODE!='v1'; ENABLE_R2=MODE in ('r2','r3','r4','r5a','r5b','r5cde','v4','v5'); ENABLE_R3=MODE in ('r3','r4','r5a','r5b','r5cde','v4','v5'); ENABLE_R4=MODE in ('r4','r5a','r5b','r5cde','v4','v5'); ENABLE_R5=MODE in ('r5a','r5b','r5cde','v4','v5'); ENABLE_R5B=MODE in ('r5b','r5cde','v4','v5'); ENABLE_R5CDE=MODE in ('r5cde','v4','v5'); ENABLE_V4=MODE in ('v4','v5'); ENABLE_V5=MODE=='v5'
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
 v16=OriginalV16();v16_fixture={} if os.environ.get('V16_NATIVE_UNION')=='1' else dict(np.load(W/'v16_archive_union_fixture.npz'));v16_index={int(f)-1:i for i,f in enumerate(v16_fixture.get('f',[]))};V16O=C.CFUNCTYPE(I,I,I,L,P,P);V16CB=C.CFUNCTYPE(I,I,P,P,P,P);V16POL=C.CFUNCTYPE(I,I,I,L,L,P,P,P,P);V16TEACH=C.CFUNCTYPE(I,I,I,I,P,P)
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
