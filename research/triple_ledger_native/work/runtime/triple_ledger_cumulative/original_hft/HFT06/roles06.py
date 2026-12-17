import progress06 as P,run06 as A,numpy as np,pandas as pd,sys,json
D,R,V=A.D,A.R,A.V

def allocation(q,f,m,ci,stage):
 if stage==2:return A.alloc(q,f,m,ci,2)
 # New chronological blocks; never touch prior HFT04/05 or any HFT06 R99 evaluation blocks.
 b=q['t'][f]//1800000;pool=np.arange(len(f));used=[]
 if ci==0:
  for folder,pat in [('HFT04/window',f'req_{m}_0_*.npz'),('HFT05',f'req_{m}_0_*.npz'),('HFT05',f'proposal_req_{m}_*.npz'),('HFT06',f'req_{m}_0_*.npz'),('HFT06',f'progress_req_{m}_0_*.npz')]:
   for p in (D.parent/folder).glob(pat):
    with np.load(p) as z:
     if 'ix' in z:used.extend(np.unique(b[z['ix']]).tolist())
  pool=pool[~np.isin(b,used)]
 # other schedules may overlap entry timestamps; report as schedule transfer, not independent time sample.
 return A.B.pick(q,f,pool,3000,m+60660+ci*100)

def run(m,ci,stage,chosen=None):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[ci],q,g);ix=allocation(q,f,m,ci,stage);z=A.prepare(q,f,s,r,ix);mod=np.load(D/f'progress_model_{m}.npz');tc=mod['teacher'];p={i:P.apply(z,P.predict(z,tc,mod[f'{i}_co'],mod[f'{i}_ti'],i),mod[f'{i}_tab']) for i in (0,2)};rp=A.predref(z,tc,mod['rc']);gate=json.loads((D/f'progress_gate_{m}.json').read_text());rows=[];out={'ix':ix};qa=0
 for nm,ki,mode in P.MODES:
  for role in (0,1):
   name=nm+('_profit' if role else '_recovery')
   if chosen and name not in chosen:continue
   gg=gate[nm].copy();gg[(1-role)*2:(1-role)*2+2]=[1e6,1.1];o=P.replay(q,z,p[ki],rp,gg,mode);ss=A.score(q,z,o);rows.extend(dict(policy=name,**x) for x in ss);out[name]=o['req'];out[name+'_act']=o['act'];out[name+'_progress']=o['progress'];req=o['req'];tr=req>=0;rt=np.where(tr,q['t'][np.maximum(req,0)],q['t'][z['f']]-req-1);start=np.where(tr,req+1,np.searchsorted(q['t'],rt,side='right'))
   for li,l in enumerate(A.LAT):
    e=np.maximum(start,np.searchsorted(q['t'],rt+l));ee=np.minimum(e,len(q)-1);age=q['t'][ee]-q['t'][z['f']];ok=(e<len(q))&(g[ee]==g[z['f']])&(age<30000);v=np.where(z['s']==0,q['b'][ee]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][ee]-2);assert ss[li]['known']==ok.sum() and ss[li]['cash']==v[ok].sum();qa+=1
 tag=f'{m}_{ci}_{stage}';pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage).to_csv(D/f'roles_score_{tag}.csv',index=False);np.savez_compressed(D/f'roles_req_{tag}.npz',**out);(D/f'roles_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),checks=qa,sha=R.sha(D/f'roles_req_{tag}.npz'))));print('ROLE',tag,len(ix),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4:] or None)
