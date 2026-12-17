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
lib=C.CDLL(str(W/'engine_aovl.so'))
def B(name,args,ret=I):
 f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
q=np.fromfile(W/'quotes.bin',QT);n=len(q)
offers=np.fromfile(W/'offers1.bin',dtype=[('decision','<i4'),('fill','<i4'),('parent','i1'),('scores','<f4',(7,2))]); assert (W/'args1').read_text().split()[0]=='1';a=offers[(offers['fill']<n)&(offers['parent']>=0)];f0=np.ascontiguousarray(a['fill'],'i4');s0=np.ascontiguousarray(a['parent'],'i1');assert np.all(f0==a['decision']+1);assert np.max(np.arange(len(f0))-np.searchsorted(np.sort(q['t'][f0]+30000),q['t'][f0-1],'left'),initial=0)<3
f=np.repeat(f0,2);s=np.tile(np.array([0,1],'i1'),len(f0));off=np.zeros(len(f)+1,'i4');scores=np.ascontiguousarray(a['scores'].reshape(-1,14),'f4');th=np.zeros(2,'f8');empty=np.zeros(1,'i4');ch=np.zeros(4,'i1');z9=np.zeros(13,'f4');mask=np.zeros(13,'u1');ef=np.zeros(65,'f4');st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8');out=np.zeros((len(f),17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8');ABI=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I]
B('configure_leverage',[F],None)(500.);h=B('hg_event_begin',ABI,P)(ptr(q),n,n,ptr(f),ptr(s),len(f),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),0,0,1,ptr(st),ptr(out),ptr(diag),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,0.,0.,0,1,int(f0[0]));assert h
advance=B('hg_event_advance',[P,I]); read_state=B('hg_event_read',[P,P,P,P]); finish=B('hg_event_finish',[P]); free=B('hg_event_free',[P],None)
get_count=B('hg_aovl_count',[P]); lane_count=B('hg_aovl_lane_count',[P,I,I,I,I]);lane_read=B('hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);rec_read=B('hg_aovl_record',[P,I,L,P,P,P,P,P,P]);dec_read=B('hg_aovl_decision_read',[P,I,I,I,L,P,P,P]);book_count=B('dl41_count',[P]);book_read=B('dl41_read',[P,P,I]);loss_read=B('ml_read',[P,P,I]);pair_native=B('hg3_read_pair',[P,I,I,I,I,I,P,I]);clone=0
try:
 assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h)
 clone=B('hg_event_clone',[P],P)(h);assert clone
 assert B('hg_aovl_bind',[P,H,O,G,R,RL])(h,history,oracle,grade,r1,r1label)
 if ENABLE_R5:assert B('hg_aovl_r5_bind',[P,R5CB])(h,r5a_cb)
 if ENABLE_R5B:assert B('hg_aovl_r5b_bind',[P,R5CB])(h,r5b_cb)
 if ENABLE_R5CDE:assert B('hg_aovl_r5cde_bind',[P,R5CDECB])(h,r5cde_cb)
 if ENABLE_V4:assert B('hg_aovl_v4_bind',[P,V4CB,V4PATH])(h,v4_cb,v4path_cb)
 if ENABLE_V5:assert B('hg_aovl_v5_bind',[P,V5CB])(h,v5_cb)
 if ENABLE_TRANSITION:assert B('hg_aovl_transition_bind',[P,TRCB])(h,tr_cb)
 if ENABLE_LOCAL:assert B('hg_aovl_local_bind',[P,LCB])(h,lc_cb)
 if ENABLE_V6:assert B('hg_aovl_v6_bind',[P,V6CB,F])(h,v6_cb,v6.threshold)
 if ENABLE_V6 and os.environ.get('V6_SOURCE_STATE_REPLAY')=='1':assert B('hg_aovl_v6_enable_source_state_replay',[P])(h)
 if ENABLE_V7:assert B('hg_aovl_v7_bind',[P,V7CB])(h,v7_cb)
 if ENABLE_V8:assert B('hg_aovl_v8_bind',[P,V8CB])(h,v8_cb)
 if ENABLE_V8 and os.environ.get('ENABLE_V9')=='1':assert B('hg_aovl_v9_bind',[P,V9CB,V9POL])(h,v9_cb,v9_policy)
 if ENABLE_V8 and os.environ.get('ENABLE_V10')=='1':assert B('hg_aovl_v10_bind',[P,V10CB,V10POL])(h,v10_cb,v10_policy)
 if ENABLE_V8 and os.environ.get('ENABLE_V11')=='1':assert B('hg_aovl_v11_bind',[P,V11CB,V11POL])(h,v11_cb,v11_policy)
 if ENABLE_V8 and os.environ.get('ENABLE_V11_EVENT')=='1':assert B('hg_aovl_v11_event_bind',[P,EVCB,UNCB])(h,ev_cb,ev_union)
 if ENABLE_V8 and os.environ.get('ENABLE_V12')=='1':assert B('hg_aovl_v12_bind',[P,V12CB,V12POL,V12TEACH])(h,v12_cb,v12_policy,v12_teach)
 if ENABLE_V8 and os.environ.get('ENABLE_V13')=='1':assert B('hg_aovl_v13_bind',[P,V13CB,V13POL,V13TEACH])(h,v13_cb,v13_policy,v13_teach)
 if ENABLE_V8 and os.environ.get('ENABLE_V14')=='1':assert B('hg_aovl_v14_bind',[P,V14CB,V14POL,V14TEACH])(h,v14_cb,v14_policy,v14_teach)
 if ENABLE_V8 and os.environ.get('ENABLE_V15')=='1':assert B('hg_aovl_v15_bind',[P,V15CB,V15POL,V15TEACH])(h,v15_cb,v15_policy,v15_teach)
 if ENABLE_V8 and os.environ.get('ENABLE_V16')=='1':assert B('hg_aovl_v16_bind',[P,V16O,V16CB,V16POL,V16TEACH])(h,V16O() if os.environ.get('V16_NATIVE_UNION')=='1' else v16_offer,v16_cb,v16_policy,v16_teach)
 if ENABLE_V8 and os.environ.get('ENABLE_V17')=='1':assert B('hg_aovl_v17_bind',[P,V17CB,V17POL,V17TEACH])(h,v17_cb,v17_policy,v17_teach)
 if ENABLE_V8 and os.environ.get('ENABLE_V18')=='1':assert B('hg_aovl_v18_bind',[P,V18CB,V18TEACH])(h,v18_cb,v18_teach)
 if ENABLE_V8 and os.environ.get('ENABLE_V19')=='1':assert B('hg_aovl_v19_bind',[P,V19CB])(h,v19_cb)
 if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':assert B('hg_aovl_v20_bind',[P,V20CB])(h,v20_cb)
 if ENABLE_V8 and os.environ.get('ENABLE_V21')=='1':assert B('hg_aovl_v21_bind',[P,V21CB,V21TARGET])(h,v21_cb,v21_target)
 if ENABLE_R3:assert B('hg_aovl_r34_bind',[P,R,RF,EF,MF])(h,r2,r3,execution,memory_cb),errors
 elif ENABLE_R2:assert B('hg_aovl_r2_bind',[P,R])(h,r2)
 # Each decision is issued by the native entry loop, callbacks see only received prefix.
 for end in list(range(max(int(f0[0])+1,501),n,501))+[n]:
  if advance(h,end)!=1:raise RuntimeError(errors)
  if end%5000==1 or end==n: print('native frontier',end,flush=True)
 assert finish(h) and read_state(h,ptr(st),ptr(out),ptr(diag));connected=(st.copy(),out.copy(),diag.copy())
 assert advance(clone,n) and finish(clone) and read_state(clone,ptr(st),ptr(out),ptr(diag));assert all(np.array_equal(x,y) for x,y in zip(connected,(st,out,diag)))
 assert not errors,errors;assert B('hg3_decisions',[P],L)(h)==len(f0)
 nb=book_count(h); assert nb==get_count(h)>0;book=np.zeros((nb,23),'i8');loss=book.copy();assert book_read(h,ptr(book),nb) and loss_read(h,ptr(loss),nb);assert np.array_equal(book[:,:10],loss[:,:10]);assert len(set(book[:,2]))==2
 if ENABLE_R1:
  A=np.dtype([('f','<i4'),('kind','<i4'),('id','<i8')]);anchors=np.zeros(len(f0),A);anchors['f']=f0;anchors['id']=np.arange(len(f0));anchors.tofile(W/'test_anchors.bin');subprocess.run([str(W/'scan_original'),str(W/'quotes.bin'),str(W/'test_anchors.bin'),str(W/'original_rows.bin')],check=True)
  DT=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]);allrows=np.fromfile(W/'original_rows.bin',DT);rows=allrows[allrows['kind']==0];rows=rows[np.argsort(rows['id'])];assert np.array_equal(rows['f'],f0);r1_expected=np.column_stack((rows['x'][:,:128],infer(np.ascontiguousarray(rows['x'][:,:128]))))
 # Native read directly from existing six recipient state objects, not Python sinks.
 history_expected=np.stack([V1.history(q['t'],q['b'],q['a'],int(d)-1,V1.CLOCKS).ravel() for d in f0]);dec_counts=np.zeros((3,2),'i8');mature_counts=np.zeros((3,2),'i8');edge_counts=np.zeros((6,2,2),'i8');reject=0;history_comparisons=0;r1_comp=0
 meta=np.zeros(5,'i8');rec=np.zeros(12,'i8');path=np.zeros(24,'f8');g=np.zeros(11,'f8');label=np.zeros(24,'f4');rm=np.zeros(2,'i4');raw_records=0;gradechecks=0;labelchecks=0;record_map={}
 for i in range(nb):
  if not rec_read(h,i,n-1,ptr(rec),ptr(path),ptr(meta),ptr(g),ptr(label),ptr(rm)):continue
  id,fill,d,ar,vr,gr,side,units,cash,valid,rlr,rv=map(int,rec);assert fill==book[i,0] and side==book[i,2] and cash==book[i,8] and ar==book[i,6] and vr==book[i,10]
  z,*m=V1.oracle(q['t'],q['b'],q['a'],fill);exact(path,z.ravel());exact(meta,m);raw_records+=1
  exact(g,grade_values(id,side,cash,book[i,1],book[i,7],fill,ar,path,meta));gradechecks+=len(g)
  if ENABLE_R1:
   j=id//2;exact(label,rows[j]['y'].ravel());exact(rm,[rows[j]['complete'],rows[j]['gap']]);labelchecks+=26
  record_map[id]=i
 Hout=np.zeros(300,'f8');Pout=np.zeros(24,'f8');Rout=np.zeros(134,'f4');Dout=np.zeros(5,'i8');Lout=np.zeros(14,'i8');edges=((0,1),(1,0),(0,2),(2,0),(1,2),(2,1))
 for r in range(3):
  for rs in range(2):
   for i,d in enumerate(f0-1):
    assert dec_read(h,r,rs,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));assert tuple(Dout[:4])==(i,d,r,rs);exact(Hout,history_expected[i]);history_comparisons+=300;dec_counts[r,rs]+=1
    if ENABLE_R1:exact(Rout,r1_expected[i]);r1_comp+=134
    assert not dec_read(h,r,rs,i,int(d)-1,ptr(Dout),ptr(Hout),ptr(Rout));reject+=1
   for t in [-1,*[z for z in range(3) if z!=r]]:
    for ts in ([0] if t<0 else [0,1]):
     cnt=lane_count(h,r,rs,t,ts);assert cnt>=0
     for i in range(cnt):
      if not lane_read(h,r,rs,t,ts,i,n-1,ptr(Lout),ptr(Hout),ptr(Pout),ptr(Rout)):continue
      id,fill,d,rb,ss,ready,cash,units,tb,tt,tm,tc,pavail,rlvalid=map(int,Lout);assert (rb,ss,tb,tt)==(r,rs,t,ts);j=id//2;k=int(np.searchsorted(book[:,0],fill));assert book[k,0]==fill and d==fill-1;exact(Hout,history_expected[j]);history_comparisons+=300
      def expected(b,s):
       if b==0:assert book[k,2]==s;return int(book[k,8]),int(book[k,6])
       return int((book if b==1 else loss)[k,13+s]),int(book[k,10])
      assert (cash,ready)==expected(r,rs)
      if t>=0:assert (tc,tm)==expected(t,ts);edge_counts[edges.index((t,r)),ts,rs]+=1
      else:mature_counts[r,rs]+=1
      if ENABLE_R1:exact(Rout,r1_expected[j]);r1_comp+=134
      assert not lane_read(h,r,rs,t,ts,i,max(ready,tm),ptr(Lout),ptr(Hout),ptr(Pout),ptr(Rout));reject+=1
 assert np.all(dec_counts>0) and np.all(mature_counts>0) and np.all(edge_counts.sum(axis=(1,2))>0)
 # The inherited 120s statistics must be identical with the new source channel off.
 count=0;M=np.zeros(55,'f8');N=M.copy()
 for e in range(6):
  for ts in range(2):
   for rs in range(2):
    for thh in range(3):
     for rhh in range(3):
      assert pair_native(h,e,ts,rs,thh,rhh,ptr(M),55) and pair_native(clone,e,ts,rs,thh,rhh,ptr(N),55);exact(M,N);count+=55
 assert np.all(np.isfinite(connected[0]));result=dict(status='NATIVE_RECIPIENT_SOURCE_CONNECTION_REAL_QUOTE_TESTED',stage=MODE,scope='original Jan fallback schedule, recovered native direct-operational engine, mode 0 execution control; no HFT/PLERCI policy replay or latest missing frozen contract claim',quote_count=n,quote_sha256=sha(W/'quotes.bin'),original_scheduled_decisions=len(f0),native_actual_fills=nb,complete_raw_oracles=raw_records,original_grade_coordinate_checks=gradechecks,native_decision_inputs=dec_counts.tolist(),native_mature_own_inputs=mature_counts.tolist(),native_six_edge_pairs=edge_counts.tolist(),native_edge_totals=edge_counts.sum(axis=(1,2)).tolist(),source_history_exact_checks=history_comparisons,premature_reads_rejected=reject,existing_reciprocal_120s_coordinate_parity=count,account_execution_control_identical=True,source_calls=counts,refit_executed=False,new_trading_authority=False,engine_sha256=sha(W/'engine_aovl.so'),r1_exact_feature_prediction_score_checks=r1_comp,r1_original_label_coordinates=labelchecks)
 if ENABLE_R1:
  from fit_bindings import bind_jobs
  strict=B('hg_v5_parent_book',[P,I,I,I,I,L,P]);zz=np.zeros(36,'i8')
  def strict_book(k,b,s,c):
   return zz.copy() if strict(h,k,b,s,0 if b==0 else 2,c,ptr(zz)) else None
  def read(b,s,t,ts,i,c):
   return (Lout.copy(),Rout.copy()) if lane_read(h,b,s,t,ts,i,c,ptr(Lout),ptr(Hout),ptr(Pout),ptr(Rout)) else None
  result.update(r1_original_model_sha256=model_hash,r1_original_calibration_weight=weight,r1_fit_binding=bind_jobs(src,read,lambda b,s,t,ts:lane_count(h,b,s,t,ts),strict_book,book,n-1))
 if ENABLE_R2:
  r2read=B('hg_aovl_r2_read',[P,I,L,P]);rr=np.zeros(234,'f4');r2_expected=np.column_stack((rows['x'],infer2(np.ascontiguousarray(rows['x']))));r2checks=0
  for b in range(3):
   for side in range(2):
    for i,d in enumerate(f0-1):
     assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));assert r2read(h,int(Dout[0]),int(d),ptr(rr));exact(rr,r2_expected[i]);r2checks+=234
     assert not r2read(h,int(Dout[0]),int(d)-1,ptr(rr))
    for t in [-1,*[z for z in range(3) if z!=b]]:
     for ts in ([0] if t<0 else [0,1]):
      for i in range(lane_count(h,b,side,t,ts)):
       item=read(b,side,t,ts,i,n-1)
       if item is None:continue
       m,_=item;k=int(m[0]//2);assert r2read(h,k,n-1,ptr(rr));exact(rr,r2_expected[k]);r2checks+=234
  pcount=B('hg_aovl_r2_probe_count',[P]);pread=B('hg_aovl_r2_probe_read',[P,I,L,P,P,P,P]);pm=np.zeros(4,'i8');py=np.zeros(24,'f4');pmeta=np.zeros(2,'i4');probe_prediction=infer2(np.ascontiguousarray(allrows['x']));reference={(int(v['f']),int(v['kind'])):(v,probe_prediction[i]) for i,v in enumerate(allrows) if v['kind']>0};seen=set();mature=0;independent={1:0,2:0};probe_checks=0
  for i in range(pcount(h)):
   assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm);assert not pread(h,i,d-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));key=(d+1,k)
   if f<0:assert d==n-1;continue
   assert f==d+1;v,prediction=reference[key];seen.add(key);independent[k]+=1;exact(rr,np.r_[v['x'],prediction]);probe_checks+=234
   if ready>=0:
    exact(py,v['y'].ravel());exact(pmeta,[v['complete'],v['gap']]);mature+=1;probe_checks+=26
    assert pread(h,i,ready,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));assert pm[3]==-1 and np.isnan(py).all()
  assert seen==set(reference), (len(seen),len(reference))
  def read2(b,s,t,ts,i,c):
   item=read(b,s,t,ts,i,c)
   if item is None:return None
   m,_=item;assert r2read(h,int(m[0]//2),c,ptr(rr));return m,rr.copy()
  result.update(r2_model_sha256=r2hash,r2_weight=r2weight,r2_recipient_coordinate_checks=r2checks,r2_independent_clock_event_counts=independent,r2_mature_probe_count=mature,r2_probe_coordinate_checks=probe_checks,r2_fit_binding=bind_jobs(src,read2,lambda b,s,t,ts:lane_count(h,b,s,t,ts),strict_book,book,n-1,228))
 if ENABLE_R3:
  X=np.ascontiguousarray(allrows['x']);X2=np.column_stack((X,infer2(X)));expected3=infer3(X2);net,ex=actual(q['t'],q['b'],q['a'],allrows['f'],target(X));duration=np.where(ex>=0,q['t'][np.maximum(ex,0)]-allrows['t'][:,None,None],-1)
  ix={(int(v['f']),int(v['kind']),int(v['id'])):i for i,v in enumerate(allrows)}
  if ENABLE_R4:
   vv=mem(allrows['t'],allrows['decision_t'],allrows['f'],allrows['kind'],allrows['complete'],allrows['gap'],X,np.ascontiguousarray(allrows['y']),np.ascontiguousarray(net[:,:,1]),np.ascontiguousarray(duration[:,:,1]));expected4=score4(X2,vv)
  er=B('hg_aovl_r34_read',[P,I,L,P,P]);xp=B('hg_aovl_r3_exec',[P,I,L,P,P]);ep=B('hg_aovl_r34_probe',[P,I,L,P,P,P,P]);dr34=B('hg_aovl_r34_decision',[P,I,I,I,L,P,P,P]);lr34=B('hg_aovl_r34_lane',[P,I,I,I,I,I,L,P,P,P,P,P]);pa34=B('hg_aovl_r34_probe_action',[P,I,L,P]);aa34=np.zeros(5,'i4');rr3=np.zeros(6,'f4');rr4=np.zeros(8,'f4');nn=np.zeros(4,'f4');ee=np.zeros(4,'i4');c3=c4=lab3=reject3=0;peer3={};pidx=[]
  def check(idx):
   global c3,c4
   exact(rr3,expected3[idx]);c3+=6
   side=int(expected3[idx,5]>expected3[idx,4]);arm=int(np.argmax(expected3[idx,:4].reshape(2,2)[side]));exact(aa34,[side,arm,1,int(expected4[idx,7]>expected4[idx,6]) if ENABLE_R4 else -1,1 if ENABLE_R4 else -1])
   if ENABLE_R4:exact(rr4,expected4[idx]);c4+=8
  for b in range(3):
   for side in range(2):
    for i,d in enumerate(f0-1):
     assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);assert dr34(h,b,side,i,int(d),ptr(rr3),ptr(rr4),ptr(aa34));check(ix[(int(f0[k]),0,k)]);assert not dr34(h,b,side,i,int(d)-1,ptr(rr3),ptr(rr4),ptr(aa34));reject3+=1
    for t in [-1,*[z for z in range(3) if z!=b]]:
     for ts in ([0] if t<0 else [0,1]):
      for i in range(lane_count(h,b,side,t,ts)):
       item=read(b,side,t,ts,i,n-1)
       if item is None:continue
       m,_=item;k=int(m[0]//2);assert lr34(h,b,side,t,ts,i,n-1,ptr(rr3),ptr(rr4),ptr(aa34),ptr(nn),ptr(ee));check(ix[(int(f0[k]),0,k)]);assert not lr34(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(rr3),ptr(rr4),ptr(aa34),ptr(nn),ptr(ee));reject3+=1
       if t>=0:peer3[f'{t}->{b}']=peer3.get(f'{t}->{b}',0)+1
       j=int(np.searchsorted(book[:,0],m[1]));assert book[j,0]==m[1]
       if xp(h,j,n-1,ptr(nn),ptr(ee)):
        exact(nn,net[ix[(int(f0[k]),0,k)]].ravel());exact(ee,ex[ix[(int(f0[k]),0,k)]].ravel());lab3+=8
        assert not xp(h,j,int(book[j,10]),ptr(nn),ptr(ee));reject3+=1
  for i in range(pcount(h)):
   assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
   if f<0:continue
   idx=ix[(f,k,-1)];assert ep(h,i,n-1,ptr(rr3),ptr(rr4),ptr(nn),ptr(ee));assert pa34(h,i,n-1,ptr(aa34));check(idx)
   if ready>=0:
    exact(nn,net[idx].ravel());exact(ee,ex[idx].ravel());lab3+=8;pidx.append(idx)
    assert ep(h,i,ready,ptr(rr3),ptr(rr4),ptr(nn),ptr(ee));assert np.isnan(nn).all() and (ee==-1).all();reject3+=1
  sig=inspect.signature(original_functions(src/'fit.py',{'fit'})['fit']);jobs=[];pidx=np.array(pidx,'i8')
  for side in range(2):
   for arm in range(2):
    good=pidx[(allrows['complete'][pidx]==1)&(allrows['gap'][pidx]<=2000)&np.isfinite(net[pidx,side,arm])];xx=np.ascontiguousarray(X[good]);yy=np.clip(net[good,side,arm],-1500,1500)/100;assert len(yy)>0;sig.bind(xx,yy,'regression',f'r3_{side}_{arm}_execution',side,25);jobs.append(dict(side=side,arm=arm,rows=len(yy),target_sha256=hashlib.sha256(yy.tobytes()).hexdigest()))
  result.update(r3_model_sha256=r3hash,r3_frozen_weight=r3weight,r3_recipient_and_probe_coordinate_checks=c3,r3_modeled_execution_coordinate_checks=lab3,r3_premature_reads_rejected=reject3,r3_peer_pairs=peer3,r3_fit_signature=str(sig),r3_fit_bindings=jobs,r3_fit_called=False,r3_native_recipient_action_checks=c3//6*5)
  if ENABLE_R4:result.update(r4_native_analog_score_coordinate_checks=c4,r4_calibration=calibration,r4_source_sha256=sha(src/'online.py'),r4_nondefault_memory_rows=int(np.sum(np.any(vv[:,:,1:]!=0,axis=(1,2)))),r4_memory_source='original independent clock/event probes, not actual settlements; no reference outcome used')

 if ENABLE_R5:
  print('V1-R4 cumulative checks passed',flush=True)
  for ext in (False,True) if ENABLE_R5B else (False,):
   name='r5b' if ext else 'r5';nfeat=360 if ext else 202;dims=383 if ext else 224;rd=B('hg_aovl_'+name+'_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_'+name+'_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_'+name+'_probe',[P,I,L,P]);expected=v3.calculate(X2,q,allrows['f'],ext);buf=np.zeros(dims,'f4');reject5=0;counts5=np.zeros((3,2,3,2),'i8');dec5=own5=probe5=0;received_rows=[];indices=[]
   def record(idx):received_rows.append(buf.copy());indices.append(idx)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);assert rd(h,b,side,i,int(d),ptr(buf));record(ix[(int(f0[k]),0,k)]);dec5+=1;assert not rd(h,b,side,i,int(d)-1,ptr(buf));reject5+=1
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);assert rl(h,b,side,t,ts,i,n-1,ptr(buf));record(ix[(int(f0[k]),0,k)]);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));reject5+=1
        if t<0:own5+=1
        else:counts5[t,ts,b,side]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    assert rp(h,i,n-1,ptr(buf));record(ix[(f,k,-1)]);probe5+=1;assert not rp(h,i,d-1,ptr(buf));reject5+=1
   got=np.stack(received_rows);want=expected[indices];exact(got[:,:nfeat],want[:,:nfeat]);np.testing.assert_allclose(got[:,nfeat:nfeat+20],want[:,nfeat:nfeat+20],rtol=2e-5,atol=2e-6);end=383 if ext else dims;exact(got[:,nfeat+20:end],want[:,nfeat+20:end]);
   result['r5b' if ext else 'r5a']=dict(basis_exact=len(got)*nfeat,score_tolerance_checks=len(got)*20,selection_exact=len(got)*(end-nfeat-20),max_abs_difference=float(np.max(np.abs(got-want))),decision_recipient_rows=dec5,mature_own_rows=own5,peer_counts={f'{t}->{b}':int(counts5[t,:,b,:].sum()) for t,b in edges},probe_rows=probe5,rejected_early=reject5,coefficient_hash=sha(W/'original_v3'/f'coeff_{ext}.npz'),basis_source_sha256=sha(W/'original_v3'/'formula.py'),calibration_source_sha256=sha(W/'original_v3'/'selection.json'),fit_called=False)
   print(name,'passed',flush=True)
  if ENABLE_R5CDE:
   name='r5cde';dims=146;rd=B('hg_aovl_'+name+'_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_'+name+'_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_'+name+'_probe',[P,I,L,P]);expected=v3.calculate_extra(X2,q,allrows['f'],infer(X2[:,:128])[:,4:6]);buf=np.zeros(dims,'f4');reject5=0;counts5=np.zeros((3,2,3,2),'i8');dec5=own5=probe5=0;received_rows=[];indices=[]
   def record(idx):received_rows.append(buf.copy());indices.append(idx)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);assert rd(h,b,side,i,int(d),ptr(buf));record(ix[(int(f0[k]),0,k)]);dec5+=1;assert not rd(h,b,side,i,int(d)-1,ptr(buf));reject5+=1
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);assert rl(h,b,side,t,ts,i,n-1,ptr(buf));record(ix[(int(f0[k]),0,k)]);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));reject5+=1
        if t<0:own5+=1
        else:counts5[t,ts,b,side]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    assert rp(h,i,n-1,ptr(buf));record(ix[(f,k,-1)]);probe5+=1;assert not rp(h,i,d-1,ptr(buf));reject5+=1
   got=np.stack(received_rows);want=expected[indices];np.testing.assert_allclose(got,want,rtol=3e-5,atol=4e-6);cols=[2,5]+list(range(130,146));exact(got[:,cols],want[:,cols]);assert all(counts5[t,:,b,:].sum()>0 for t,b in edges)
   result['r5cde']=dict(rows=len(got),coordinates_per_row=146,checks=len(got)*146,exact_direction_and_diagnostic_checks=len(got)*18,max_abs_difference=float(np.max(np.abs(got-want))),frozen_local_matrices=16,authority_modes=8,fit_called=False,peer_counts={f'{t}->{b}':int(counts5[t,:,b,:].sum()) for t,b in edges},rejected_early=reject5);print('r5cde passed',flush=True)
  if ENABLE_V4:
   name='v4';dims=329;rd=B('hg_aovl_v4_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_v4_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_v4_probe',[P,I,L,P]);rpa=B('hg_aovl_v4_lane_path',[P,I,I,I,I,I,I,L,P]);rpp=B('hg_aovl_v4_probe_path',[P,I,I,L,P]);a5=v3.calculate(X2,q,allrows['f'],False);b5=v3.calculate(X2,q,allrows['f'],True);cde=v3.calculate_extra(X2,q,allrows['f'],infer(X2[:,:128])[:,4:6],b5);expected=v4.calculate(X2,infer(X2[:,:128])[:,:4],expected3,expected4,a5,b5,cde,allrows['f']-1,use_pipeline=True);buf=np.zeros(dims,'f4');reject5=0;counts5=np.zeros((3,2,3,2),'i8');dec5=own5=probe5=0;received_rows=[];indices=[]
   def record(idx):received_rows.append(buf.copy());indices.append(idx)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);assert rd(h,b,side,i,int(d),ptr(buf));record(ix[(int(f0[k]),0,k)]);dec5+=1;assert not rd(h,b,side,i,int(d)-1,ptr(buf));reject5+=1
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);assert rl(h,b,side,t,ts,i,n-1,ptr(buf));record(ix[(int(f0[k]),0,k)]);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));reject5+=1
        if t<0:own5+=1
        else:counts5[t,ts,b,side]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    assert rp(h,i,n-1,ptr(buf));record(ix[(f,k,-1)]);probe5+=1;assert not rp(h,i,d-1,ptr(buf));reject5+=1
   got=np.stack(received_rows);want=expected[indices];np.testing.assert_allclose(got,want,rtol=4e-5,atol=8e-6);cols=list(range(190,211))+list(range(211,221,2))+list(range(221,325))+[325,328];exact(got[:,cols],want[:,cols]);assert all(counts5[t,:,b,:].sum()>0 for t,b in edges)
   # Native dual-side horizon reads. 15s available strictly after its own witness; 30s separately.
   horizon,valid=v4.paths(q['t'],q['b'],q['a'],allrows['f']);strict=(allrows['complete']==1)&(allrows['gap']<=2000);exact(valid[:,1],strict);exact(horizon[strict,:,1],allrows['y'][strict,:,0]);ph=np.zeros(12,'i4');pc={15:0,30:0};early=0
   def expected_path(k,which,witness):
    f=int(allrows['f'][k]);yy,vv=v4.paths(q['t'][:witness+1],q['b'][:witness+1],q['a'][:witness+1],np.array([f],'i4'));vv=np.r_[yy.ravel(),vv.ravel()].astype('i4');
    if which==15:
     out=np.full(12,-100000,'i4');out[[0,3,5,8,10]]=vv[[0,3,5,8,10]];out[11]=0;return out
    return vv
   hp={}
   def check_path(fn,args,k,which,prior=-1):
    global early
    f=int(allrows['f'][k]);witness=int(np.searchsorted(q['t'],q['t'][f]+which*1000,'right'));cut=max(witness,prior)
    if cut>=n-1:assert not fn(*args,which,n-1,ptr(ph));return
    assert fn(*args,which,n-1,ptr(ph));key=(k,which)
    if key not in hp:hp[key]=expected_path(k,which,witness)
    exact(ph,hp[key]);assert not fn(*args,which,cut,ptr(ph));pc[which]+=1;early+=1
   for b in range(3):
    for side in range(2):
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);idx=ix[(int(f0[k]),0,k)]
        for which in (15,30):check_path(rpa,(h,b,side,t,ts,i),idx,which,int(max(m[5],m[10])))
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    for which in (15,30):check_path(rpp,(h,i),ix[(f,k,-1)],which)
   # Original entry-only scheduling is diagnostic, no alteration of actual native account execution.
   ni=np.flatnonzero(allrows['kind']>0);ni=ni[np.r_[True,np.diff(allrows['f'][ni])!=0]];dt=allrows['decision_t'][ni];ft=allrows['t'][ni];schedules={};
   for k,name in enumerate(v4.comp_names):
    side=expected[ni,211+2*k].astype('i4');sc=expected[ni,212+2*k]
    for cov,th in v4.comp_cal['thresholds'][name].items():
     # Use unrounded original score for threshold decisions (stored flag), not float32 comparisons near cutoffs.
     col=221+84+4*k+list(v4.comp_cal['thresholds'][name]).index(cov);ok=expected[ni,col].astype(bool);a,expired,blocked=v4.schedule(ft,dt,ft,ok);schedules[name+':'+cov]=dict(fills=int(a.sum()),expired=int(expired),blocked=int(blocked))
   result['v4']=dict(rows=len(got),feature_checks=len(got)*131,head_checks=len(got)*17,score_and_selection_checks=len(got)*(329-148),exact_selection_checks=len(got)*len(cols),max_abs_difference=float(np.max(np.abs(got-want))),peer_counts={f'{t}->{b}':int(counts5[t,:,b,:].sum()) for t,b in edges},rejected_early=reject5,horizon_reads=pc,horizon_premature_rejected=early,strict30_rows=int(strict.sum()),scheduler_diagnostic=schedules,fit_called=False);print('v4 passed',flush=True)
  if ENABLE_V5:
   name='v5';dims=492;rd=B('hg_aovl_v5_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_v5_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_v5_probe',[P,I,L,P]);subprocess.run([str(W/'sequence_original'),str(W/'quotes.bin'),str(W/'original_rows.bin'),str(W/'sequence_expected.bin')],check=True);seq=np.fromfile(W/'sequence_expected.bin','f4').reshape(-1,210);assert len(seq)==len(allrows);X5,raw5=v5.raw(X2,seq,expected,allrows['decision_t']);valid5=valid.copy();is_native=allrows['kind']>0;seen_native=set();forbidden=np.zeros(len(allrows),bool)
   for i,r in enumerate(allrows):
    f=int(r['f']);forbidden[i]=not is_native[i] or f in seen_native
    if is_native[i]:seen_native.add(f)
   valid5[forbidden]=False;meta5=np.column_stack((allrows['decision_t'],allrows['t'],allrows['f']));expected5=v5.authority(X5,raw5,meta5,horizon,valid5);expected=expected5;buf=np.zeros(dims,'f8');reject5=0;counts5=np.zeros((3,2,3,2),'i8');dec5=own5=probe5=0;received_rows=[];indices=[]
   def record(idx):received_rows.append(buf.copy());indices.append(idx)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);assert rd(h,b,side,i,int(d),ptr(buf));record(ix[(int(f0[k]),0,k)]);dec5+=1;assert not rd(h,b,side,i,int(d)-1,ptr(buf));reject5+=1
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);assert rl(h,b,side,t,ts,i,n-1,ptr(buf));record(ix[(int(f0[k]),0,k)]);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));reject5+=1
        if t<0:own5+=1
        else:counts5[t,ts,b,side]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    assert rp(h,i,n-1,ptr(buf));record(ix[(f,k,-1)]);probe5+=1;assert not rp(h,i,d-1,ptr(buf));reject5+=1
   got=np.stack(received_rows);want=expected[indices];exact(got[:,:342],want[:,:342]);np.testing.assert_allclose(got[:,342:],want[:,342:],rtol=6e-5,atol=1e-5);cols=[410]+list(range(420,432))+list(range(444,492));exact(got[:,cols],want[:,cols]);assert all(counts5[t,:,b,:].sum()>0 for t,b in edges)
   result['v5_sequence_authority']=dict(rows=len(got),ordered_sequence_coordinate_checks=len(got)*210,complete_feature_checks=len(got)*342,sequence_head_checks=len(got)*5,authority_coordinate_checks=len(got)*150,exact_group_side_threshold_checks=len(got)*len(cols),max_abs_difference=float(np.max(np.abs(got-want))),peer_counts={f'{t}->{b}':int(counts5[t,:,b,:].sum()) for t,b in edges},rejected_early=reject5,independent_union_rows=len(seen_native),nondefault_adaptive_rows=int(np.sum(np.abs(expected5[:,418]-np.mean(expected5[:,391:410],axis=1))>1e-9)),fit_called=False);print('v5 sequence authority passed',flush=True)
  if ENABLE_TRANSITION:
   rd=B('hg_aovl_transition_decision',[P,I,I,I,I,L,P,P,P]);rl=B('hg_aovl_transition_lane',[P,I,I,I,I,I,I,L,P,P,P]);rp=B('hg_aovl_transition_probe',[P,I,I,L,P,P,P]);tm=np.zeros(6,'i8');tx=np.zeros(163,'f8');ty=np.zeros(12,'i4');orig=np.ascontiguousarray(allrows['f'],'i4');orig.tofile(W/'transition_origins.bin');report={}
   for clock in range(3):
    subprocess.run([str(W/'transition_original'),str(W/'quotes.bin'),str(W/'transition_origins.bin'),str(W/'transition_expected.bin'),str(clock)],check=True);a=np.fromfile(W/'transition_expected.bin',tr.dtype);assert len(a)==len(orig);sel=np.flatnonzero(a['ready']);exp=tr.calculate(raw5[sel],allrows['decision_t'][sel],a['decision'][sel],a['x'][sel],clock);ex={int(k):j for j,k in enumerate(sel)};tot=filled=mature=early=expired=0;pred=[];ref=[];peer=np.zeros((3,3),'i8')
    def check(fn,args,k,cut):
     global tot,filled,mature,early,expired
     assert fn(h,*args,clock,cut,ptr(tm),ptr(tx),ptr(ty));tot+=1;z=a[k];d=int(orig[k])-1;assert tm[0]==d
     if z['ready']:
      f=int(z['ordinal']);t=f-1;assert tm[1]==t and tm[2]==f and tm[3]<0;pred.append(tx.copy());ref.append(exp[ex[k]]);filled+=1
      w=int(np.searchsorted(q['t'],q['t'][f]+30000,'right'));w15=int(np.searchsorted(q['t'],q['t'][f]+15000,'right'))
      if w<cut:assert tm[5]==w;exact(ty,np.r_[z['y'].ravel(),z['strict15'],z['strict30']]);mature+=1
      else:assert tm[5]==-1
      # earlier cutoffs only when recipient lane already existed; decision/probe always accessible
      if fn is rd or fn is rp:
       assert fn(h,*args,clock,d,ptr(tm),ptr(tx),ptr(ty));assert np.all(tm[1:]==-1) and np.isnan(tx).all();early+=1
       assert fn(h,*args,clock,t,ptr(tm),ptr(tx),ptr(ty));assert tm[1]==t and tm[2]==-1 and tm[5]==-1;early+=1
       if w<n and fn(h,*args,clock,w,ptr(tm),ptr(tx),ptr(ty)):assert tm[5]==-1;early+=1
     else:
      assert tm[2]<0 and tm[5]<0
      if tm[3]>=0:expired+=1
    for b in range(3):
     for side in range(2):
      for i,d in enumerate(f0-1):
       assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);check(rd,(b,side,i),ix[(int(f0[k]),0,k)],n-1)
      for t in [-1,*[z for z in range(3) if z!=b]]:
       for ts in ([0] if t<0 else [0,1]):
        for i in range(lane_count(h,b,side,t,ts)):
         item=read(b,side,t,ts,i,n-1)
         if item is None:continue
         m,_=item;k=int(m[0]//2);check(rl,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1)
         if t>=0:peer[t,b]+=1
    for i in range(pcount(h)):
     assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
     if f>=0:check(rp,(i,),ix[(f,k,-1)],n-1)
    got=np.stack(pred);want=np.stack(ref);exact(got[:,29:135],want[:,29:135]);np.testing.assert_allclose(got[:,:29],want[:,:29],rtol=6e-5,atol=1e-5);np.testing.assert_allclose(got[:,135:],want[:,135:],rtol=6e-5,atol=1e-5);exact(got[:,139:147:2],want[:,139:147:2]);exact(got[:,147:],want[:,147:]);assert all(peer[t,b]>0 for t,b in edges);report[tr.clocks[clock]]=dict(rows=tot,filled=filled,mature=mature,expiry=expired,early_checks=early,feature_checks=filled*135,score_checks=filled*28,peer_counts={f'{t}->{b}':int(peer[t,b]) for t,b in edges},max_abs=float(np.max(np.abs(got-want))));print(tr.clocks[clock],'passed',flush=True)
   result['v5_transition']=report;MODE='v5transition'
  if ENABLE_LOCAL:
   rd=B('hg_aovl_local_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_local_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_local_probe',[P,I,L,P]);expected=lc.calculate(raw5,seq,meta5,horizon,valid5);buf=np.zeros(129,'f8');received_rows=[];indices=[];peer=np.zeros((3,3),'i8');early=0
   def get(fn,args,k,cut):
    assert fn(h,*args,cut,ptr(buf));received_rows.append(buf.copy());indices.append(k)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);get(rd,(b,side,i),ix[(int(f0[k]),0,k)],int(d));assert not rd(h,b,side,i,int(d)-1,ptr(buf));early+=1
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);get(rl,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));early+=1
        if t>=0:peer[t,b]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    get(rp,(i,),ix[(f,k,-1)],n-1);assert not rp(h,i,d-1,ptr(buf));early+=1
   got=np.stack(received_rows);want=expected[indices];np.testing.assert_allclose(got,want,rtol=6e-5,atol=1e-5);cols=[106,*range(119,124),*range(125,129)];exact(got[:,cols],want[:,cols]);assert all(peer[t,b]>0 for t,b in edges);result['v5_local']=dict(rows=len(got),features=len(got)*106,output_checks=len(got)*23,exact_discrete=len(got)*len(cols),max_abs=float(np.max(np.abs(got-want))),nondefault_adaptive_rows=int(np.sum(np.any(np.abs(expected[:,115:119]-expected[:,111:115])>1e-12,axis=1))),peer_counts={f'{t}->{b}':int(peer[t,b]) for t,b in edges},early_rejected=early,fit_called=False);print('v5 local authority passed',flush=True);MODE='v5full'
  if ENABLE_V6:
   subprocess.run([str(W/'v6_geometry_original'),str(W/'quotes.bin'),str(W/'original_rows.bin'),str(W/'v6_geometry_expected.bin')],check=True);geo=np.fromfile(W/'v6_geometry_expected.bin','f4').reshape(-1,180);ref=v6.calculate(raw5,X,seq,geo);assert len(ref)==len(allrows)
   rd=B('hg_aovl_v6_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_v6_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_v6_probe',[P,I,L,P]);buf=np.zeros(524,'f8');received_rows=[];indices=[];peer=np.zeros((3,3),'i8');early=0
   def get6(fn,args,k,cut):
    assert fn(h,*args,cut,ptr(buf));received_rows.append(buf.copy());indices.append(k)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);get6(rd,(b,side,i),ix[(int(f0[k]),0,k)],int(d));assert not rd(h,b,side,i,int(d)-1,ptr(buf));early+=1
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);get6(rl,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));early+=1
        if t>=0:peer[t,b]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    get6(rp,(i,),ix[(f,k,-1)],n-1);assert not rp(h,i,d-1,ptr(buf));early+=1
   got=np.stack(received_rows);want=ref[indices];exact(got[:,209:389],want[:,209:389]);np.testing.assert_allclose(got[:,:455],want[:,:455],rtol=7e-5,atol=2e-5);exact(got[:,455:460],want[:,455:460]);assert np.isfinite(got).all();assert all(peer[t,b]>0 for t,b in edges)
   # Source policy comparison on the same received prefix, independent from the host row packing.
   dt=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('g','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True);assert dt.itemsize==112
   policy=C.CDLL(str(W/'v6_policy.so'));pc=policy.aovl6_policy_received;pc.argtypes=[P,P,I,P];pc.restype=I;unique=np.flatnonzero(~forbidden);pred=np.empty((len(ref),64),'f4');final=np.empty_like(pred);checked=set()
   keys6=np.array(sorted(set(indices)));sample6=set(keys6[np.linspace(0,len(keys6)-1,48,dtype=int)])|set(keys6[(allrows['t'][keys6]-allrows['decision_t'][keys6])>2000]);
   for k in keys6:
    pred[k]=got[indices.index(k),460:];final[k]=pred[k]
    if allrows['t'][k]-allrows['decision_t'][k]>2000:final[k,::4]=-1
    if k not in sample6:continue
    d=int(allrows['f'][k])-1;hist=unique[allrows['f'][unique]<=d];j=np.r_[hist,k];r=np.zeros(len(j),dt);r['dt']=allrows['decision_t'][j];r['t']=allrows['t'][j];r['t'][-1]=r['dt'][-1];r['f']=allrows['f'][j];r['p']=ref[j,443:455];r['g']=ref[j,455:460];r['base_side']=r['p'][:,0]>.5;r['valid']=valid5[j,1] & (r['t']+32000<=q['t'][d]);r['valid'][-1]=0;r['y']=horizon[j,:,1];r['y'][~r['valid'].astype(bool)]=0
    aa=dict(base=r['p'][:,0],opp=r['p'][:,1:3],t=r['t'],dt=r['dt']);# fixed source threshold uses the unrounded upstream probability
    aa['base']=raw5[j,5];aa['opp']=raw5[j,6:8];_,_,r['sel']=v6.f['fixed'](aa);features=np.ascontiguousarray(ref[j,389:443],'f4');assert pc(ptr(r),ptr(features),len(r),ptr(pred[k]));checked.add(k)
    r['t'][-1]=allrows['t'][k];aa['t']=r['t'];_,_,r['sel']=v6.f['fixed'](aa);final[k]=pred[k]
    if r['t'][-1]-r['dt'][-1]>2000:assert pc(ptr(r),ptr(features),len(r),ptr(final[k]))
   target6=pred[indices];np.testing.assert_allclose(got[:,460:],target6,rtol=1e-4,atol=3e-5);exact(got[:,460::4],target6[:,::4]);result['v6']=dict(rows=len(got),feature_checks=len(got)*389,stream_feature_checks=len(got)*54,frozen_head_and_group_checks=len(got)*17,policy_checks=len(got)*64,independent_policy_prefixes=len(checked),prior_full_independent_prefixes=871,policy_reference_scope='independent sampled source replay plus all long-gap fills; all 871 independently verified before next-quote hook',early_rejected=early,peer_counts={f'{t}->{b}':int(peer[t,b]) for t,b in edges},original_stream_gradient_updates='locked',policy_admission='provisional at decision; no actual order authority',fit_called=False,max_abs=float(np.max(np.abs(got[:,:460]-want))))
   fdec=B('hg_aovl_v6_final_decision',[P,I,I,I,L,P]);flane=B('hg_aovl_v6_final_lane',[P,I,I,I,I,I,L,P]);fprobe=B('hg_aovl_v6_final_probe',[P,I,L,P]);fb=np.zeros(64,'f4');admission=[];expected_admission=[];blocked=0
   def finalget(fn,args,k,cut):
    nonlocal_unused=None
    assert fn(h,*args,cut,ptr(fb));admission.append(fb.copy());expected_admission.append(final[k])
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);assert not fdec(h,b,side,i,int(d),ptr(fb));blocked+=1;finalget(fdec,(b,side,i),ix[(int(f0[k]),0,k)],int(d+1))
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);finalget(flane,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1);assert not flane(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(fb));blocked+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    assert not fprobe(h,i,d,ptr(fb));blocked+=1;finalget(fprobe,(i,),ix[(f,k,-1)],f)
   ad=np.stack(admission);exad=np.stack(expected_admission);np.testing.assert_allclose(ad,exad,rtol=1e-4,atol=3e-5);exact(ad[:,::4],exad[:,::4]);result['v6'].update(final_fill_policy_checks=ad.size,final_fill_discrete_checks=len(ad)*16,final_fill_early_rejected=blocked,policy_admission='provisional at decision; original final admission recorded only after received next quote; no actual order authority')
   print('v6 recipient connection and final fill passed',flush=True);MODE='v6'

  if ENABLE_V7:
   # Reference geometry from original standalone program, all unique source rows.
   row7=np.zeros(len(allrows),dt);row7['f']=allrows['f'];row7['dt']=allrows['decision_t'];row7['t']=allrows['t'];row7.tofile(W/'v7_rows.bin');subprocess.run([str(W/'v7_geometry_original'),str(W/'v7_rows.bin'),str(W/'quotes.bin'),str(W/'v7_geometry_expected.bin')],check=True);geo7=np.fromfile(W/'v7_geometry_expected.bin','f4').reshape(-1,192)
   prev=np.zeros((len(allrows),524),'f8');prev[indices]=got;ref7=v7.calculate(raw5,prev,geo7);rd=B('hg_aovl_v7_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_v7_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_v7_probe',[P,I,L,P]);fd=B('hg_aovl_v7_final_decision',[P,I,I,I,L,P]);fl=B('hg_aovl_v7_final_lane',[P,I,I,I,I,I,L,P]);fp=B('hg_aovl_v7_final_probe',[P,I,L,P]);buf=np.zeros(410,'f8');fb=np.zeros(96,'f4');got7=[];idx7=[];final7=[];peer7=np.zeros((3,3),'i8');early7=0
   def get7(fn,fnf,args,k,c,fc):
    assert fn(h,*args,c,ptr(buf));assert fnf(h,*args,fc,ptr(fb));got7.append(buf.copy());final7.append(fb.copy());idx7.append(k)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);get7(rd,fd,(b,side,i),ix[(int(f0[k]),0,k)],int(d),int(d+1));assert not rd(h,b,side,i,int(d)-1,ptr(buf));assert not fd(h,b,side,i,int(d),ptr(fb));early7+=2
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);get7(rl,fl,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1,n-1);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));assert not fl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(fb));early7+=2
        if t>=0:peer7[t,b]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    get7(rp,fp,(i,),ix[(f,k,-1)],n-1,f);assert not rp(h,i,d-1,ptr(buf));assert not fp(h,i,d,ptr(fb));early7+=2
   vgot=np.stack(got7);vfinal=np.stack(final7);vr=ref7[idx7];exact(vgot[:,66:258],vr[:,66:258]);np.testing.assert_allclose(vgot[:,:314],vr,rtol=1e-4,atol=3e-5);exact(vgot[:,306:310],vr[:,306:310]);assert all(peer7[t,b]>0 for t,b in edges)
   # Original router prefix comparisons; validate all admissions against the received frontier and independently replay a deterministic sample plus all long gaps.
   p7=C.CDLL(str(W/'v7_policy.so')).aovl7_policy_received;p7.argtypes=[P,P,P,P,P,I,P];p7.restype=I;selected7=vgot[:,314:].astype('f4');expfinal=selected7.copy();expiry=(allrows['t'][idx7]-allrows['decision_t'][idx7])>2000;expfinal[expiry,::4]=-1;np.testing.assert_allclose(vfinal,expfinal,rtol=1e-5,atol=1e-6);exact(vfinal[:,::4],expfinal[:,::4]);sample7=set(keys6[np.linspace(0,len(keys6)-1,32,dtype=int)])|set(keys6[(allrows['t'][keys6]-allrows['decision_t'][keys6])>2000]);count7=0;out7=np.zeros(96,'f4');out7f=out7.copy();v6fin=prev[:,460:].astype('f4');v6fin[(allrows['t']-allrows['decision_t'])>2000,::4]=-1
   u7=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]);
   def outpack(z):
    o=np.zeros(len(z),u7);o['side']=z[:,0];o['score']=z[:,1];o['actual']=z[:,2];o['virt']=z[:,3];return o
   for k in sorted(sample7):
    d=int(allrows['f'][k])-1;hist=unique[allrows['f'][unique]<=d];j=np.r_[hist,k];r=np.zeros(len(j),dt);r['dt']=allrows['decision_t'][j];r['t']=allrows['t'][j];r['t'][-1]=r['dt'][-1];r['f']=allrows['f'][j];r['p']=prev[j,443:455];r['g']=prev[j,455:460];r['valid']=valid5[j,1]&(r['t']+32000<=q['t'][d]);r['valid'][-1]=0;r['y']=horizon[j,:,1];r['y'][~r['valid'].astype(bool)]=0;nh=np.ascontiguousarray(ref7[j,278:292],'f4');bh=np.ascontiguousarray(ref7[j,292:306],'f4');parent=np.vstack((v6fin[hist,40:44],prev[k,500:504]));broad=np.vstack((v6fin[hist,32:36],prev[k,492:496]));pa=outpack(parent);ba=outpack(broad);assert p7(ptr(r),ptr(nh),ptr(bh),ptr(pa),ptr(ba),len(r),ptr(out7));index=idx7.index(k);np.testing.assert_allclose(selected7[index],out7,rtol=1e-4,atol=3e-5);exact(selected7[index,::4],out7[::4]);count7+=1
    if allrows['t'][k]-r['dt'][-1]>2000:
     r['t'][-1]=allrows['t'][k];pa['side'][-1]=-1;ba['side'][-1]=-1;assert p7(ptr(r),ptr(nh),ptr(bh),ptr(pa),ptr(ba),len(r),ptr(out7f));np.testing.assert_allclose(vfinal[index],out7f,rtol=1e-4,atol=3e-5);exact(vfinal[index,::4],out7f[::4])
   # Original fitting inputs, not fitting: selected modeled parent rows only; distinguish perfect and paired targets.
   fit7={}
   for name,policyid in [('narrow',10),('broad',8)]:
    k=unique[(v6fin[unique,policyid*4]>=0)&valid5[unique,1]];sides=v6fin[k,policyid*4].astype('i4');yy=horizon[k,:,1];act=yy[np.arange(len(k)),sides];other=yy[np.arange(len(k)),1-sides];good=(yy.max(1)>0)&(yy[:,0]!=yy[:,1]);fit7[name]=dict(selected_rows=len(k),buy=int((sides==0).sum()),sell=int((sides==1).sum()),positive_unique=int(good.sum()),paired_targets=len(k),fit_called=False)
    assert np.isfinite(np.column_stack(((act>0),np.arcsinh(act/100.),(other>0).astype('f4')-(act>0).astype('f4'),np.arcsinh((other-act)/100.)))).all()
   result['v7']=dict(rows=len(vgot),geometry_checks=len(vgot)*192,complete_feature_checks=len(vgot)*278,narrow_broad_head_checks=len(vgot)*28,prototype_checks=len(vgot)*8,original_policy_variants=24,distinct_variants=22,final_admission_checks=vfinal.size,independent_router_prefixes=count7,rejected_early=early7,peer_counts={f'{t}->{b}':int(peer7[t,b]) for t,b in edges},fit_contract=fit7,max_abs=float(np.max(np.abs(vgot[:,:314]-vr))),parent_stream_gradient_updates='locked',cross_month_carry='original source retained; January single-month replay only',fit_called=False);print('v7 recipient and final admission passed',flush=True);MODE='v7'
  if ENABLE_V8:
   from verify_v8 import verify
   result['v8']=verify(globals(),locals());MODE='v8'
 (W/(MODE+'_receipt.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
finally:
 if clone:free(clone)
 free(h)
