"""Reconstruct exact original January RANGE02 source priors, without fitting."""
from pathlib import Path
import hashlib,zipfile,io,json,ctypes as C
import numpy as np,pandas as pd
from range02_connection import W,D,N,O,F,ptr,L1,R1,TARGETS
from h04_pretraining import original_defs
from h03_pretraining import freeze
ROOT=Path('/mnt/data');RAW=ROOT/'tl_range05_scratch/raw';PIN='d18913515b1465068e73bbb46d16d6e36b0bb36bc69d19dc1290d827ed214c12'
JAN=ROOT/'R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip';JH='4681779bd3be25256c7331090ab366cae56e444e693defbe3cd7655b070f665b'
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def january():
 p=RAW/'month01.bin'
 if not p.exists():
  import shutil
  with p.open('wb') as out:
   for name in ('p01_1.bin','p02_1.bin'):
    with (RAW/name).open('rb') as a:shutil.copyfileobj(a,out)
 assert sha(p)==PIN;return np.memmap(p,dtype=freeze.Q,mode='r')
def data():
 q=january();assert sha(JAN)==JH;g=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];e=freeze.load_entries(1,'R64 balanced');f=np.ascontiguousarray(e['fill_ordinal'],'i4');s=np.ascontiguousarray(e['side'],'i1');assert np.array_equal(q['t'][f],e['fill_ms']) and np.array_equal(q['b'][f],e['fill_bid_cents']) and np.array_equal(q['a'][f],e['fill_ask_cents'])
 c='R64 balanced';r=np.load(W/'original_h06r_cycle4c/decisions_1.npz')[c].astype('i4')
 for folder,key in [('original_h06r_cycle4p/H06R4S',c+'_ledger_race_profit'),('original_h06r_cycle4u_4x/H06R4X',c+'_ledger_profit')]:
  with np.load(W/folder/'changes_1.npz') as a:
   if key+'_index' in a:r[a[key+'_index']]=a[key+'_request']
 n=len(f);anc=np.full((n,2),-1,'i4');req=np.empty((n,2,21),'i4');L1.requests(ptr(q),len(q),ptr(f),ptr(s),ptr(r),n,ptr(anc),ptr(req));x=np.zeros((n,2,82),'f4');L1.features(ptr(q),len(q),ptr(f),ptr(s),ptr(anc),n,ptr(x));y=np.zeros((n,2,21,3),'i4');k=np.zeros_like(y,bool)
 # Same exact source grade, with one owned contiguous timestamp column.
 import inspect,textwrap
 src=textwrap.dedent(inspect.getsource(R1['grade'])).replace("t=q['t'];", "t=TIMES;");env=dict(R1,TIMES=np.ascontiguousarray(q['t']));exec(compile(src,'range02_source_prior:contiguous-clock','exec'),env);grade=env['grade']
 for a in range(21):
  # RANGE02 uses only initial anchor, original retained target menu.
  y[:,0,a],k[:,0,a],_,_=grade(q,g,f,s,req[:,0,a])
 z=dict(f=f,s=s,ts=q['t'][f],mat=q['t'][f]+30000,req=req,y=y,k=k,x=x)
 b=req[:,0,0];end=np.where(b>=0,b-1,np.searchsorted(env['TIMES'],z['ts']+26500)-1);i,j,a,xx=N['ev'](q,f,s,end);v,ok,_,late=grade(q,g,f[i],s[i],a);assert not late.any();assert np.array_equal(a,req[i,0,np.array([1,2,4,6,7,8,9])[j]])
 with zipfile.ZipFile(JAN) as zz:
  name=next(x for x in zz.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'));h=pd.read_csv(zz.open(name),usecols=['entry_quote_ordinal','exit_quote_ordinal','entry_time_msc','exit_time_msc','entry_bid_usd','entry_ask_usd','exit_bid_usd','exit_ask_usd','side'])
 sf=(h.entry_quote_ordinal.to_numpy()-1).astype('i4');se=(h.exit_quote_ordinal.to_numpy()-1).astype('i4');ss=(h.side=='SELL').to_numpy().astype('i1');assert np.array_equal(q['t'][sf],h.entry_time_msc) and np.array_equal(q['t'][se],h.exit_time_msc)
 for f0,bc,ac in [(sf,h.entry_bid_usd,h.entry_ask_usd),(se,h.exit_bid_usd,h.exit_ask_usd)]:assert np.array_equal(q['b'][f0],np.rint(bc*100)) and np.array_equal(q['a'][f0],np.rint(ac*100))
 sv=np.where(ss==0,q['b'][se]-q['a'][sf]-2,q['b'][sf]-q['a'][se]-2);u=(se>sf+1)&(q['t'][se]-q['t'][sf]<30000)&(g[se]==g[sf])&(sv>0);sf,ss,se,sv=sf[u],ss[u],se[u],sv[u];si,sj,sa,sx=N['ev'](q,sf,ss,se-1)
 p=dict(i=i,j=j,a=a,x=xx,h=N['history'](z,q['t'][a],s[i]),v=v,k=ok,base=y[i,0,0],bk=k[i,0,0],ts=q['t'][a],side=s[i],sx=sx,ss=ss[si],sv=sv[si],sts=q['t'][sa],sf=sf[si],se=se[si]);return p,z
if __name__=='__main__':
 p,z=data();orig=json.loads((D/'qa_1.json').read_text());assert (len(z['f']),len(p['i']),len(p['sx']))==(orig['paths'],orig['events'],orig['teacher']);cut=float(np.median(p['x'][:,48]));cp,fp=O['prior'](p,cut);tp=O['teacherprior'](p,cut);np.savez_compressed(W/'range02_original_january_prior.npz',cut=cut,cp=cp,fp=fp,tp=tp);receipt=dict(paths=len(z['f']),events=len(p['i']),source_teacher=len(p['sx']),raw_sha=PIN,source_sha=JH,fit_called=False,prior_shapes=[list(a.shape) for a in (cp,fp,tp)]);(W/'range02_source_prior_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt,flush=True)

def source_arguments(p,z):
    """Historical source-only learner bindings, original month-one split."""
    from hft02_03_connection import DeferredCall
    import joblib
    days=np.unique(z['ts']//86400000);cut=int(days[max(1,int(.65*len(days)))])*86400000
    mask=p['ts']<cut-32000;ms,_,_=joblib.load(D/'model_2.joblib');te=N['teach'](p,ms)
    X,cm,fm,local_te,_,_=O['state'](p,z,None)
    return [DeferredCall.bind(N['teacher'],p,cut,prior_role='original-January-source'),*[DeferredCall.bind(N['fit'],p,mode,te,mask,prior_role='original-January-source') for mode in N['MODES']],DeferredCall.bind(O['ridgefit'],p,X,local_te,prior_role='original-January-source'),DeferredCall.bind(F['fit2'],p,z,X,local_te,mask,prior_role='original-January-source')]
