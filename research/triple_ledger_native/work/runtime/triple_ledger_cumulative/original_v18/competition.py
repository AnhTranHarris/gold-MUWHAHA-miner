from research import *
L=C.CDLL(str(T/'engine.so'));L.route.argtypes=[C.c_int]+[C.c_void_p]*5+[C.c_int,C.c_int,C.c_void_p];L.route.restype=None

def route(r,p,sc,th,mode=0):
 o=np.empty(len(p),'i1');a=[np.ascontiguousarray(r['dt']),np.ascontiguousarray(r['t']),np.ascontiguousarray(p),np.ascontiguousarray(sc,'f4'),np.asarray(th,'f8')];L.route(len(p),*[v.ctypes.data for v in a],mode,3,o.ctypes.data);return o

def metrics(r,o):
 i=np.flatnonzero(o>=0);v=r['valid'][i]>0;g=r['y'][i,o[i]][v];return len(i),int((g>0).sum()),int(g.sum(dtype='i8'))
def unpack(z,key,n):return np.where(np.unpackbits(z[key+'_chosen'])[:n],np.unpackbits(z[key+'_sell'])[:n],-1).astype('i1')
def build(m,r,p,mode):
 z=np.load(P/f'pred_{mode}_{m}.npz');direct=z['sc'][1].copy();cal=pd.read_csv(SEA/f'calibration_{m}.csv');v=cal[(cal.schedule==mode)&(cal.model=='R105_volume')].iloc[0];th=[v.buy,v.sell] if not v.fallback else [np.inf]*2;old=np.load(SEA/f'decisions_{mode}_{m}.npz');assert np.array_equal(old['f'],r['f']);assert np.array_equal(route(r,p,direct,th),unpack(old,'R105_volume',len(r)))
 a=np.load(T/f'quality{m}.npy');b=np.load(T/f'probes{m}.npy')[:,4:6];s=np.load(T/f'probescore{m}.npy')[:,4];# separate side scores, same chosen direction & capacity state
 return [np.ascontiguousarray(.70*direct+.30*a[:,None,:]),np.ascontiguousarray(.65*direct+.35*b[:,None,:]),np.ascontiguousarray(.65*direct+.20*a[:,None,:]+.15*b[:,None,:]+.10*np.column_stack([s,-s])[:,None,:])]
CFG=[('R120_morphology',0,0,'quality'),('R120_probe',1,0,'quality'),('R120_joint',2,0,'quality'),('R120_unified',2,1,'quality'),('R120_volume',2,0,'volume'),('R120_cash',2,1,'cash')]
def calibrate(r,p,sc,mode,obj):
 base=metrics(r,p);q=[.5,.8,.93,.98,.997];sel=(p<0) if mode==0 else np.ones(len(p),bool);t=[np.quantile(sc[sel,6,k],q) for k in (0,1)];best=None;bt=None
 for i,j in [(0,0),(1,1),(2,2),(3,3),(4,4),(2,3),(3,2),(3,4),(4,3)]:
  th=[t[0][i],t[1][j]];o=route(r,p,sc,th,mode);n,w,c=metrics(r,o)
  if obj=='quality':
   if n<base[0] or w*base[0]<base[1]*n or c<base[2]:continue
   key=(c,w)
  elif obj=='volume':key=(-abs(n-base[0]*1.04),c)
  else:key=(c,w)
  if best is None or key>best:best=key;bt=th
 return bt

def main(m):
 r,p=load(m);rows=[];ca=[];qa=[];start=time.time()
 for mode in (0,1):
  base=p[:,mode];sc=build(m,r,base,mode) if m>=2 else None;out={'parent':base};n=len(r)
  if m>=3:pr,pp=load(m-1);prev=np.load(T/f'comp_{mode}_{m-1}.npy',mmap_mode='r');
  for name,k,um,obj in CFG:
   th=calibrate(pr,pp[:,mode],prev[k],um,obj) if m>=3 else None;o=base.copy() if th is None else route(r,base,sc[k],th,um);out[name]=o;ca.append(dict(month=m,schedule=mode,model=name,buy=th[0] if th else np.inf,sell=th[1] if th else np.inf,fallback=th is None));
   if th is not None:
    cut=min(n,30000);assert np.array_equal(route(r[:cut],base[:cut],sc[k][:cut],th,um),o[:cut]);qa.append(dict(month=m,schedule=mode,model=name,prefix_rows=cut))
  save={'f':r['f']}
  for name,o in out.items():
   g=grade(r,o,base,name,m,mode);a=(o>=0)&(base<0);d=(o<0)&(base>=0);ai=np.flatnonzero(a&(r['valid']>0));di=np.flatnonzero(d&(r['valid']>0));g.update(admitted=int(a.sum()),displaced=int(d.sum()),admitted_net=int(r['y'][ai,o[ai]].sum(dtype='i8')),displaced_net=int(r['y'][di,base[di]].sum(dtype='i8')));assert g['net_cents']-metrics(r,base)[2]==g['admitted_net']-g['displaced_net']+g['direction_delta'];i=np.flatnonzero(o>=0);assert np.max(np.arange(len(i))-np.searchsorted(np.sort(r['t'][i]+30000),r['dt'][i],'left'),initial=0)<3;rows.append(g);save[name+'_chosen']=np.packbits(o>=0);save[name+'_sell']=np.packbits(o==1)
  np.savez_compressed(O/f'competition_decisions_{mode}_{m}.npz',**save)
  if sc is not None:np.save(T/f'comp_{mode}_{m}.npy',np.stack(sc));del sc
  if m>=3:del prev,pr,pp;(T/f'comp_{mode}_{m-1}.npy').unlink(missing_ok=True)
 for n,x in [('comp_monthly',rows),('comp_calibration',ca),('comp_qa',qa)]:pd.DataFrame(x).to_csv(O/f'{n}_{m}.csv',index=False)
 print('COMP',m,round(time.time()-start,1),flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
