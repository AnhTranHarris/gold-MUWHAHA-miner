from research import *
S=lib.state_route;S.restype=C.c_int;S.argtypes=[C.c_int]+[C.c_void_p]*9+[C.c_int,C.c_void_p]
# 36 occupancy/arrival states. Pressure uses only past offers, not future labels.
def pressure(a,p):
 ix=np.flatnonzero(p>=0);prior=np.searchsorted(ix,np.arange(len(a)));old=np.searchsorted(a['dt'][ix],a['dt']-90000,'left');return np.minimum(2,np.maximum(0,(prior-old)//3)).astype('i4')
def states(a,p):
 ix=np.flatnonzero(p>=0);prior=np.searchsorted(ix,np.arange(len(a)));ends=np.sort(a['t'][ix]+30000);ex=np.searchsorted(ends,a['dt'],'left');active=prior-ex;assert (active>=0).all() and active.max()<=3;free=3-active;rem=ends[np.minimum(ex,len(ends)-1)]-a['dt'];r=np.where(active==0,0,np.where(rem<5000,1,np.where(rem<15000,2,3)));return free,((free-1)*4+r)*3+pressure(a,p)
def table(a,p):
 co=ca(a,p);free,ix=states(a,p);assert np.array_equal(co[:,0],free);ok=(free>0)&(p<0)&(a['t']-a['dt']<=2000)&(a['dt']+125000<a['dt'][-1]);k=ix[ok];n=np.bincount(k,minlength=36);c=np.bincount(k,weights=np.arcsinh(co[ok,1]/100),minlength=36);w=np.bincount(k,weights=co[ok,2],minlength=36);return np.stack([n,c,w])
def prices(H,variant):
 d=np.sum(H[-3:],axis=0);n,c,w=d;# shrink by 2,000 observations towards free-slot specific mean
 cp=c.reshape(3,12).sum(1)/np.maximum(1,n.reshape(3,12).sum(1));wp=w.reshape(3,12).sum(1)/np.maximum(1,n.reshape(3,12).sum(1));c=(c+2000*np.repeat(cp,12))/(n+2000);w=(w+2000*np.repeat(wp,12))/(n+2000)
 return np.clip((.035*c+.045*w) if variant==0 else (.095*c+.025*w),-.03,.20).astype('f4')
def cohort(a,x,z,own):
 # The actual book is selected directions only, virtual book positive unique-best side only.
 # Group by source, stage, extreme recovery balance and volatility, separately by side.
 out=np.zeros((2,4*3*3*3,6),'f8');v=(a['valid']>0)&(a['dt']+35000<a['dt'][-1]);
 for s in (0,1):
  g=groups(a,x,z,s);Y=a['y'][:,s];ac=v&(own==s);vi=v&(own>=0)&(a['y'].max(1)>0)&(a['y'][:,0]!=a['y'][:,1]);
  for k,w in enumerate([ac.astype('f4'),ac*(Y>0),ac*np.where(v,np.arcsinh(Y/100),0),vi.astype('f4'),vi*(a['y'].argmax(1)==s),vi*np.where(v,np.tanh((Y-a['y'][:,1-s])/100),0)]):out[s,:,k]=np.bincount(g,weights=w,minlength=108)
 return out

def groups(a,x,z,s):
 m=(a['mask']>>(6*s))&63;stage=np.where((m&56)>0,2,np.where(m>0,1,0));w=z[:,42*s:42*(s+1)];# 3-scale recovery imbalance, measured before decision
 rec=w[:,0]-w[:,28];k=np.where(rec<-.08,0,np.where(rec>.08,2,1));vol=x[:,50];l=np.where(vol<.15,0,np.where(vol>.35,2,1));return (((a['pop']*3+stage)*3+k)*3+l).astype('i4')
def adjust(a,x,z,pr,H):
 if not H:return pr.copy()
 d=np.sum(H[-3:],axis=0);o=pr.copy()
 for s in (0,1):
  n,w,c,nv,v,vg=d[s].T;g=groups(a,x,z,s);p0=(w.sum()+1)/(n.sum()+2);c0=c.sum()/max(1,n.sum());v0=v.sum()/max(1,nv.sum());a0=(w+250*p0)/(n+250)-p0;a1=(c+250*c0)/(n+250)-c0;b=(v+500*v0)/(nv+500)-v0;o[:,s]+=np.clip(.12*a0[g]+.04*np.tanh(a1[g])+.06*b[g],-.045,.045)
 return o

def runroute(a,p,e,sc,c,press,th,mode=1):
 out=np.empty(len(a),'i1');v=[a['dt'],a['t'],a['f'],p,e,sc,c,press,np.array(th,'f8')];v=[np.ascontiguousarray(x) for x in v];n=S(len(a),*[x.ctypes.data for x in v],mode,out.ctypes.data);assert n==(out>=0).sum();return out
CFG2=[('R90_state',0,1,'quality'),('R91_cash',1,1,'cash'),('R92_cohort',2,1,'quality'),('R92_expanded',2,1,'volume')]
def calc(a,p,sc,c,press,obj):
 e=eligible(a,1);base=stat(a,p,p);q=[.7,.88,.96,.99,.998];ths=[]
 for s in (0,1):
  i=((e&(1<<s))>0)&(p<0);ths.append([float(np.quantile(sc[i,s],x)) if i.any() else np.inf for x in q]);best=None;tbest=None
 for i,j in [(i,i) for i in range(5)]+[(1,3),(3,1),(2,4),(4,2)]:
  th=(ths[0][i],ths[1][j]);o=runroute(a,p,e,sc,c,press,th);i0=np.flatnonzero(o>=0);Y=a['y'][i0,o[i0]][a['valid'][i0]>0];n=len(i0);wins=int((Y>0).sum());net=int(Y.sum(dtype='i8'))
  if obj=='quality':
   if n<base['trades'] or wins*base['trades']<base['wins']*n or net<base['net_cents']:continue
   key=(net,wins)
  elif obj=='volume':key=(-abs(n-base['trades']*1.05),net)
  else:key=(net,wins)
  if best is None or key>best:best=key;tbest=th
 return tbest

def main():
 start=int(sys.argv[1]) if len(sys.argv)>1 else 1;end=int(sys.argv[2]) if len(sys.argv)>2 else 9
 import pickle
 h=[[],[]];b=[[],[]];prev=[None,None];r=[];ca0=[];qa=[]
 if start>1:
  with open(T/f'state_{start-1}.pkl','rb') as f:h,b,prev=pickle.load(f)
  for name,l in [('state_monthly',r),('state_calibration',ca0),('state_qa',qa)]:
   d=pd.read_csv(O/f'{name}.csv');l.extend(d[d.month<start].to_dict('records'))
 for m in range(start,end+1):
  a,x,z,ps,adv=load(m);tm=time.perf_counter()
  for mode,p in enumerate(ps):
   press=pressure(a,p);e=eligible(a,1);out={}
   if m>1:
    with np.load(O/f'heads_{mode}_{m}.npz') as H:pr,_,_=predict(a,x,z,[],H)
    sc=[pr[2],pr[3],adjust(a,x,z,pr[2],b[mode])];cost=[prices(h[mode],0),prices(h[mode],1),prices(h[mode],0)]
   for name,k,_,obj in CFG2:
    th=None if prev[mode] is None else calc(prev[mode][0],prev[mode][1],prev[mode][2][k],prev[mode][3][k],prev[mode][4],obj)
    if th is None:o=p.copy()
    else:
     o=runroute(a,p,e,sc[k],cost[k],press,th);cut=12000;assert np.array_equal(runroute(a[:cut],p[:cut],e[:cut],sc[k][:cut],cost[k],press[:cut],th),o[:cut]);qa.append(dict(month=m,schedule=mode,model=name,prefix=cut))
    out[name]=o;ca0.append(dict(month=m,schedule=mode,model=name,buy=th[0] if th is not None else np.nan,sell=th[1] if th is not None else np.nan,fallback=th is None))
   ht=table(a,p);h[mode].append(ht);h[mode]=h[mode][-3:];bt=cohort(a,x,z,out['R92_cohort']);b[mode].append(bt);b[mode]=b[mode][-3:];np.savez_compressed(O/f'state_books_{mode}_{m}.npz',cost=ht,cohort=bt)
   if m>1:prev[mode]=(a,p,sc,cost,press)
   save={}
   for name,o in out.items():
    i=np.flatnonzero(o>=0);assert len(i)==np.unique(a['f'][i]).size;ends=np.sort(a['t'][i]+30000);assert (np.arange(len(i))-np.searchsorted(ends,a['dt'][i],'left')).max(initial=0)<3;g=stat(a,o,p);g.update(month=m,schedule=mode,model=name,digest=hashlib.sha256(o.tobytes()).hexdigest());r.append(g);save[name+'_chosen']=np.packbits(o>=0);save[name+'_sell']=np.packbits(o==1)
   np.savez_compressed(O/f'state_decisions_{mode}_{m}.npz',n=len(a),**save)
  for name,l in [('state_monthly',r),('state_calibration',ca0),('state_qa',qa)]:pd.DataFrame(l,columns=['month','schedule','model','prefix'] if name=='state_qa' else None).to_csv(O/f'{name}.csv',index=False)
  with open(T/f'state_{m}.pkl.tmp','wb') as f:pickle.dump((h,b,prev),f,protocol=5)
  os.replace(T/f'state_{m}.pkl.tmp',T/f'state_{m}.pkl');old=T/f'state_{m-1}.pkl';old.unlink(missing_ok=True)
  print('state',m,round(time.perf_counter()-tm,2),flush=True)
if __name__=='__main__':main()
