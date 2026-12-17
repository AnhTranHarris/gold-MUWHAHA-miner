import sys,pathlib,json
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'DDEI07'));import run as A
import numpy as np,pandas as pd
R=A.R;P=D.parent/'DDEI07';NAME='ledger_morph';CHUNK=4000

def main(m):
 q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];qa=[];sv={};gates=json.loads((P/f'gates_{m}.json').read_text());active=m>1 and gates[NAME][1]<1e8;teachers={};mods={}
 if active:
  with np.load(P/f'models_{m}.npz') as a:
   for g in range(8):teachers[g]=tuple(a[f'teacher_{g}_{j}'] for j in range(2));mods[NAME,g]=tuple(a[f'{NAME}_{g}_{j}'] for j in range(2))
 for ci,c in enumerate(R.CF):
  f,s,r=R.frozen(m,c,q);out=r.copy();n_events=0;rel=np.zeros(len(f),'i1')
  if active:
   for i in range(0,len(f),CHUNK):
    ix=np.arange(i,min(i+CHUNK,len(f)));z=A.make(q,gap,f,s,r,ix);p,_=A.predict(z,NAME,teachers,mods);out[ix]=R.choose(z,p,[1e9,gates[NAME][1]]);rel[ix]=z['rel'];n_events+=len(z['x'])
  parity=0
  if m>1:
   with np.load(P/f'decisions_{m}.npz') as a:
    for kind,ix in zip(['initial','wide'],A.choose_indices(m,ci,len(f))[1:]):
     exp=r[ix].copy();k=c+'_'+kind+'_'+NAME+'_profit';loc=np.searchsorted(ix,a[k+'_ix']);exp[loc]=a[k+'_r'];np.testing.assert_array_equal(out[ix],exp);parity+=len(ix)
  diff=out!=r;sv[c+'_ix']=np.flatnonzero(diff);sv[c+'_r']=out[diff];qa.append(dict(month=m,config=c,n=len(f),active=int(active),events=n_events,parity=parity,changes=int(diff.sum())))
  for lat in R.LAT:
   b,bk=R.grade(q,gap,f,s,r,lat);v,k=R.grade(q,gap,f,s,out,lat);cm=bk&k;d=v-b;rows.append(dict(month=m,config=c,lat=lat,n=len(f),base_known=int(bk.sum()),known=int(k.sum()),base_cash=int(b[bk].sum()),cash=int(v[k].sum()),delta=int(d[cm].sum()),sup_delta=int(d[cm&(rel>0)].sum()),inf_delta=int(d[cm&(rel<0)].sum()),lost=int((bk&~k).sum()),new=int((~bk&k).sum()),changes=int(diff.sum()),rescue=int((cm&(b<=0)&(v>0)).sum()),damage=int((cm&(b>0)&(v<=0)).sum()),early=int((diff&(out<r)).sum()),later=int((diff&(out>r)).sum()),early_delta=int(d[cm&diff&(out<r)].sum()),later_delta=int(d[cm&diff&(out>r)].sum()),wins=int((k&(v>0)).sum()),base_wins=int((bk&(b>0)).sum())))
  print(m,c,len(f),int(diff.sum()),flush=True)
 for name,data in [('score',rows),('qa',qa)]:pd.DataFrame(data).to_csv(D/f'{name}_{m}.csv',index=False)
 np.savez_compressed(D/f'changes_{m}.npz',**sv);files=[D/f'score_{m}.csv',D/f'qa_{m}.csv',D/f'changes_{m}.npz'];(D/f'complete_{m}.json').write_text(json.dumps({p.name:R.sha(p) for p in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
