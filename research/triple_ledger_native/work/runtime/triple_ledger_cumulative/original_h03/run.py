import numpy as np,pandas as pd,ctypes as C,sys,pathlib,os,zipfile,json,hashlib,time
D=pathlib.Path(__file__).resolve().parent;B=D.parent;F=B/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(F));from load_entries import load_entries,Q
lib=C.CDLL(str(D/'engine.so'));lib.size.restype=C.c_int;lib.run.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_int]
N=lib.size();K=12; names=['timer28','multiscale_exit','ordered_exit','short_innovation','race3','race8','race_adaptive','source_transfer','own_actual','own_perfect','own_dual','guard5'];configs=['R99 broad','R64 balanced','R61 broad'];raw=pathlib.Path(os.getenv('RAW_DIR','/tmp/aovl16/raw'));ptr=lambda x:x.ctypes.data
m=int(sys.argv[1]);q=np.memmap(raw/f'month{m:02}.bin',dtype=Q,mode='r');t=q['t'];prev=np.load(D/f'tables_{m-1}.npz') if m>1 else {};p=prev['r99'] if m>1 else np.zeros(N);sp=prev['source'] if m>1 else np.zeros(N);out=np.zeros(N);sout=np.zeros(N);aud=np.zeros((2,3,4,12));rows=[];save={};qarecs=[]; g=np.zeros(len(q),dtype='i4');g[1:]=np.cumsum(np.diff(t)>2000,dtype='i4');
# previous archive provides exact baseline decisions, not inference inputs
h=np.load(B/'HybridGate_H01_LIFECYCLE'/f'decisions_{m:02}.npz');exp=pd.read_csv(F/'expected_30s.csv');print('month',m,'raw',len(q),flush=True)
def execute(f,s,output,training,book,audit=None):
 f=np.ascontiguousarray(f,dtype='i4');s=np.ascontiguousarray(s,dtype='i1');req=np.empty((len(f),K),dtype='i2');meta=np.empty((len(f),4),dtype='i4');lib.run(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(p),ptr(sp),ptr(output),ptr(req),ptr(meta),None if audit is None else ptr(audit),training,book);return req,meta
for ci,config in enumerate(configs):
 a=load_entries(m,config);f=a['fill_ordinal'].copy();s=a['side'].copy();assert np.array_equal(t[f],a['fill_ms']) and np.array_equal(q['b'][f],a['fill_bid_cents']) and np.array_equal(q['a'][f],a['fill_ask_cents']);req,meta=execute(f,s,out,ci==0,1,aud if ci==0 else None);save[config]=req
 assert np.array_equal(req[:,0],h[config.replace(' ','_')+'_timer28_request']),(m,config)
 assert np.all((req==-1)|(req>0));print(config,len(f),'strict',int(meta[:,0].sum()),'oracle',int(meta[meta[:,0]==1,1].sum()),flush=True)
 for k,name in enumerate(names):
  r=f+req[:,k].astype('i4');e=np.minimum(r+1,len(q)-1);valid=(req[:,k]>0)&(r+1<=meta[:,2])&((meta[:,3]<0)|(r+1<meta[:,3]));v=np.where(s==0,q['b'][e]-q['a'][f]-2,q['b'][f]-q['a'][e]-2).astype('i8');iv=(req[:,k]>0)&(r+1<len(q))&(t[e]-t[f]<=30000)&(g[e]==g[f]);assert np.array_equal(valid,iv);v[~valid]=0
  if k==0:base=v.copy();bk=valid.copy()
  for sd in [-1,0,1]:
   mask=np.ones(len(f),bool) if sd<0 else s==sd;z=mask&valid;both=z&bk;rows.append(dict(month=m,config=config,policy=name,side=sd,n=int(mask.sum()),known=int(z.sum()),wins=int((z&(v>0)).sum()),net_cents=int(v[z].sum()),gross_win=int(v[z&(v>0)].sum()),gross_loss=int(v[z&(v<0)].sum()),loss2=int((z&(v<=-200)).sum()),loss5=int((z&(v<=-500)).sum()),hold_ms=int((t[e[z]]-t[f[z]]).sum()),changed=int((mask&(req[:,k]!=req[:,0])).sum()),common=int(both.sum()),delta_cents=int((v[both]-base[both]).sum()),stress20=int(v[z].sum()-20*z.sum())))
 # independent raw-prefix check of observable decision requests
 cut=np.searchsorted(t,t[f[len(f)//2]]+10000,side='right');nf=np.searchsorted(f,cut);r2=np.empty((nf,K),'i2');m2=np.empty((nf,4),'i4');lib.run(ptr(q[:cut]),cut,ptr(f[:nf]),ptr(s[:nf]),nf,ptr(p),ptr(sp),ptr(out),ptr(r2),ptr(m2),None,0,1);r1=req[:nf];obs=((r1>0)&(f[:nf,None]+r1+1<cut))|((r2>0)&(f[:nf,None]+r2+1<cut));assert np.array_equal(r1[obs],r2[obs]),(m,config,np.sum(r1[obs]!=r2[obs]));qarecs.append(dict(month=m,config=config,baseline_requests=len(f),independent_known_checks=len(f)*K,prefix_requests=int(obs.sum()),strict=int(meta[:,0].sum()),oracle_cents=int(meta[meta[:,0]==1,1].sum())))
# Source path transfer teaching: exact hindsight-selected entry anchors only, NEVER mapped exit targets.
zp=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
with zipfile.ZipFile(zp) as zz:
 n=next(x for x in zz.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));a=pd.read_csv(zz.open(n),usecols=['entry_quote_ordinal','entry_time_msc','entry_bid_usd','entry_ask_usd','side']);f=a.entry_quote_ordinal.to_numpy()-1;s=(a.side=='SELL').to_numpy().astype('i1');assert np.array_equal(t[f],a.entry_time_msc) and np.array_equal(q['b'][f],np.rint(a.entry_bid_usd*100)) and np.array_equal(q['a'][f],np.rint(a.entry_ask_usd*100));ii=np.argsort(f,kind='stable');f=f[ii];s=s[ii];r,meta=execute(f,s,sout,1,0);print('source',len(f),flush=True)
# Commit monthly checkpoint only after checks; save exact tables and decisions, not bulk features.
np.savez_compressed(D/f'tables_{m}.npz',r99=out,source=sout);np.savez_compressed(D/f'decisions_{m}.npz',**save);pd.DataFrame(rows).to_csv(D/f'month_{m}.csv',index=False);pd.DataFrame(qarecs).to_csv(D/f'qa_{m}.csv',index=False)
cols=['n','base_brier3','head_brier3','base_brier8','head_brier8','base_action','head_action','up3','dn3','up8','dn8','race_known'];ar=[]
for sd in range(2):
 for st in range(3):
  for k in range(4):ar.append(dict(month=m,side=sd,state=st,head=['base','geometry','pressure','topology'][k],**dict(zip(cols,aud[sd,st,k]))))
pd.DataFrame(ar).to_csv(D/f'probability_{m}.csv',index=False);(D/f'completed_{m}.json').write_text(json.dumps(dict(month=m,source_entries=len(f),r99_teaching_events=int(out.reshape(4,720*32,14)[0,:,0].sum()),source_teaching_events=int(sout.reshape(4,720*32,14)[0,:,0].sum()),sha256={n:hashlib.file_digest(open(D/n,'rb'),'sha256').hexdigest() for n in [f'tables_{m}.npz',f'decisions_{m}.npz',f'month_{m}.csv',f'qa_{m}.csv',f'probability_{m}.csv']}),indent=2));print('completed',m,flush=True)
