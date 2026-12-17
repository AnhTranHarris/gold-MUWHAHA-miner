"""Read-only decision provenance vs realized historical opportunity, no new fitting.
Requires original H06R, H06R4J compiled paired.so, 4P/4T traces, 4C decisions and pinned raw quotes.
Quartiles are retrospective within month and selected side; not inference thresholds.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,ctypes as C,pathlib,sys,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R'));import research as h
L=C.CDLL(str(B/'H06R4J'/'paired.so'));L.scan.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p];L.scan.restype=None

def run(m):
 q=h.raw(m); d=h.load_entries(m,'R99 broad'); f=np.ascontiguousarray(d['fill_ordinal'],'i4'); s=np.ascontiguousarray(d['side'],'i1'); n=len(f); i=np.arange(n)
 p=B/'H06R4P'/f'trace_{m}.npz';t=B/'H06R4T'/f'trace_{m}.npz'
 for path in (p,t):
  rec=json.loads((path.parent/f'complete_{m}.json').read_text()); assert h.sha(path)==rec['trace_sha']
 a=np.load(p); b=np.load(t);assert np.array_equal(a['f'],f) and np.array_equal(a['side'],s)
 z=np.empty((n,5),'i4');L.scan(q.ctypes.data,len(q),f.ctypes.data,n,z.ctypes.data)
 g=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');r=np.load(B/'H06R4C'/f'decisions_{m}.npz')['R99 broad']; cash,known,e=h.grade(q,g,f,s,r);common=(z[:,0]>0)&known;sel=z[i,1+s];opp=z[i,2-s];equal=sel==opp;superior=sel>=opp;age=q['t'][np.maximum(z[i,3+s],0)]-q['t'][f];assert np.all(sel[common]>=cash[common]);assert np.array_equal(q['t'][f],d['fill_ms'])
 rows=[]
 def add(family,group,k):
  u=k&common;v=u&~equal;w=u&superior;rows.append(dict(month=m,family=family,group=group,entries=int(k.sum()),common=int(u.sum()),unequal=int(v.sum()),superior_strict=int((v&superior).sum()),superior_incl_ties=int(w.sum()),ties=int((u&equal).sum()),selected_positive=int((u&(sel>0)).sum()),exit_wins=int((u&(cash>0)).sum()),cash_cents=int(cash[u].sum()),selected_peak_cents=int(sel[u].sum()),opposite_peak_cents=int(opp[u].sum()),peak_age_ms=int(age[u].sum()),superior_cash_cents=int(cash[w].sum()),inferior_cash_cents=int(cash[u&~superior].sum())))
 allm=np.ones(n,bool);fallback=bool(a['fallback'][0]);family='R61_fallback' if fallback else 'R99_unified';add('authority',family,allm)
 if fallback:
  assert np.array_equal(b['f'],f) and np.array_equal(b['side'],s);base=b['base'];form=b['formation'];add('fallback_parent','retained',base==s);add('fallback_parent','switched',base!=s)
  for j,name in enumerate(['native','extreme','recovery','both']):add('fallback_formation',name,form==j)
  margin=b['score'][:,3]*(2*s-1);kind='R61_dual_advisor'
 else:
  base=a['parent'];add('unified_parent','retained',base==s);add('unified_parent','switched',(base>=0)&(base!=s));add('unified_parent','added',base<0)
  margin=a['margin'][i,s]-a['margin'][i,1-s];kind='R99_margin_advantage'
 # Rank within month and selected side, before any outcome conditioning.
 for side in (0,1):
  k=np.flatnonzero((s==side)&np.isfinite(margin));k=k[np.argsort(margin[k],kind='stable')]
  for j,ii in enumerate(np.array_split(k,4),1):
   if len(ii):
    mask=np.zeros(n,bool);mask[ii]=True;add(kind,f'Q{j}',mask)
 # independently check pair labels on 100 common paths; ordinal contract starts f+2
 for j in np.flatnonzero(common)[::max(1,int(common.sum())//100)][:100]:
  l=f[j]+2;u=np.searchsorted(q['t'],q['t'][f[j]]+30000,side='right');x=q['b'][l:u]-q['a'][f[j]]-2;y=q['b'][f[j]]-q['a'][l:u]-2;assert x.max()==z[j,1] and y.max()==z[j,2]
 out=D/f'month_{m}.csv';pd.DataFrame(rows).to_csv(out,index=False);(D/f'month_{m}.json').write_text(json.dumps({'month':m,'entries':n,'common':int(common.sum()),'sha256':h.sha(out),'trace_p_sha':h.sha(p),'trace_t_sha':h.sha(t)},indent=2));print('sealed',m,n,int(common.sum()),flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
