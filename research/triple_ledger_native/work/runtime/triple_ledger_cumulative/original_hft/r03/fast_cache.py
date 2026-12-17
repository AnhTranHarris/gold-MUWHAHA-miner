from inference_helpers import *
def cache_hft(q,f,s,m,dual=False,prepared=None):
 n=len(f); cs7=[];js7=[];ch7=[];cs9=[];js9=[];sc9=[];pr9=[];ma9=[];ac7=[];ps7=[];ct7=[];tr7=[]
 if m==1:return dict(off7=np.zeros(n+1,'i4'),j7=np.empty(0,'i4'),ch7=np.empty((0,4),'i1'),off9=np.zeros(n+1,'i4'),j9=np.empty(0,'i4'),score9=np.empty((0,13),'f4'),pred9=np.empty((0,13),'f4'),mask9=np.empty((0,13),'u1'))
 pre,mod,pm,m9=prepared if prepared is not None else (A.prefix(q),dict(np.load(A.D/f'model_{m}.npz')),dict(np.load(A.D/f'persist_model_{m}.npz')),dict(np.load(M.D/f'model_{m}.npz')))
 for lo in range(0,n,600):
  ff=f[lo:lo+600];ss=s[lo:lo+600];z=A.P.H.extract(q,ff,ss,False);i=z['i'];j=ff[i]+z['o'];x=z['x'];age=q['t'][j]-q['t'][ff[i]];mark=np.rint(x[:,0]*100).astype('i4');prev=np.where(ss[i]==0,q['b'][j-1]-q['a'][ff[i]]-2,q['b'][ff[i]]-q['a'][j-1]-2);bucket=np.where(age<4000,age//250,16+(age-4000)//500);first=np.r_[True,i[1:]!=i[:-1]] if len(i) else np.empty(0,bool);keep=first.copy()
  if len(i):
   keep[1:]|=bucket[1:]!=bucket[:-1]
   for a in [0,100,200,300,500]:keep[1:]|=(mark[1:]>=a)&(mark[:-1]<a)
  rows=np.flatnonzero(keep&(age<26250)&(mark>=49));ii=i[rows];jj=j[rows];cs7.append(np.bincount(ii,minlength=len(ff)).astype('i4'));js7.append(jj.astype('i4'));
  if not dual:ch7.append(predict7(q,pre,x[rows],ss[ii],ff[ii],jj,mod,pm) if len(rows) else np.empty((0,4),'i1'))
  if dual and len(rows):
   xx=x[rows];sd=ss[ii];age0=q['t'][jj]-q['t'][ff[ii]];gr=2*sd+(xx[:,0]>0);zz=dict(x=xx,age=age0.astype('i4'),gr=gr,geo7=geometry(q,pre,ff[ii],sd,jj));tc=mod['teacher'];pp,rp=A.predict(zz,tc,mod['2_co'],mod['2_ref'],2);pp=A.apply(zz,pp,mod['2_tab']);persist=S.apply(zz,S.predict(zz,tc,pm['co']),pm['tab']);pp[:,:,1]=persist@np.array([.45,.35,.20],'f4');mk=np.rint(xx[:,0]*100).astype('i4');gain=pp[:,:,0]-pp[:,0:1,0];risk=.10*np.maximum(0,pp[:,:,4]);s0=np.minimum(gain,pp[:,:,0]-rp[:,None])-risk;s1=gain-risk
   ok=(TARGET[None,:]>=200)&(TARGET[None,:]>mk[:,None]+10)&(pp[:,:,3]>=.94)&(mk[:,None]>=50)&(age0[:,None]<26250)&(np.minimum(HORIZON[None,:],26500-age0[:,None])>=250)&(np.maximum(s0,s1)+.35001>=.30)
   # Fixed and adaptive decisions share the exact same original forecasts.
   fixed_ok=(TARGET[None,:]>=200)&(TARGET[None,:]>mk[:,None]+10)&(pp[:,:,3]>=.94)&(pp[:,:,1]>=.35)&(mk[:,None]>=50)&(age0[:,None]<26250)&(np.minimum(HORIZON[None,:],26500-age0[:,None])>=250)
   fixed=np.empty((len(xx),4),'i1')
   for k,prev0 in enumerate([0,200,300,500]):
    score=s0 if k==0 else s1;valid=fixed_ok&(TARGET[None,:]>prev0)&(score>=.30);fixed[:,k]=np.where(valid.any(1),np.argmax(np.where(valid,score,-1e10),axis=1),0)
   ch7.append(fixed)
   r0,c0=np.nonzero(ok);ac7.append(c0.astype('i1'));ps7.append(np.column_stack([s0[r0,c0],s1[r0,c0],pp[r0,c0,1]]).astype('f4'));ct7.append(ok.sum(1).astype('i4'));tr7.append((np.sign(xx[:,24])*3+np.sign(xx[:,36])).astype('i1'))
  elif dual:ch7.append(np.empty((0,4),'i1'));ct7.append(np.empty(0,'i4'));tr7.append(np.empty(0,'i1'));ac7.append(np.empty(0,'i1'));ps7.append(np.empty((0,3),'f4'))
  cross=np.zeros(len(j),bool)
  for a in [200,215,300,315]:cross|=(mark>=a)&(prev<a)
  rr=np.flatnonzero(cross&(age<26500)&(mark>=100)&(mark<500));ii=i[rr];jj=j[rr];cs9.append(np.bincount(ii,minlength=len(ff)).astype('i4'));js9.append(jj.astype('i4'))
  if len(rr):
   y=M.U.scan(q,pre,ff[ii],ss[ii],jj,jj);p,a,t0=M.predict(y,m9['tc'],m9['co1'],m9['ac1'],m9['t1'],1)
   sc=a[:,:,0]-a[:,0:1,0]+.5*(a[:,:,2]-a[:,0:1,2])+.12*a[:,:,4]+.20*p[:,9:10]*np.maximum(0,t0[:,0:1]-5)*(M.TARGET[None,:]>=500)
   mask=(np.arange(13)[None,:]>0)&(a[:,:,5]>=.94)&(y['x'][:,0:1]>=1)&(y['x'][:,0:1]<5)&((M.TARGET[None,:]==0)|(M.TARGET[None,:]>y['x'][:,0:1]*100+10))&(p[:,9:10]>=.15)
   sc9.append(sc.astype('f4'));pr9.append(a[:,:,0].astype('f4'));ma9.append(mask.astype('u1'))
  else:sc9.append(np.empty((0,13),'f4'));pr9.append(np.empty((0,13),'f4'));ma9.append(np.empty((0,13),'u1'))
 out=dict(off7=np.r_[0,np.cumsum(np.concatenate(cs7),dtype='i4')],j7=np.concatenate(js7),ch7=np.concatenate(ch7),off9=np.r_[0,np.cumsum(np.concatenate(cs9),dtype='i4')],j9=np.concatenate(js9),score9=np.concatenate(sc9),pred9=np.concatenate(pr9),mask9=np.concatenate(ma9))

 if dual:out.update(h7off=np.r_[0,np.cumsum(np.concatenate(ct7),dtype='i4')],h7act=np.concatenate(ac7),h7trend=np.concatenate(tr7),h7pred=np.concatenate(ps7));assert len(out['h7off'])==len(out['j7'])+1
 return out

