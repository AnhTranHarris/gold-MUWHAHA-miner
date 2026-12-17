"""V11 trajectory recipient source parity and native chronology."""
import numpy as np,subprocess
from v9_source import ROW
def verify(g,l):
 globals().update(g);globals().update(l)
 rows=row7.copy();rows['valid']=valid[:,1];rows['y']=horizon[:,:,1];rows.tofile(W/'v11_rows.bin');subprocess.run([str(W/'v11_scan_original'),str(W/'v11_rows.bin'),str(W/'quotes.bin'),str(W/'v11_expected')],check=True);geo=np.fromfile(W/'v11_expected','f4').reshape(-1,370)
 got=[];p10=[];indices=[];fin=[];peers=np.zeros((3,3),'i8');npath=early=unready=0
 types={'decision':[P,I,I,I,L,P],'lane':[P,I,I,I,I,I,L,P],'probe':[P,I,L,P]};buf=np.zeros(1219,'f8');fb=np.zeros(18,'i4');y=np.zeros(12,'i4');m=np.zeros(1,'i8');v10buf=np.zeros(1258,'f8')
 def collect(args,k,kind,c,fc):
  nonlocal npath,early,unready
  T=types[kind];rd=B('hg_aovl_v11_'+kind,T);rf=B('hg_aovl_v11_final_'+kind,T);r10=B('hg_aovl_v10_'+kind,T);assert rd(h,*args,c,ptr(buf));assert rf(h,*args,fc,ptr(fb));assert r10(h,*args,c,ptr(v10buf));f=int(allrows['f'][k]);d=f-1;got.append(buf.copy());fin.append(fb.copy());p10.append(v10buf.copy());indices.append(k)
  if kind!='lane':assert not rd(h,*args,d-1,ptr(buf));assert not rf(h,*args,d,ptr(fb));early+=2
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
      cutoff=int(max(m0[5],m0[10]));assert not B('hg_aovl_v11_lane',types['lane'])(h,b,side,t,ts,i,cutoff,ptr(buf));assert not B('hg_aovl_v11_final_lane',types['lane'])(h,b,side,t,ts,i,cutoff,ptr(fb));early+=2
      if t>=0:peers[t,b]+=1
 for i in range(pcount(h)):
  assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
  if f>=0:collect((i,),ix[(f,k,-1)],'probe',n-1,f)
 print("V11 collected all trajectory recipients",len(got),flush=True)
 A=np.stack(got);F=np.stack(fin);V10=np.stack(p10);i11=np.array(indices);assert all(peers[t,b]>0 for t,b in edges);exact(A[:,:370],geo[i11]);vb=np.zeros((len(allrows),410),'f8');vb[idx7]=vgot;vf=np.zeros((len(allrows),96),'f4');vf[idx7]=vfinal
 par=np.column_stack((vb[i11,326:330],V10[:,1233],vb[i11,374:378],V10[:,1250])).astype('f4');r=np.zeros(len(allrows),ROW);r['dt']=allrows['decision_t'];r['t']=allrows['t'];r['f']=allrows['f'];r['p']=prev[:,443:455];r['group']=prev[:,455:460];r['valid']=valid5[:,1];r['y']=horizon[:,:,1];S=v11.static(1,r[i11],par,V10,geo[i11]);np.testing.assert_allclose(A[:,:1201],S,rtol=1e-6,atol=1e-7,equal_nan=True);expected=np.repeat(par[:,[4,9]],9,axis=1).astype('i4');exact(A[:,1201:],expected);expired=(allrows['t'][i11]-allrows['decision_t'][i11])>2000;expected[expired]=-1;exact(F,expected);print("V11 trajectory static and final parity passed",flush=True)
 Pby=np.zeros((len(allrows),10),'f4');Pby[i11]=par;Vby=np.zeros((len(allrows),1258),'f8');Vby[i11]=V10;j=unique;Pby[j,4]=np.where((r['t'][j]-r['dt'][j])>2000,-1,Pby[j,4]);Pby[j,9]=np.where((r['t'][j]-r['dt'][j])>2000,-1,Pby[j,9]);np.savez_compressed(W/'v11_fixture_capture.npz',r=r[j],parent=Pby[j],V10=Vby[j],geo=geo[j]);
 return dict(rows=len(A),static_checks=len(A)*1201,final_checks=F.size,early_rejections=early,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},fit_called=False,market_scope='January recorded quotes; later months require fixture or recorded quote replay',scope='R45-R49 trajectory families')
