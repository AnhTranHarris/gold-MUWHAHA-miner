"""V10 native recipient checks, full actual January quote replay."""
import numpy as np,subprocess
from v9_source import ROW
def verify(g,l):
 globals().update(g);globals().update(l)
 rows=row7.copy();rows['valid']=valid[:,1];rows['y']=horizon[:,:,1];rows.tofile(W/'v10_rows.bin');subprocess.run([str(W/'v10_scan_original'),str(W/'v10_rows.bin'),str(W/'quotes.bin'),str(W/'v10_expected')],check=True);subprocess.run([str(W/'v10_cont_original'),str(W/'v10_rows.bin'),str(W/'quotes.bin'),str(W/'v10_cont_expected')],check=True)
 geo=np.column_stack((np.fromfile(W/'v10_expected.feat','f4').reshape(-1,60),np.fromfile(W/'v10_cont_expected','f4').reshape(-1,34)));path=np.fromfile(W/'v10_expected.label','i4').reshape(-1,2,6)
 got=[];p8=[];p9=[];indices=[];fin=[];peers=np.zeros((3,3),'i8');npath=early=unready=0
 types={'decision':[P,I,I,I,L,P],'lane':[P,I,I,I,I,I,L,P],'probe':[P,I,L,P]};buf=np.zeros(1258,'f8');fb=np.zeros(34,'i4');y=np.zeros(12,'i4');m=np.zeros(1,'i8');v8buf=np.zeros(520,'f8');v9buf=np.zeros(1020,'f8')
 def collect(args,k,kind,c,fc):
  nonlocal npath,early,unready
  T=types[kind];rd=B('hg_aovl_v10_'+kind,T);rf=B('hg_aovl_v10_final_'+kind,T);rp=B('hg_aovl_v10_path_'+kind,T+[P]);r8=B('hg_aovl_v8_'+kind,T)
  assert rd(h,*args,c,ptr(buf));assert rf(h,*args,fc,ptr(fb));assert r8(h,*args,c,ptr(v8buf));assert B('hg_aovl_v9_'+kind,T)(h,*args,c,ptr(v9buf));assert rp(h,*args,n-1,ptr(m),ptr(y));f=int(allrows['f'][k]);d=f-1;w=int(np.searchsorted(q['t'],q['t'][f]+30000,'right'));assert m[0]==(w if w<n else -1),(k,m,w)
  if w<n:exact(y,path[k].ravel());npath+=1
  else:assert (y==-100000).all();unready+=1
  got.append(buf.copy());fin.append(fb.copy());p8.append(v8buf.copy());p9.append(v9buf.copy());indices.append(k)
  if kind!='lane':
   assert not rd(h,*args,d-1,ptr(buf));assert not rf(h,*args,d,ptr(fb));assert rp(h,*args,min(n-1,w-1),ptr(m),ptr(y));assert m[0]==-1 and (y==-100000).all();early+=3
 for b in range(3):
  for side in range(2):
   for i,d in enumerate(f0-1):
    assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);collect((b,side,i),ix[(int(f0[k]),0,k)],'decision',int(d),int(d+1))
   for t in [-1,*[j for j in range(3) if j!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for i in range(lane_count(h,b,side,t,ts)):
      item=read(b,side,t,ts,i,n-1)
      if item is None:continue
      m0,_=item;k=int(m0[0]//2);collect((b,side,t,ts,i),ix[(int(f0[k]),0,k)],'lane',n-1,n-1)
      cutoff=int(max(m0[5],m0[10]));assert not B('hg_aovl_v10_lane',types['lane'])(h,b,side,t,ts,i,cutoff,ptr(buf));assert not B('hg_aovl_v10_final_lane',types['lane'])(h,b,side,t,ts,i,cutoff,ptr(fb));early+=2
      if t>=0:peers[t,b]+=1
 for i in range(pcount(h)):
  assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
  if f>=0:collect((i,),ix[(f,k,-1)],'probe',n-1,f)
 print("V10 collected all recipients",len(got),flush=True)
 A=np.stack(got);F=np.stack(fin);X=np.stack(p8);W9=np.stack(p9);ix10=np.array(indices);assert all(peers[t,b]>0 for t,b in edges);exact(A[:,:94],geo[ix10]);vb=np.zeros((len(allrows),410),'f8');vb[idx7]=vgot;vf=np.zeros((len(allrows),96),'f4');vf[idx7]=vfinal
 den=np.zeros((len(allrows),4),'f4');par=vb[:,[326,327,374,375]].astype('f4');r=np.zeros(len(allrows),ROW);r['dt']=allrows['decision_t'];r['t']=allrows['t'];r['f']=allrows['f'];r['p']=prev[:,443:455];r['group']=prev[:,455:460];r['valid']=valid5[:,1];r['y']=path[:,:,0];r['sel']=par[:,1]>0;r['base_side']=par[:,3]>0
 for k in keys6:
  d=int(allrows['f'][k])-1;hist=unique[allrows['f'][unique]<=d];den[k]=v10.density(np.r_[r['dt'][hist],r['dt'][k]])[-1]
 S=v10.static(1,r[ix10],par[ix10],X,W9,geo[ix10],den[ix10]);np.testing.assert_allclose(A[:,:1224],S,rtol=1e-6,atol=1e-7,equal_nan=True);expected=np.repeat(par[ix10][:,[0,2]],17,axis=1).astype('i4');exact(A[:,1224:],expected);expired=(allrows['t'][ix10]-allrows['decision_t'][ix10])>2000;expected[expired]=-1;exact(F,expected);print("V10 static and final parity passed",flush=True)
 Xby=np.zeros((len(allrows),520),'f8');Xby[ix10]=X;Wby=np.zeros((len(allrows),1020),'f8');Wby[ix10]=W9
 j=unique;np.savez_compressed(W/'v10_fixture_capture.npz',r=r[j],parent=par[j],X=Xby[j],V9=Wby[j],geo=geo[j],path=path[j]);
 return dict(rows=len(A),static_checks=len(A)*1224,final_checks=F.size,matured_path_checks=npath,path_coordinates=npath*12,unresolved=unready,early_rejections=early,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},fit_called=False,market_scope='January recorded quotes; later months require fixture or recorded quote replay')
