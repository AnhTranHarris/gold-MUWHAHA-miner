import persistence07 as S,run07 as A,numpy as np,pandas as pd,json,sys
D,R,V,P,B=A.D,A.R,A.V,A.P,A.B

def run(m,ci=0):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[ci],q,g);b=q['t'][f]//1800000;used=np.concatenate([A.alloc(q,f,m,ci,j) for j in range(3)]) if ci==0 else np.empty(0,'i8');
 if ci!=0:
  for path in (D.parent/'HFT03').glob(f'transfer_req_{m}_{ci}_*.npz'):
   with np.load(path) as z:
    if 'ix' in z:used=np.concatenate([used,z['ix']])
 pool=np.flatnonzero(~np.isin(b,np.unique(b[used])));ix=B.pick(q,f,pool,3500 if ci==0 else 1000,70740+m+100*ci);assert not np.intersect1d(ix,used).size;pre=A.prefix(q);mod=np.load(D/f'model_{m}.npz');tc=mod['teacher'];model=np.load(D/f'persist_model_{m}.npz');gate=json.loads((D/f'persist_gate_{m}.json').read_text());og=json.loads((D/f'gate_{m}.json').read_text());old=np.load(P.D/f'model_{m}.npz');rows=[];out={'ix':ix};qa=0;events=0
 # No online memory in these competitors: chronological slices give identical decisions; keep all complete selected blocks.
 chunks=np.array_split(ix,max(1,int(np.ceil(len(ix)/1200))));records={}
 for xx in chunks:
  z=A.prepare(q,f,s,r,xx,pre);events+=len(z['x']);p,rp=A.predict(z,tc,mod['2_co'],mod['2_ref'],2);p=A.apply(z,p,mod['2_tab']);pp=S.apply(z,S.predict(z,tc,model['co']),model['tab']);p2=p.copy();p2[:,:,1]=pp@np.array([.45,.35,.20],'f4');p2=np.ascontiguousarray(p2);del pp
  for nm,pr,gg,mode,fn in [('persist',p2,gate['4'],4,S.replay),('persist_fixed_profit',p2,[1e6,1.1,.30,.35],4,S.replay),('prior_ledger',p,og['ledger'],0,A.replay)]:
   o=fn(q,z,pr,rp,gg,mode);rows.extend(dict(policy=nm,**x) for x in P.score(q,z,o));records.setdefault(nm,[]).append(o['req']);records.setdefault(nm+'_act',[]).append(o['act']);records.setdefault(nm+'_progress',[]).append(o['progress']);qa+=A.grade(q,g,z,o)
  op=P.predict(z,old['teacher'],old['co2'],2);rr=P.predref(z,old['teacher'],old['refco']);o=A.CH.fast_replay(q,z,op,.30,.35,5,refpred=rr);rows.extend(dict(policy='HFT06_fixed',**x) for x in P.score(q,z,o));records.setdefault('HFT06_fixed',[]).append(o['req']);qa+=A.grade(q,g,z,o);del z,p,p2,op
 for k,v in records.items():out[k]=np.concatenate(v)
 tab=pd.DataFrame(rows);agg={x:('max' if x=='maxfill' else 'sum') for x in tab.columns if x not in ('policy','lat')};tab=tab.groupby(['policy','lat'],as_index=False).agg(agg);tag=f'{m}_{ci}_3';tab.assign(month=m,ci=ci,stage=3).to_csv(D/f'widen_score_{tag}.csv',index=False);np.savez_compressed(D/f'widen_req_{tag}.npz',**out);(D/f'widen_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),events=events,checks=qa,sha=R.sha(D/f'widen_req_{tag}.npz'))));print('WIDEN',tag,len(ix),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 0)
