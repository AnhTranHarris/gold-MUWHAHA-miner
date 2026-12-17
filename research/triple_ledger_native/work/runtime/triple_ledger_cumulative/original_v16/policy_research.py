from research import *
lib=C.CDLL(str(T/'competition2.so'));lib.policy_counter.argtypes=[C.c_int]+[C.c_void_p]*10;lib.policy_counter.restype=None;lib.unified_route.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int,C.c_void_p];lib.unified_route.restype=C.c_int
CONFIG=[('R98_policy_value',0,'quality',0),('R99_unified',1,'quality',0),('R100_cooperative',0,'quality',1),('R100_volume',0,'volume',1),('R100_cash',1,'cash',0)]

def first_policy(a,p,mode,m):
 cal=pd.read_csv(O/'calibration.csv');c=cal[(cal.month==m)&(cal.schedule==mode)&(cal.model=='R97_volume')].iloc[0];th=[np.inf,np.inf] if c.fallback else [c.buy,c.sell];score=np.zeros((len(p),7,2),'f4');rt=RATE[mode]
 if not c.fallback:
  with np.load(O/f'heads_{mode}_{m}.npz') as z:
   j=np.flatnonzero(p<0)
   for s in (0,1):
    B=basis(a,s);ac=B@z[f'actual{s}'];vi=np.clip((B@z[f'virtual{s}'])[:,0],0,1)
    for st in range(7):
     g=statefeat(B[j],st)@z[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];score[j,st,s]=quality+.30*(np.clip(ac[j,1],0,1)-rt)+.12*np.clip(ac[j,0],-2,8)+.25*(vi[j]-.5)
 out=np.zeros((len(p),4),'f4');st=np.empty(len(p),'i4');chosen=np.empty(len(p),'i1');v=[a['dt'],a['t'],np.ascontiguousarray(p),a['mask'],score,np.array(th,'f8'),a['y'],out,st,chosen];lib.policy_counter(len(p),*[b.ctypes.data for b in v]);
 with np.load(O/f'decisions_{mode}_{m}.npz') as z:
  old=np.where(np.unpackbits(z['R97_volume_chosen'])[:len(p)],np.unpackbits(z['R97_volume_sell'])[:len(p)],-1).astype('i1');assert np.array_equal(chosen,old),(m,mode,(chosen!=old).sum())
 return out,st,chosen,score,th

def record(a,p,co,st,chosen,m,mode):
 r=np.random.default_rng(8800+100*mode+m);v=a['y'][:,0]>0;Y=a['y'][:,1:3].astype('f4');known=np.where(v[:,None],Y,0)/100;w=v[:,None]&(Y>0);end=a['dt']<a['dt'][-1]-125000;ok=end&(st>=0)&(a['t']-a['dt']<=2000);h=[]
 for s in (0,1):
  B=basis(a,s);i=sample(np.flatnonzero(ok&(p>=0)),15000,r);j=sample(np.flatnonzero(ok&(p<0)),22000,r);ix=np.concatenate([i,j]);g=np.column_stack([known[ix,s]-co[ix,0]/100,w[ix,s].astype('f4')-co[ix,1],1-co[ix,2],(~v[ix]).astype('f4')-co[ix,3]]);k=sample(np.flatnonzero(end&(chosen==s)),16000,r);l=sample(np.flatnonzero(end&(chosen>=0)&v&(Y.max(1)>0)&(Y[:,0]!=Y[:,1])),20000,r);h.append((statefeat(B[ix],st[ix]),g.astype('f4'),B[k],np.column_stack([known[k,s],w[k,s]]).astype('f4'),B[l],(Y[l].argmax(1)==s).astype('f4')[:,None]))
 return h

def predict(a,H,mode,m):
 n=len(a['f']);scores=np.empty((2,n,7,2),'f4');rt=RATE[mode];heads={}
 for s in (0,1):
  hist=[i[s] for i in H];cat=lambda k:np.concatenate([j[k] for j in hist]);D=fit(cat(0),cat(1),180);A0=fit(cat(2),cat(3),220);V=fit(cat(4),cat(5),220);heads.update({f'direct{s}':D,f'actual{s}':A0,f'virtual{s}':V});B=basis(a,s);ac=B@A0;vi=np.clip((B@V)[:,0],0,1)
  for st in range(7):
   # Batched matrix evaluation bounds peak memory; fit separate side-specific heads.
   for lo in range(0,n,20000):
    j=slice(lo,min(n,lo+20000));g=statefeat(B[j],st)@D;quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];scores[0,j,st,s]=quality+.25*(np.clip(ac[j,1],0,1)-rt)+.10*np.clip(ac[j,0],-2,8)+.20*(vi[j]-.5);scores[1,j,st,s]=g[:,0]+.25*(g[:,1]-rt*g[:,2])-.15*g[:,3]
 np.savez_compressed(O/f'policy_heads_{mode}_{m}.npz',**heads);return scores

def uroute(a,p,sc,th,mode):
 o=np.empty(len(p),'i1');v=[a['dt'],a['t'],np.ascontiguousarray(p),a['mask'],np.ascontiguousarray(sc),np.array(th,'f8')];n=lib.unified_route(len(p),*[b.ctypes.data for b in v],mode,o.ctypes.data);assert n==(o>=0).sum();return o

def choose(a,p,sc,cf,cfg):
 name,mode,obj,correct=cfg;score=sc[1 if obj=='cash' else 0];base=grade(a,p);th=[]
 for s in (0,1):
  z=score[:, :, s].ravel() if mode else score[(p<0)&(a['mask'][:,s]>0),:,s].ravel();th.append(np.quantile(z,[.30,.50,.70,.85,.95,.99]) if len(z) else np.full(6,np.inf))
 pairs=[(i,i) for i in range(6)]+[(2,3),(3,2),(4,5),(5,4),(-1,-1)];best=None;bt=None
 for l,r in pairs:
  t=[float(th[0][l]) if l>=0 else 0.,float(th[1][r]) if r>=0 else 0.];o=uroute(a,cf if correct else p,score,t,mode);n,w,y=grade(a,o)
  if obj=='quality':
   if n<base[0] or w*base[0]<base[1]*n or y<base[2]:continue
   key=(y-base[2],w-base[1])
  elif obj=='volume':key=(-abs(n-base[0]*1.025),y)
  else:key=(y,w)
  if best is None or key>best:best=key;bt=t
 return bt

def main():
 begin=int(sys.argv[1]);end=int(sys.argv[2]);H=[[],[]];prev=[None,None];rows=[];cal=[];qa=[];receipts=[]
 if begin>1:
  with open(T/f'policy_cp{begin-1}.pkl','rb') as f:H,prev=pickle.load(f)
  for name,acc in [('policy_monthly',rows),('policy_calibration',cal),('policy_qa',qa),('policy_receipt',receipts)]:acc.extend(pd.read_csv(O/f'{name}.csv').to_dict('records'))
 for m in range(begin,end+1):
  a=load(m);start=time.perf_counter()
  for mode in (0,1):
   p=a['p'][:,mode].copy();co,st,chosen,score,th=first_policy(a,p,mode,m);np.savez_compressed(T/f'branch_{mode}_{m}.npz',cost=co,state=st,chosen=chosen,score=score,th=th);z=np.load(O/f'decisions_{mode}_{m}.npz');cf=np.where(np.unpackbits(z['R93_94_both_chosen'])[:len(p)],np.unpackbits(z['R93_94_both_sell'])[:len(p)],-1).astype('i1');z.close();cur=predict(a,H[mode],mode,m) if H[mode] else None;save={'f':a['f']}
   for cfg in CONFIG:
    name,um,obj,correct=cfg;bt=None if prev[mode] is None else choose(*prev[mode],cfg);out=p.copy() if bt is None or cur is None else uroute(a,cf if correct else p,cur[1 if obj=='cash' else 0],bt,um)
    if bt is not None and cur is not None:
     cut=10000;sa={k:v[:cut] for k,v in a.items()};assert np.array_equal(uroute(sa,(cf if correct else p)[:cut],cur[1 if obj=='cash' else 0,:cut],bt,um),out[:cut]);qa.append(dict(month=m,schedule=mode,model=name,rows=cut))
    i=np.flatnonzero(out>=0);e=np.sort(a['t'][i]+30000);assert (np.arange(len(i))-np.searchsorted(e,a['dt'][i],'left')).max(initial=0)<3;g=stats(a,out,p);g.update(month=m,schedule=mode,model=name,digest=hashlib.sha256(out.tobytes()).hexdigest());rows.append(g);cal.append(dict(month=m,schedule=mode,model=name,buy=bt[0] if bt is not None else np.nan,sell=bt[1] if bt is not None else np.nan,fallback=bt is None));save[name+'_chosen']=np.packbits(out>=0);save[name+'_sell']=np.packbits(out==1)
   np.savez_compressed(O/f'policy_decisions_{mode}_{m}.npz',**save);H[mode].append(record(a,p,co,st,chosen,m,mode));H[mode]=H[mode][-3:];receipts.append(dict(month=m,schedule=mode,available=int(((st>=0)&(a['t']-a['dt']<=2000)).sum()),policy_chosen=int((chosen>=0).sum()),cost_nonzero=int((co[:,0]!=0).sum()),cost_mean_cents=float(co[(st>=0)&(a['t']-a['dt']<=2000),0].mean())))
   if cur is not None:prev[mode]=(a,p,cur,cf)
  for name,acc,cols in [('policy_monthly',rows,None),('policy_calibration',cal,None),('policy_qa',qa,['month','schedule','model','rows']),('policy_receipt',receipts,None)]:pd.DataFrame(acc,columns=cols).to_csv(O/f'{name}.csv',index=False)
  with open(T/f'policy_cp{m}.tmp','wb') as f:pickle.dump((H,prev),f,protocol=5)
  os.replace(T/f'policy_cp{m}.tmp',T/f'policy_cp{m}.pkl');(T/f'policy_cp{m-1}.pkl').unlink(missing_ok=True);print('policy month',m,round(time.perf_counter()-start,2),flush=True)
if __name__=='__main__':main()
