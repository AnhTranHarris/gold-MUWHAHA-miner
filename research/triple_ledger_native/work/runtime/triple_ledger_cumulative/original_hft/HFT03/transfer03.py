import preserve03 as P
import refine03 as B
import run03 as A
import numpy as np,pandas as pd,json,sys,hashlib
D=A.D;V,H,R=A.V,A.H,A.R
# Freeze the two promising individual specialists; combine their *decision rows*, not their
# retrospectively realized requests. Fourth blocks exclude all earlier HFT03 blocks.
def blocks(q,f,m,ci):
 b=q['t'][f]//1800000;old=set(np.r_[A.block(q,f,m,ci,'initial')[1],A.block(q,f,m,ci,'wide')[1],P.newblocks(q,f,m,ci)[1]]);u,n=np.unique(b,return_counts=True);chosen=[];total=0
 for j in np.random.default_rng(773031+m*17+ci).permutation(len(u)):
  if u[j] in old:continue
  chosen.append(u[j]);total+=n[j]
  if total>=(3000 if ci==0 else 700):break
 return np.flatnonzero(np.isin(b,chosen)),np.array(chosen)
def run(m,ci,stage):
 q=R.raw(m);g=V.gap(q);tc,vc,co=P.load(m);c=R.CF[ci];f,s,r=V.read(m,c,q,g);ix,bs=blocks(q,f,m,ci) if stage=='fourth' else P.newblocks(q,f,m,ci);z=V.make(q,f,s,r,ix,True);ex0=np.load(D/f'preserve_model_{m}.npz');ex={g:ex0[str(g)] for g in range(4)};gate=json.loads((D/f'preserve_gate_{m}.json').read_text());pred=P.predict(q,z,tc,vc,co,ex);pos=z['x'][:,0]>0;pp=tuple(np.ascontiguousarray(np.where(pos,pred['ledger'][j],pred['protected'][j])) for j in range(2));out={'reference':z['r']};
 for name,mode,pr,th in [('ledger_profit',2,pred['ledger'],[gate['ledger_profit']]*4),('protected_loss',1,pred['protected'],[gate['protected_loss']]*4),('mixed',3,pp,[gate['protected_loss'],gate['ledger_profit']]*2)]:out[name],_=B.replay(q,z,pr,th,mode)
 if stage=='same' and ci==0:
  aa=np.load(D/f'preserve_req_{m}_{ci}_new.npz');np.testing.assert_array_equal(ix,aa['ix']);
  for k in ['ledger_profit','protected_loss']:np.testing.assert_array_equal(out[k],aa[k])
 rows=[];tiers=[];base,bk=R.grade(q,g,z['f'],z['s'],z['r'],0)
 for name,rr in out.items():
  for l in V.LAT:rows.append(dict(month=m,config=c,stage=stage,policy=name,lat=l,changed=int((rr!=z['r']).sum()),**H.score(q,g,z,rr,l)))
  cash,kn=R.grade(q,g,z['f'],z['s'],rr,0);common=kn&bk;tiers.append(dict(month=m,config=c,stage=stage,policy=name,n=len(rr),large=int((kn&(cash>=200)).sum()),large_lost=int((common&(base>=200)&(cash<200)).sum()),large_gained=int((common&(base<200)&(cash>=200)).sum()),losses=int((kn&(cash<=0)).sum()),grossloss=int(cash[kn&(cash<=0)].sum()),grosswin=int(cash[kn&(cash>0)].sum())))
 tag=f'{m}_{ci}_{stage}';pd.DataFrame(rows).to_csv(D/f'transfer_score_{tag}.csv',index=False);pd.DataFrame(tiers).to_csv(D/f'transfer_tiers_{tag}.csv',index=False);np.savez_compressed(D/f'transfer_req_{tag}.npz',ix=ix,blocks=bs,**out);(D/f'transfer_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),events=len(z['x']),sha=hashlib.sha256((D/f'transfer_req_{tag}.npz').read_bytes()).hexdigest())));print('TRANSFER',tag,len(ix),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
