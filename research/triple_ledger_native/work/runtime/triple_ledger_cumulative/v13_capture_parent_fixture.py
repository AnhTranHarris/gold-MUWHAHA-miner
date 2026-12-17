"""V12 chronological month fixtures on repeated recorded January input shapes, not later-month performance.
Native bridge receives only the current quote and the frozen V11 parent policy proposals.
Batch reference uses the original source functions and archived frozen heads. No fit.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ctypes as C,traceback,json,calendar,datetime
from pathlib import Path
import numpy as np
from v12_source import OriginalV12,WIDTH,NAMES
from v11_event_source import OriginalEvents
from v10_source import OriginalV10
W=Path(__file__).resolve().parent
v=OriginalV12();ref=OriginalV12();ev=OriginalEvents(W/'original_v11');v10=OriginalV10(W/'original_v10');cap=np.load(W/'v11_fixture_capture.npz');old=np.load(W/'v10_fixture_capture.npz');f=np.load(W/'v12_fixture_capture.npz');r=f['r'];e=f['e'];dc=f['dc'];x=f['features'];g=f['group'];label=f['label'];Y=label[:,1:3];V=label[:,0];N=len(g);assert len(r)+len(e)==N;d=np.r_[r['f'],e['f']].astype('i4')-1;dt0=np.r_[r['dt'],e['dt']];t0=np.r_[r['t'],e['t']];order=np.argsort(d,kind='stable');assert len(np.unique(d))==N
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);q0=np.fromfile(W/'quotes.bin',Q);n=len(q0);q=np.tile(q0,9);startmonth=int(datetime.datetime.fromtimestamp(int(q0['t'][0])/1000,datetime.timezone.utc).month);assert startmonth==1
first=lambda m:calendar.timegm((2026,m,1,0,0,0))*1000
for m in range(1,10):q['t'][(m-1)*n:m*n]+=first(m)-first(1)
P=C.c_void_p;I=C.c_int;L=C.c_int64;ptr=lambda a:a.ctypes.data
arr=lambda p,d,n:np.frombuffer((C.c_char*(np.dtype(d).itemsize*n)).from_address(p),d,count=n)
SC=C.CFUNCTYPE(I,I,I,P,P,P);PO=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P);TE=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P,P,P);errors=[]
@SC
def scb(m,g0,dc0,x0,o):
 try:arr(o,'f8',WIDTH)[:]=v.static(m,[g0],arr(dc0,'f4',160),arr(x0,'f4',60))[0];return 1
 except BaseException:errors.append(traceback.format_exc());return 0
@PO
def pcb(m,g0,dt,t,d0,fill,z,p,o):
 try:arr(o,'i4',28)[:]=v.policy(m,g0,dt,t,d0,fill,arr(z,'f8',WIDTH),arr(p,'i4',14));return 1
 except BaseException:errors.append(traceback.format_exc());return 0
@TE
def tcb(m,g0,dt,t,d0,teacher,z,p,o,y,out):
 try:arr(out,'f8',46)[:]=v.teach(m,g0,dt,t,d0,teacher,arr(z,'f8',WIDTH),arr(p,'i4',14),arr(o,'i4',28),arr(y,'i4',15));return 1
 except BaseException:errors.append(traceback.format_exc());return 0
lib=C.CDLL(str(W/'v12_fixture_native.so'))
def B(name,args,ret=I):z=getattr(lib,name);z.argtypes=args;z.restype=ret;return z
h=B('v12_fixture_new',[SC,PO,TE],P)(scb,pcb,tcb);assert h
run=B('v12_fixture_run',[P,P,I,I,I,P,P,P,P]);read=B('v12_fixture_read',[P,I,I,P,P,P,P]);targets=B('v12_fixture_targets',[P,I,I,P]);free=B('v12_fixture_free',[P],None)
pp=cap['parent'];parent=np.column_stack((pp[:,0:2],pp[:,5:7]));ng=f['features'][:len(r)];eg=f['features'][len(r):];hist=[[],[]];prev_path=[None,None];prev_meta=[None,None];rec=[];static_count=route_count=label_count=target_count=early=0;flip_total=np.zeros((2,14),'i8');missing=0;strict=np.flatnonzero(V>0)
try:
 for m in range(1,10):
  shift=first(m)-first(1);off=(m-1)*n;dt=dt0+shift;t=t0+shift;ordinal=d+off;parents=[]
  if m==1:
   for mode in range(2):parents.extend([np.r_[pp[:,5*mode+4].astype('i1'),np.full(len(e),-1,'i1')]]*7)
  else:
   A=v10.static(m,r,parent,old['X'],old['V9'],old['geo']);es=ev.static(m,e['reason'],eg)
   for mode in range(2):
    b=np.where(parent[:,2*mode]>=0,parent[:,2*mode],parent[:,2*mode+1]>0).astype('i1');sc=A[:,98+563*mode+494:98+563*mode+496];nth=ev.nth[mode,m];u=es[:,71+30*mode+10:71+30*mode+16];th=ev.th[mode,m]
    for k in range(7):
     if k<5:ni,ei=ev.route(r,e,b,sc,nth,u[:,2] if k==3 else u[:,0],u[:,3] if k==3 else u[:,1],[th[k]]*3,k!=0)
     else:ni,ei=ev.route(r,e,b,sc,nth,u[:,4],u[:,5],th[5+3*(k-5):8+3*(k-5)],pen=0. if k==5 else th[11])
     parents.append(np.r_[ni,ei])
  P0=np.ascontiguousarray(np.column_stack(parents),'i4');P0[t-dt>2000]=-1
  expected=ref.static(m,g,dc,x);expected_out=[];end=max(dt)
  # independent source batch reference: the same original functions run on the full matched fixture.
  for mode in range(2):
   base=P0[:,5 if mode==0 else 8].astype('i1');idx=np.flatnonzero(base>=0);S=base[idx];G=g[idx];peer=P0[:,7*mode+np.array([0,1,4,5,6])].astype('i1');sc=expected[:,542+34*mode+28:542+34*mode+32].astype('f4');prob=expected[:,542+34*mode+32:542+34*mode+34].astype('f4');ps=expected[:,-3:].astype('f4');O=np.tile(base[:,None],(1,14))
   if m>=2:O[:,13]=np.where(base>=0,sc[:,0]>0,-1)
   if m>=3:
    for k,name in enumerate(NAMES[1:6],1):O[:,k]=ref.r['apply'](base,sc,g,ref.cal[mode,m][name])
    O[:,6]=ref.r['adaptive'](base,sc,g,ref.cal[mode,m]['R61_competing'],prob,Y,V,dt,t,ordinal+1,[])
    for k,name in enumerate(NAMES[7:10],7):O[:,k]=ref.r['apply'](base,ps,g,ref.pcal[mode,m][name])
    O[:,10]=ref.p['choose_peer'](prev_path[mode],g,base,peer,ps)[0]
   ss,vol=ref.c['ctx_features'](x,g,dt);fl=O[idx,1:11]!=S[:,None];Z=ref.c['basis_meta'](G,ss[idx],vol[idx],fl)
   if m>=2:
    k,_=ref.c['hierarchical'](hist[mode],G,S,ss[idx],vol[idx],fl);O[idx[k],11]=1-S[k]
    out=np.zeros((len(idx),2),'f4')
    for a in (0,1):j=S==a;out[j]=Z[j]@ref.meta[mode,m][a]
    pred=(.7*out[:,0]+.3*out[:,1]).astype('f4')
    if m>=3:
     py,pv,pg,pb,pp0=prev_meta[mode]
     for k in range(4):
      for a in (0,1):
       j=(pg==k)&(pb==a)&(pv>0);p0=pp0[j];u=py[j,a];b=py[j,1-a];dw=(b>0).astype(int)-(u>0);dcash=b-u;best=(0,0);th=np.inf
       if len(p0)>=100:
        for th0 in np.unique(np.r_[0,np.quantile(p0,[.5,.7,.85,.95,.99])]):
         z=p0>max(0,th0);wn=int(dw[z].sum());ca=int(dcash[z].sum(dtype='i8'))
         if z.sum()>=25 and wn>=0 and ca>=0 and (wn,ca)>best:best=(wn,ca);th=max(0,th0)
       j=(G==k)&(S==a)&(pred>th)&fl.any(1);O[idx[j],12]=1-S[j]
    j=t[idx]+32000<end;prev_meta[mode]=(Y[idx[j]],V[idx[j]],G[j],S[j],pred[j]);prev_path[mode]=(Y[idx[j]],V[idx[j]],G[j],S[j],ps[idx[j]],peer[idx[j]])
   j=t[idx]+32000<end;hist[mode].append((Y[idx[j]],V[idx[j]],G[j],S[j],ss[idx[j]],vol[idx[j]],fl[j],Z[j]));hist[mode]=hist[mode][-3:]
   expected_out.append(O);flip_total[mode]+=((O!=base[:,None])&(base[:,None]>=0)).sum(0)
  outref=np.column_stack(expected_out);dd=np.ascontiguousarray(ordinal[order],'i4');gg=np.ascontiguousarray(g[order],'i4');xx=np.ascontiguousarray(x[order],'f4');pa=np.ascontiguousarray(P0[order],'i4');assert run(h,ptr(q),off,off+n,N,ptr(dd),ptr(gg),ptr(xx),ptr(pa)),errors[-1:] or 'native fixture'
  z=np.empty(WIDTH,'f8');mo=np.empty(5,'i8');o=np.empty(28,'i4');y=np.empty(15,'i4');tg=np.empty(46,'f8');cut=off+n-1;teachers=np.searchsorted(q['t'],t+32000,'left');month_out=np.empty_like(outref)
  for i in range(N):
   assert read(h,int(ordinal[i]),cut,ptr(mo),ptr(z),ptr(o),ptr(y));np.testing.assert_allclose(z,expected[i],rtol=1e-4,atol=2e-5);static_count+=WIDTH;np.testing.assert_array_equal(o,outref[i]);route_count+=28;month_out[i]=o;missing+=int(np.sum(o==-3))
   if teachers[i]<cut:np.testing.assert_array_equal(y,label[i]);label_count+=15;assert targets(h,int(ordinal[i]),cut,ptr(tg));np.testing.assert_allclose(tg,ref.targets(P0[i],label[i]),rtol=0,atol=0,equal_nan=True);target_count+=46
   else:assert mo[2]==-1;assert not targets(h,int(ordinal[i]),cut,ptr(tg))
   # Test cutoff strictly prior to teacher on a spread of source candidates.
   if i%41==0:
    assert not read(h,int(ordinal[i]),int(ordinal[i]-1),ptr(mo),ptr(z),ptr(o),ptr(y));assert read(h,int(ordinal[i]),int(ordinal[i]),ptr(mo),ptr(z),ptr(o),ptr(y));assert np.all(o==-2) and np.all(y==-100000);early+=3
    if teachers[i]<cut:assert not targets(h,int(ordinal[i]),int(teachers[i]),ptr(tg));early+=1
  np.savez_compressed(W/f'v13_parent_fixture_{m}.npz',d=d,pop=np.r_[np.zeros(len(r),'i4'),np.ones(len(e),'i4')],p=month_out[:,[8,19]])
  rec.append(dict(month=m,static_coordinates=N*WIDTH,admission_coordinates=N*28,admitted=[int((P0[:,5]>=0).sum()),int((P0[:,8]>=0).sum())],policy_flips=[((outref[:,14*j:14*j+14]!=P0[:,[5,8][j],None])&(P0[:,[5,8][j],None]>=0)).sum(0).tolist() for j in range(2)],history_scope='same Jan quote shapes replayed with chronological shifted fixture timestamps, original frozen month coefficients'))
  print('V12 native frozen fixture month',m,'passed',flush=True)
finally:free(h)
receipt=dict(status='PASS',static_coordinates=static_count,final_coordinates=route_count,matured_label_coordinates=label_count,target_coordinates=target_count,early_rejections=early,missing_policy_outputs=missing,policy_names=list(NAMES),flip_counts=flip_total.tolist(),months=rec,fit_called=False,scope='Native V12 bridge over 9 chronological fixtures: January recorded price shapes reused with calendar-shifted timestamps and original frozen monthly models/parent routers. R66/R67/R68 original prior calculations use fixture-received histories; not reconstruction of original full historical priors or later-month market results.')
(W/'v13_parent_fixture_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k!='months'},indent=2))
