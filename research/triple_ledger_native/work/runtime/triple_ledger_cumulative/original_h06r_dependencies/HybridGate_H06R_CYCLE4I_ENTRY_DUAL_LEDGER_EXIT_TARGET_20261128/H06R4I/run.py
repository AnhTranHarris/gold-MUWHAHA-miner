import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,numpy as np,pandas as pd,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent;import importlib.util;spec=importlib.util.spec_from_file_location('entry_dual',B/'H06R4H'/'run.py');h4=importlib.util.module_from_spec(spec);spec.loader.exec_module(h4)
h=h4.h;f4=h4.f4;CF=h4.CF;ptr=h4.ptr;P=C.c_void_p;LAT=h4.LAT;W=pathlib.Path('/tmp/h06_work/4i');W.mkdir(exist_ok=True)
L=C.CDLL(str(D/'targets.so'));L.hits.argtypes=[P,C.c_int,P,P,P,P,C.c_int,C.c_int,P,P];MULT=np.array([.236,.382,.618,1.,1.618]);K=10;# target geometry 5 uniform market-scaled vs 5 dual-scaled, same ratios
MODES=['market_early','dual_early','teacher_early','market_independent','dual_independent','teacher_independent','teacher_guard'];
def geometry(x,a,p):
 # Prior observed 5/15s midrange, divided by 2 for actual cents; bounded quote volatility proxy.
 r=np.clip(10*np.expm1(5*np.arctanh(np.clip(x[:,16],0,.999))),5,500);r2=np.clip(10*np.expm1(5*np.arctanh(np.clip(x[:,21],0,.999))),5,500);scale=np.clip(.6*r+.4*r2,20,500)
 # same-side book relative correction: positive-only perfect mean vs actual modeled mean. Use 120s and 30m counts, shrink toward market scale when book sparse.
 perf=np.clip(np.arctanh(np.clip(p[:,[6,14]],-.995,.995))*100,0,500);actual=np.clip(np.arctanh(np.clip(a[:,[6,14]],-.995,.995))*100,-500,500);counts=np.expm1(np.maximum(p[:,[4,12]],0)*8);strength=counts/(counts+25);corrective=np.maximum(perf-actual,0);ds=scale[:,None]*(1-strength)+strength*(.65*perf+.35*corrective);dual=np.clip(.65*ds[:,0]+.35*ds[:,1],15,500)
 target=np.maximum(3,np.rint(np.concatenate([scale[:,None]*MULT,dual[:,None]*MULT],axis=1))).astype('i4');stop=np.maximum(20,np.rint(np.repeat(np.stack([scale,dual],axis=1),5,axis=1)*.786)).astype('i4');return target,stop

def extract(m,q,gap,e,c,oa,op):
 all=h.load_entries(m,c);f=np.ascontiguousarray(all['fill_ordinal'],'i4');s=np.ascontiguousarray(all['side'],'i1');ref=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');a,p,z=h4.aligned(q,gap,f,s,ref);old=np.load(B/'H06R4H'/f'decisions_{m}.npz')[c+'_indices'];pool=np.setdiff1d(np.arange(len(f)),old,assume_unique=True);n=9000 if c==CF[0] else 3000;ix=np.sort(np.random.default_rng(849000+m+100*CF.index(c)).choice(pool,min(n,len(pool)),False));f,s,ref=f[ix],s[ix],ref[ix];t=q['t'][f];assert np.array_equal(t,all['fill_ms'][ix]) and np.array_equal(q['b'][f],all['fill_bid_cents'][ix]) and np.array_equal(q['a'][f],all['fill_ask_cents'][ix]);x=h4.mfeat(e,f,s);va,vp=h4.memories(oa,op,t,s);aa,ap=h4.memories(a,p,t,s);target,stop=geometry(x,aa,ap);hit=np.full((len(f),K),-1,'i4');guard=hit.copy();L.hits(ptr(q),len(q),ptr(f),ptr(s),ptr(target),ptr(stop),len(f),K,ptr(hit),ptr(guard));tm=np.searchsorted(q['t'],t+28000)-f;tm=np.where((tm>0)&(tm+f<len(q)),tm,-1).astype('i4');early=np.where((hit>0)&((ref[:,None]<=0)|(hit<ref[:,None])),hit,ref[:,None]);ind=np.where(hit>0,hit,tm[:,None]);grd=np.where(guard>0,guard,tm[:,None]);req=np.column_stack([early,ind,grd]).astype('i4');vals=[];ks=[];bs=[];bk=[]
 for lat in LAT:
  cv,ck,_=h.grade(q,gap,f,s,ref,lat);bs.append(cv);bk.append(ck);v=[];k=[]
  for j in range(req.shape[1]):
   cv,ck,_=h.grade(q,gap,f,s,req[:,j],lat);v.append(cv);k.append(ck)
  vals.append(np.column_stack(v));ks.append(np.column_stack(k))
 delta=np.min(np.stack(vals)-np.stack(bs)[:,:,None],axis=0);known=np.logical_and.reduce(ks)&np.logical_and.reduce(bk)[:,None]
 # independent scalar checks of target/guard crossing and prefix validity for market + memory
 count=0
 for i in np.linspace(0,len(f)-1,min(50,len(f)),dtype=int):
  j=np.searchsorted(q['t'],t[i]+28000,side='right');a0=f[i]+1;v=q['b'][a0:j]-q['a'][f[i]]-2 if s[i]==0 else q['b'][f[i]]-q['a'][a0:j]-2
  for k in range(K):
   for got,mask in [(hit[i,k],v>=target[i,k]),(guard[i,k],(v>=target[i,k])|(v<=-stop[i,k]))]:
    loc=np.flatnonzero(mask);want=int(loc[0]+1) if len(loc) else -1;assert got==want;count+=1
 return dict(idx=ix,f=f,s=s,r=ref,t=t,x=x,va=va,vp=vp,aa=aa,ap=ap,req=req,delta=delta,known=known,target=target,hit=hit,guard=guard),dict(month=m,config=c,sample=len(f),n=len(all),target_checks=count,market_hit=int((hit[:,:5]>0).sum()),dual_hit=int((hit[:,5:]>0).sum()),market_target_mean=float(target[:,:5].mean()),dual_target_mean=float(target[:,5:].mean()))

def features(z,mode,tc):
 if mode.startswith('market'):return z['x']
 return h4.features(z,'teacher_dual' if mode.startswith('teacher') else 'aligned_dual',tc)

def candidates(mode):
 start=0 if mode.endswith('early') else 20 if mode.endswith('guard') else 10
 return np.arange(start+(0 if mode.startswith('market') else 5),start+(5 if mode.startswith('market') else 10))
def fit(z,mode,tc,mask):
 x=features(z,mode,tc);js=candidates(mode);co=np.zeros((2,len(js),x.shape[1]+1,2),'f4')
 for s in (0,1):
  i=mask&(z['s']==s)
  for k,j in enumerate(js):
   good=i&z['known'][:,j]
   if good.sum()>50:co[s,k,:,0]=h4.ridge(x[good],np.clip(z['delta'][good,j],-1500,1500).astype('f4'))
   if i.sum()>50:co[s,k,:,1]=h4.ridge(x[i],z['known'][i,j].astype('f4'))
 return co

def decision(z,mode,tc,co,th):
 x=features(z,mode,tc);js=candidates(mode);v=np.full((len(x),len(js)),-1e9,'f4');
 for s in (0,1):
  i=z['s']==s;p=np.einsum('nd,hdk->nhk',np.column_stack([np.ones(i.sum(),'f4'),x[i]]),co[s]);v[i]=np.where(p[:,:,1]>=.90,p[:,:,0],-1e9)
 k=v.argmax(1);choice=js[k];val=v[np.arange(len(v)),k];return np.where(val>th,z['req'][np.arange(len(v)),choice],z['r']).astype('i4'),choice,val

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');e=h4.L.make(ptr(q),len(q));oa,op=h4.original(m,q);tc=np.load(B/'H06R4H'/f'models_{m}.npz')['teacher'];models={};gates={};cal=[];score=[];qa=[];saved={}
 if m>1:
  with np.load(W/f'data_{m-1}.npz') as p:z={k:p[k] for k in p.files}
  ud=np.unique(z['t']//86400000);early=ud[int(.30*len(ud))]*86400000;split=ud[int(.65*len(ud))]*86400000;fm=(z['t']>=early)&(z['t']+32000<split);cm=z['t']>=split;pq=h.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4')
  for mode in MODES:
   co=fit(z,mode,tc,fm);models[mode]=co;gates[mode]=None;best=0
   for th in [0,10,25,50]:
    rr,_,_=decision(z,mode,tc,co,th);sc=[h4.score(pq,pg,z,rr,cm,l) for l in LAT];worst=min(a['delta_cents'] for a in sc);lost=max(a['lost_known'] for a in sc);cal.append(dict(month=m,mode=mode,threshold=th,worst_delta=worst,changed=sc[0]['changed'],lost_known=lost))
    if worst>best and lost==0 and sc[0]['changed']>=30:best=worst;gates[mode]=th
  del z,pq,pg
 for c in CF:
  z,rec=extract(m,q,gap,e,c,oa,op);qa.append(rec);reqs={'reference':z['r']}
  if c==CF[0]:np.savez(W/f'data_{m}.npz',**z)
  for mode,co in models.items():
   reqs[mode+'_shadow']=decision(z,mode,tc,co,0)[0];reqs[mode]=decision(z,mode,tc,co,gates[mode])[0] if gates[mode] is not None else z['r']
  for name,rr in reqs.items():
   saved[c+'_'+name]=rr;saved[c+'_indices']=z['idx'];
   for lat in LAT:score.append(dict(month=m,config=c,policy=name,lat=lat,**h4.score(q,gap,z,rr,np.ones(len(rr),bool),lat)))
 h4.L.destroy(e);np.savez_compressed(D/f'decisions_{m}.npz',**saved);np.savez_compressed(D/f'models_{m}.npz',teacher=tc,**models);(D/f'gates_{m}.json').write_text(json.dumps(gates));
 for name,rows in [('score',score),('qa',qa),('cal',cal)]:pd.DataFrame(rows).to_csv(D/f'{name}_{m}.csv',index=False)
 files=[D/f'{x}_{m}.csv' for x in ['score','qa','cal']]+[D/f'{x}_{m}.npz' for x in ['decisions','models']]+[D/f'gates_{m}.json'];(D/f'complete_{m}.json').write_text(json.dumps({p.name:h.sha(p) for p in files},indent=2));print('SEALED',m,gates,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
