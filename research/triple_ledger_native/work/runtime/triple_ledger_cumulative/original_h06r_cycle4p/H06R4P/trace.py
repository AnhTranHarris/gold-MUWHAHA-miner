"""Exact V16 R99 replay from pinned restored archived union; no refit."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,ctypes as C,sys,pathlib,subprocess,hashlib,json
D=pathlib.Path(__file__).resolve().parent; B=D.parent; T=pathlib.Path('/tmp/h06_work/4p/work'); O=T.parent/'AOVL30_v16';sys.path.insert(0,str(B/'H06R'));import research as h
L=C.CDLL(str(T/'competition.so'));L.unified_route.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int,C.c_void_p];L.unified_route.restype=C.c_int
# Use unchanged original basis functions, including float precision and operation order.
exec((O/'research.py').read_text().split('def basis(a,s):')[1].split('def fit(X,Y,r=110):')[0].join(['def basis(a,s):','']))
def unpack(z,name):return np.where(np.unpackbits(z[name+'_chosen'])[:len(z['f'])],np.unpackbits(z[name+'_sell'])[:len(z['f'])],-1).astype('i1')
def run(m):
 global A,phase
 q=h.raw(m); a=dict(np.load(T/f'input{m}.npz'));f=a['f'];p=a['p'][:,1].copy();n=len(f);subprocess.run([str(T/'scan'),str(T/f'raw/month{m:02}.bin'),str(T/f'f{m}.bin'),str(T/f'x{m}.bin'),str(T/f'y{m}.bin'),'0'],check=True);a['x']=np.fromfile(T/f'x{m}.bin','f4').reshape(n,140)
 old=np.load(O/f'policy_decisions_1_{m}.npz');assert np.array_equal(old['f'],f);expected=unpack(old,'R99_unified');d=h.load_entries(m,'R99 broad');ix=np.flatnonzero(expected>=0);assert np.array_equal(f[ix],d['fill_ordinal']);assert np.array_equal(expected[ix],d['side']);assert np.array_equal(a['dt'][ix],d['decision_ms']);assert np.array_equal(q['t'][f[ix]],d['fill_ms'])
 cal=pd.read_csv(O/'policy_calibration.csv');row=cal[(cal.month==m)&(cal.schedule==1)&(cal.model=='R99_unified')].iloc[0];fallback=bool(row.fallback);score=np.full((n,7,2),np.nan,'f4');th=np.array([row.buy,row.sell],'f8');ac=np.full((n,2,2),np.nan,'f4');vi=np.full((n,2),np.nan,'f4');direct=np.full((len(ix),2,4),np.nan,'f4')
 # Reconstruct exact capacity state from the archived R99 selected schedule. No future entries used.
 ends=a['t'][ix]+30000;left=np.searchsorted(ends,a['dt'][ix],side='left');active=np.arange(len(ix))-left;rem=np.where(active>0,ends[np.minimum(left,len(ix)-1)]-a['dt'][ix],0);state=np.where(active==0,6,(2-active)*3+np.where(rem<5000,0,np.where(rem<15000,1,2))).astype('i4');assert np.all((state>=0)&(state<7))
 if not fallback:
  with np.load(O/f'heads_1_{m}.npz') as z:A=z['projection'];phase=z['phase']
  with np.load(O/f'policy_heads_1_{m}.npz') as z:
   for s in (0,1):
    bb=basis(a,s);ac[:,s]=bb@z[f'actual{s}'];vi[:,s]=np.clip((bb@z[f'virtual{s}'])[:,0],0,1)
    for st in range(7):
     for lo in range(0,n,20000):
      j=slice(lo,min(n,lo+20000));g=statefeat(bb[j],st)@z[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-.805011*g[:,2])-.15*g[:,3];score[j,st,s]=quality+.25*(np.clip(ac[j,s,1],0,1)-.805011)+.10*np.clip(ac[j,s,0],-2,8)+.20*(vi[j,s]-.5)
     j=np.flatnonzero(state==st);direct[j,s]=statefeat(bb[ix[j]],st)@z[f'direct{s}']
  out=np.empty(n,'i1');v=[a['dt'],a['t'],p,a['mask'],score,th];L.unified_route(n,*[b.ctypes.data for b in v],1,out.ctypes.data);assert np.array_equal(out,expected),(m,int((out!=expected).sum()))
 else:assert np.array_equal(p,expected)
 selected=score[ix,state];margin=selected-th; chosen=expected[ix];assert fallback or np.all(margin[np.arange(len(ix)),chosen]>0)
 # Verify source receipts and independent decision-prefix features via original executable on truncated quotes.
 ii=np.arange(0,len(ix),max(1,len(ix)//80));cut=int(f[ix[ii[len(ii)//2]]]);ii=ii[f[ix[ii]]<cut];ff=T/f'prefix_f{m}.bin';f[ix[ii]].tofile(ff);subprocess.run([str(T/'scan'),str(T/f'raw/month{m:02}.bin'),str(ff),str(T/'prefix_x.bin'),str(T/'prefix_y.bin'),str(cut)],check=True);np.testing.assert_array_equal(np.fromfile(T/'prefix_x.bin','f4').reshape(-1,140),a['x'][ix[ii]])
 np.savez_compressed(D/f'trace_{m}.npz',f=f[ix],side=chosen,parent=p[ix],masks=a['mask'][ix].astype('i2'),capacity=state.astype('i1'),fallback=np.full(len(ix),fallback),score=selected.astype('f4'),threshold=th.astype('f4'),margin=margin.astype('f4'),actual=ac[ix],virtual=vi[ix],direct=direct)
 row=dict(month=m,union=n,selected=len(ix),fallback=fallback,parent_same=int((p[ix]==chosen).sum()),parent_opposite=int(((p[ix]>=0)&(p[ix]!=chosen)).sum()),parent_absent=int((p[ix]<0).sum()),decision_parity=n,feature_prefix=len(ii)*140,raw_sha=h.sha(h.RAW/f'month{m:02}.bin'),trace_sha=h.sha(D/f'trace_{m}.npz'));(D/f'complete_{m}.json').write_text(json.dumps(row));print(row,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
