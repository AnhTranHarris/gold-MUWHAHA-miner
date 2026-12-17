"""V9 native recipient verification against original quote scanner and frozen formulas."""
import numpy as np,subprocess
from v9_source import ROW

def verify(g,l):
 globals().update(g);globals().update(l)
 rows=row7.copy();rows['valid']=valid[:,1];rows['y']=horizon[:,:,1];rows.tofile(W/'v9_rows.bin');subprocess.run([str(W/'v9_scan_original'),str(W/'v9_rows.bin'),str(W/'quotes.bin'),str(W/'v9_expected')],check=True)
 geo=np.fromfile(W/'v9_expected.feat','f4').reshape(-1,64);path=np.fromfile(W/'v9_expected.path','i4').reshape(-1,2,4)
 got=[];p8=[];indices=[];fin=[];peers=np.zeros((3,3),'i8');npath=early=unready=0
 types={'decision':[P,I,I,I,L,P],'lane':[P,I,I,I,I,I,L,P],'probe':[P,I,L,P]};buf=np.zeros(1020,'f8');fb=np.zeros(18,'i4');y=np.zeros(8,'i4');m=np.zeros(1,'i8');v8buf=np.zeros(520,'f8')
 def collect(args,k,kind,c,fc):
  nonlocal npath,early,unready
  T=types[kind];rd=B('hg_aovl_v9_'+kind,T);rf=B('hg_aovl_v9_final_'+kind,T);rp=B('hg_aovl_v9_path_'+kind,T+[P]);r8=B('hg_aovl_v8_'+kind,T)
  assert rd(h,*args,c,ptr(buf));assert rf(h,*args,fc,ptr(fb));assert r8(h,*args,c,ptr(v8buf));assert rp(h,*args,n-1,ptr(m),ptr(y));f=int(allrows['f'][k]);d=f-1;w=int(np.searchsorted(q['t'],q['t'][f]+30000,'right'));assert m[0]==(w if w<n else -1),(k,m,w)
  if w<n:exact(y,path[k].ravel());npath+=1
  else:assert (y==-100000).all();unready+=1
  got.append(buf.copy());fin.append(fb.copy());p8.append(v8buf.copy());indices.append(k)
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
      cutoff=int(max(m0[5],m0[10]));assert not B('hg_aovl_v9_lane',types['lane'])(h,b,side,t,ts,i,cutoff,ptr(buf));assert not B('hg_aovl_v9_final_lane',types['lane'])(h,b,side,t,ts,i,cutoff,ptr(fb));early+=2
      if t>=0:peers[t,b]+=1
 for i in range(pcount(h)):
  assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
  if f>=0:collect((i,),ix[(f,k,-1)],'probe',n-1,f)
 print("V9 collected all recipients and path witnesses",len(got),flush=True)
 A=np.stack(got);F=np.stack(fin);X=np.stack(p8);ix9=np.array(indices);assert all(peers[t,b]>0 for t,b in edges);exact(A[:,:64],geo[ix9]);S=v9.static(1,X,geo[ix9]);exact(A[:,:942],S);expected=np.column_stack((A[:,972:981],A[:,1011:1020])).astype('i4');expired=(allrows['t'][ix9]-allrows['decision_t'][ix9])>2000;expected[expired]=-1;exact(F,expected);print("V9 static and final parity passed",flush=True)
 by=np.zeros((len(allrows),1020),'f8');by[ix9]=A;Xby=np.zeros((len(allrows),520),'f8');Xby[ix9]=X;vb=np.zeros((len(allrows),410),'f8');vb[idx7]=vgot;vf=np.zeros((len(allrows),96),'f4');vf[idx7]=vfinal
 samples=set(keys6[np.linspace(0,len(keys6)-1,48,dtype=int)])|set(keys6[(allrows['t'][keys6]-allrows['decision_t'][keys6])>2000]);checks=0
 for k in sorted(samples):
  d=int(allrows['f'][k])-1;hist=unique[allrows['f'][unique]<=d];j=np.r_[hist,k];r=np.zeros(len(j),ROW);r['dt']=allrows['decision_t'][j];r['t']=allrows['t'][j];r['t'][-1]=r['dt'][-1];r['f']=allrows['f'][j];r['p']=prev[j,443:455];r['group']=prev[j,455:460];r['valid']=valid5[j,1]&(r['t']+32000<=q['t'][d]);r['valid'][-1]=0;r['y']=path[j,:,0];r['y'][~r['valid'].astype(bool)]=0;parent=np.column_stack((np.r_[vf[hist,12],vb[k,326]],np.r_[vf[hist,60],vb[k,374]])).astype('i4');r['sel']=np.r_[vf[hist,13],vb[k,327]]>0;r['base_side']=np.r_[vf[hist,61],vb[k,375]]>0
  p=path[j].copy();p[~r['valid'].astype(bool)]=0;out=v9.policy(1,r,parent,by[j,:942],p);np.testing.assert_allclose(by[k,942:],out,rtol=1e-6,atol=1e-7);checks+=out.size
 print("V9 independent January prefixes passed",checks,flush=True)
 j=unique;r=np.zeros(len(j),ROW);r['dt']=allrows['decision_t'][j];r['t']=allrows['t'][j];r['f']=allrows['f'][j];r['p']=prev[j,443:455];r['group']=prev[j,455:460];r['valid']=valid5[j,1];r['y']=path[j,:,0];parent=vf[j][:,[12,60]].astype('i4');r['sel']=vf[j,13]>0;r['base_side']=vf[j,61]>0
 np.savez_compressed(W/"v9_fixture_capture.npz",r=r,parent=parent,X=Xby[j],geo=geo[j],path=path[j]); print("V9 source fixture captured",flush=True)
 return dict(rows=len(A),static_checks=len(A)*942,final_checks=F.size,matured_path_checks=npath,path_coordinates=npath*8,unresolved=unready,early_rejections=early,independent_prefix_coordinate_checks=checks,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},fit_called=False,market_scope='January recorded quotes; later months coefficient and router fixtures using January inputs, not actual later-month replay')
