from research import *
# Independent side-specific regime-conditioned basis. Each short structural pattern interacts with observable long-clock states.
# Separate full-population learning, selected actual-side memory, positive-best virtual-side membership and paired correction.
P=Path('/tmp/aovl17')
def hx(a,s,idx,h):
 u=np.tanh(a['x'][idx]);v=np.tanh(h[idx]);own=u[:,s*24:(s+1)*24];top=u[:,72+s*42:72+(s+1)*42];j=np.arange(6)*14;sign=1 if s==0 else -1;trend=sign*v[:,j+s];short=np.column_stack([own[:,[1,2,3,5,9,10,11,13,17,18,19,21]],top[:,[0,1,3,5,6,8,9,10,14,15,17,19,20,22,23,24,28,29,31,33,34,36,37,38]]]);# signed multi-horizon trend votes and soft transition gates
 gate=np.column_stack([trend[:,1],trend[:,2],trend[:,4],trend[:,1]*trend[:,2],trend[:,2]*trend[:,4],v[:,j[1]+5]-v[:,j[4]+5]]);inter=(gate[:,:,None]*short[:,None,[0,1,2,4,5,6,8,9,10,12,14,16,19,22,24,26,29,33]]).reshape(len(u),-1);return np.ascontiguousarray(np.column_stack([np.ones(len(u),'f4'),short,u[:,48:72],v,gate,inter,(a['pop'][idx,None]==np.arange(4)).astype('f4')]),dtype='f4')
def hist(a,h,p,mode,m):
 rng=np.random.default_rng(10600+100*mode+m);Y=a['y'][:,1:3];v=a['y'][:,0]>0;win=v[:,None]&(Y>0);y=np.where(v[:,None],Y,0)/100;eligible=(a['dt']<a['dt'][-1]-125000)&(a['t']-a['dt']<=2000);out=[]
 for s in (0,1):
  ix=np.concatenate([sample(np.flatnonzero(eligible&(a['pop']==k)),5500,rng) for k in range(4)]);ac=sample(np.flatnonzero(eligible&(p==s)),12000,rng);vi=sample(np.flatnonzero(eligible&(p>=0)&v&(Y.max(1)>0)&(Y[:,0]!=Y[:,1])),16000,rng);pa=sample(np.flatnonzero(eligible&(p==1-s)&v),18000,rng);tar=np.column_stack([win[ix,s],np.clip(y[ix,s],-5,20),win[ix,s]&~win[ix,1-s],v[ix]&(Y[ix,s]>20)]).astype('f4');d=np.column_stack([win[pa,s].astype('f4')-win[pa,1-s],np.clip(y[pa,s]-y[pa,1-s],-10,10)]).astype('f4');out.append((hx(a,s,ix,h),tar,hx(a,s,ac,h),np.column_stack([win[ac,s],np.clip(y[ac,s],-5,20)]).astype('f4'),hx(a,s,vi,h),(Y[vi].argmax(1)==s).astype('f4')[:,None],hx(a,s,pa,h),d))
 return out

def predict2(a,h,H,mode,m):
 n=len(a['f']);quality=np.empty((n,2),'f4');corr=np.empty((n,2),'f4');heads={};rt=RATE[mode]
 for s in (0,1):
  z=[q[s] for q in H];cat=lambda k:np.concatenate([q[k] for q in z]);W=fit(cat(0),cat(1),250);Ac=fit(cat(2),cat(3),350);V=fit(cat(4),cat(5),350);C0=fit(cat(6),cat(7),350);heads.update({f'global{s}':W,f'actual{s}':Ac,f'virtual{s}':V,f'paired{s}':C0})
  for lo in range(0,n,50000):
   j=slice(lo,min(n,lo+50000));b=hx(a,s,j,h);g=b@W;ac=b@Ac;v=np.clip((b@V)[:,0],0,1);d=b@C0;quality[j,s]=g[:,1]+4*(g[:,0]-rt)+.3*g[:,3]+.3*g[:,2]+.3*(v-.5)+.3*(ac[:,0]-rt);corr[j,s]=d[:,0]+.3*d[:,1]+.08*(v-.5)
 np.savez_compressed(O/f'regime_heads_{mode}_{m}.npz',**heads);return quality,corr
CFG2=[('R106_buy_htf',0,0,1,'quality'),('R107_sell_htf',0,0,2,'quality'),('R108_joint_htf',0,0,3,'quality'),('R109_value_htf',1,0,3,'quality'),('R109_volume_htf',1,0,3,'volume'),('R109_unified_htf',1,1,3,'quality')]
def main2():
 m=int(sys.argv[1]);H=[[],[]] if m==1 else pickle.load(open(P/f'reghist{m-1}.pkl','rb'));a=load(m);n=len(a['f']);h=np.memmap(P/f'm{m}.reg','f4','r').reshape(n,84);rows=[];calrows=[];qa=[];start=time.perf_counter()
 for mode in (0,1):
  p=a['p'][:,mode].copy();out={'parent':p};cur=predict2(a,h,H[mode],mode,m) if H[mode] else None;sc=None
  if cur is not None:
   # Cooperative score uses independent HTF and earlier policy-conditioned value, not outcomes of the current month.
   z=np.load(P/f'pred_{mode}_{m}.npz');direct=z['sc'][1];sc=np.empty((2,n,7,2),'f4');sc[0]=cur[0][:,None,:];sc[1]=.65*direct+.35*sc[0];del direct,z
  if m>=3:
   prev=load(m-1);pp=prev['p'][:,mode];z=np.load(P/f'regpred_{mode}_{m-1}.npz');psc=z['sc'];pc=z['corr']
  for cfg in CFG2:
   name,k,um,al,obj=cfg;bt=cal(prev,pp,psc,cfg) if m>=3 else None;o=p.copy() if bt is None else route(a,p,sc[k],bt,um,al);out[name]=o;calrows.append(dict(month=m,schedule=mode,model=name,buy=bt[0] if bt else np.nan,sell=bt[1] if bt else np.nan,fallback=bt is None));
   if bt is not None:
    cut=min(n,20000);sa={k:v[:cut] for k,v in a.items()};assert np.array_equal(route(sa,p[:cut],sc[k,:cut],bt,um,al),o[:cut]);qa.append(dict(month=m,schedule=mode,model=name,rows=cut))
  for s,name in [(0,'R106_buy_htf_correction'),(1,'R107_sell_htf_correction')]:
   th=corr_cal(prev,pp,pc,s) if m>=3 else np.inf;o=p.copy();
   if cur is not None:o[(p==1-s)&(cur[1][:,s]>th)]=s
   out[name]=o;calrows.append(dict(month=m,schedule=mode,model=name,buy=th if s==0 else np.inf,sell=th if s==1 else np.inf,fallback=not np.isfinite(th)))
  H[mode].append(hist(a,h,p,mode,m));H[mode]=H[mode][-2:];save={'f':a['f']}
  for name,o in out.items():
   i=np.flatnonzero(o>=0);ends=np.sort(a['t'][i]+30000);assert (np.arange(len(i))-np.searchsorted(ends,a['dt'][i],'left')).max(initial=0)<3;g=stats(a,o,p);g.update(month=m,schedule=mode,model=name);rows.append(g);save[name+'_chosen']=np.packbits(o>=0);save[name+'_sell']=np.packbits(o==1)
  np.savez_compressed(O/f'regime_decisions_{mode}_{m}.npz',**save)
  if cur is not None:np.savez(P/f'regpred_{mode}_{m}.npz',sc=sc,corr=cur[1]);
  if m>=3:del prev,psc,pc,z
  print('regime',m,mode,round(time.perf_counter()-start,2),flush=True)
 for name,data in [('regime_monthly',rows),('regime_calibration',calrows),('regime_qa',qa)]:pd.DataFrame(data).to_csv(O/f'{name}_{m}.csv',index=False)
 with open(P/f'reghist{m}.tmp','wb') as f:pickle.dump(H,f,protocol=5)
 os.replace(P/f'reghist{m}.tmp',P/f'reghist{m}.pkl');
 if m>1:(P/f'reghist{m-1}.pkl').unlink(missing_ok=True)
if __name__=='__main__':main2()
