import pathlib,sys,ctypes as C,numpy as np,pandas as pd,os
D=pathlib.Path(__file__).resolve().parent;F=D.parent/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(F));from load_entries import load_entries,Q
H=D.parent/'HybridGate_H01_LIFECYCLE';raw=pathlib.Path(os.getenv('RAW_DIR','/tmp/aovl16/raw'));ptr=lambda a:a.ctypes.data
m=int(sys.argv[1]);q=np.memmap(raw/f'month{m:02}.bin',dtype=Q,mode='r');ts=q['t'];g=np.zeros(len(q),np.int32);g[1:]=np.cumsum(np.diff(ts)>2000,dtype=np.int32);qa=[]
for passname,libname,pre,policies in [('grid','grid.so','',['timer28','base_grid','fib_grid','equal_grid','proxy_grid','fib_proxy','dual_confirm','dual_guard5']),('prob','probability.so','prob_',['timer28','actual_book','virtual_book','dual_mean','equal_dual_mean','dual_probability','self_book_risk','dual_confidence','self_book_guard5'])]:
 lib=C.CDLL(str(D/libname));lib.tablesize.restype=C.c_int;lib.run.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int];n=lib.tablesize();prev=np.load(D/f'{pre}train_{m-1}.npz')['table'] if m>1 else np.zeros(n);out=np.zeros(n);K=len(policies)
 z=np.load(D/f'{pre}decisions_{m}.npz');ref=pd.read_csv(D/f'{pre}month_{m}.csv');h=np.load(H/f'decisions_{m:02}.npz');
 for config in z.files:
  a=load_entries(m,config);f=np.ascontiguousarray(a['fill_ordinal']);s=np.ascontiguousarray(a['side']);req=z[config];assert len(req)==len(a);assert np.array_equal(a['fill_ms'],ts[f]);assert np.array_equal(a['fill_bid_cents'],q['b'][f]);assert np.array_equal(a['fill_ask_cents'],q['a'][f]);assert ((req==-1)|(req>0)).all()
  basecompare=int((req[:,0]==h[config.replace(' ','_')+'_timer28_request']).sum());assert basecompare==len(f),(m,config,basecompare,len(f));count=0
  for k,p in enumerate(policies):
   d=f+req[:,k].astype('i4');e=np.minimum(d+1,len(q)-1);assert np.all((req[:,k]<=0)|(d<len(q)));v=np.where(s==0,q['b'][e]-q['a'][f]-2,q['b'][f]-q['a'][e]-2).astype('i8');known=(req[:,k]>0)&(d+1<len(q))&(ts[e]-ts[f]<=30000)&(g[e]==g[f]);v[~known]=0
   if k==0:baseline=v.copy();baseknown=known.copy()
   for sd in [-1,0,1]:
    mask=np.ones(len(f),bool) if sd<0 else s==sd;zmask=mask&known;both=zmask&baseknown;row=ref[(ref.config==config)&(ref.policy==p)&(ref.side==sd)].iloc[0];metrics=[mask.sum(),zmask.sum(),(zmask&(v>0)).sum(),v[zmask].sum(),v[zmask&(v>0)].sum(),v[zmask&(v<0)].sum(),(zmask&(v<=-200)).sum(),(zmask&(v<=-500)).sum(),(ts[e[zmask]]-ts[f[zmask]]).sum(),(mask&(req[:,k]!=req[:,0])).sum(),both.sum(),(v[both]-baseline[both]).sum(),v[zmask].sum()-20*zmask.sum()];assert np.array_equal(metrics,row[['n','known','wins','net_cents','gross_win','gross_loss','loss2','loss5','hold_ms','changed','common','delta_cents','stress20']].astype('i8').values),(m,config,p,sd);count+=len(metrics)
  # truncate actual data at middle entry plus 10 seconds, preserve preceding history. Compare requests observable before cutoff on both sides.
  cutoff=np.searchsorted(ts,ts[f[len(f)//2]]+10000,side='right');nf=np.searchsorted(f,cutoff);r2=np.empty((nf,K),'i2');meta=np.empty((nf,4),'i4');lib.run(ptr(q[:cutoff]),cutoff,ptr(f[:nf]),ptr(s[:nf]),nf,ptr(prev),ptr(out),ptr(r2),ptr(meta),0);r1=req[:nf];obs=((r1>0)&(f[:nf,None]+r1+1<cutoff))|((r2>0)&(f[:nf,None]+r2+1<cutoff));assert np.array_equal(r1[obs],r2[obs]),(m,config,passname,np.sum(r1[obs]!=r2[obs]));qa.append(dict(month=m,workflow=passname,config=config,baseline_requests=basecompare,scorecards=K*3,metrics=count,prefix_requests=int(obs.sum())))
pd.DataFrame(qa).to_csv(D/f'qa_{m}.csv',index=False);print(m,qa,flush=True)
