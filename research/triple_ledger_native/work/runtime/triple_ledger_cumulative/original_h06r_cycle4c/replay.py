import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,json,ctypes as C
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent; B=D.parent;sys.path.insert(0,str(B/'H06R4'));import run as a
h=a.h;S,F=a.S,a.F
# no future grid labels or future action request arrays allocated for harvesting inference
# frozen model and gates selected from 4A, no recalibration or entry edits.
def scan(e,f,s,r):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');r=np.ascontiguousarray(r,'i4');n=len(f);x=np.zeros((n,S,F),'f4');o=np.full((n,S),-1,'i4');g=np.full((n,S),-1,'i1');dummy=np.zeros(1,'i4');a.lib.scan(e,f.ctypes.data,s.ctypes.data,r.ctypes.data,n,x.ctypes.data,o.ctypes.data,g.ctypes.data,dummy.ctypes.data,dummy.ctypes.data,0);return x,o,g,None,None

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];gates=json.loads((B/'H06R4'/f'gates_{m}.json').read_text());t=gates.get('fib_harvest',1e9);model=np.load(B/'H06R4'/f'models_{m}.npz')['fib'] if t<1e8 else None;e=a.lib.make(q.ctypes.data,len(q)) if model is not None else None;rows=[];saved={};checks=0
 for c in a.CONFIGS:
  x=h.load_entries(m,c);f,s=x['fill_ordinal'],x['side'];assert np.array_equal(q['t'][f],x['fill_ms']) and np.array_equal(q['a'][f],x['fill_ask_cents']) and np.array_equal(q['b'][f],x['fill_bid_cents']);
  with np.load(B/'H06R2'/f'decisions_{m}.npz') as z:r=z[c+'_reference'].astype('i4')
  out=r.copy()
  if model is not None:
   for start in range(0,len(f),4000):
    sl=slice(start,min(len(f),start+4000));d=scan(e,f[sl],s[sl],r[sl]);p=a.pred(d,model,'fib');out[sl]=a.requests(r[sl],d,p,'fib',t,'harvest');del d,p
  with np.load(B/'H06R4'/f'decisions_{m}.npz') as z:
   idx=z[c+'_sample_index'];key=c+'_fib_harvest';expected=z[key] if key in z.files else z[c+'_reference'];assert np.array_equal(out[idx],expected);checks+=len(idx)
  for lat in [0,250,500,1000]:
   bv,bk,be=h.grade(q,gap,f,s,r,lat);v,k,ex=h.grade(q,gap,f,s,out,lat);common=k&bk;changed=out!=r;early=common&changed&(ex<be);days=q['t'][f]//86400000;daily=pd.DataFrame({'day':days[common],'delta':(v[common]-bv[common])}).groupby('day').delta.sum();z=a.score(q,gap,f,s,r,out,lat);rows.append(dict(month=m,config=c,latency=lat,threshold=t,reference_net=int(bv[bk].sum()),reference_known=int(bk.sum()),reference_wins=int((bk&(bv>0)).sum()),reference_loss5=int((bk&(bv<=-500)).sum()),early_win_to_loss=int((early&(bv>0)&(v<=0)).sum()),early_loss_to_win=int((early&(bv<=0)&(v>0)).sum()),daily_n=len(daily),daily_positive=int((daily>0).sum()),daily_negative=int((daily<0).sum()),**z))
  saved[c]=out;print(m,c,len(f),int((out!=r).sum()),flush=True)
 if e:a.lib.destroy(e)
 p=D/f'score_{m}.csv';pd.DataFrame(rows).to_csv(p,index=False);np.savez_compressed(D/f'decisions_{m}.npz',**saved);(D/f'complete_{m}.json').write_text(json.dumps({'month':m,'sample_request_checks':checks,'files':{n:h.sha(D/n) for n in [p.name,f'decisions_{m}.npz']}},indent=2))
if __name__=='__main__':main(int(sys.argv[1]))
