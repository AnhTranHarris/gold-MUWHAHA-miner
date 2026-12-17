import os,sys,pathlib,hashlib,json
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'HybridGate_ENTRY_FREEZE_V21_20261128'));from load_entries import load_entries,Q
RAW=pathlib.Path(os.getenv('RAW_DIR','/tmp/aovl16/raw'))
def run(m):
 for fn in [f'completed_{m}.json',f'memory_completed_{m}.json']:
  for p,h in json.loads((D/fn).read_text()).items():assert hashlib.file_digest(open(D/p,'rb'),'sha256').hexdigest()==h,p
 q=np.memmap(RAW/f'month{m:02}.bin',dtype=Q,mode='r');t=q['t'];bad=np.flatnonzero(np.diff(t)>2000)+1;z=np.load(D/f'decisions_{m}.npz');a=np.load(D/f'memory_decisions_{m}.npz');score=pd.concat([pd.read_csv(D/f'month_{m}.csv'),pd.read_csv(D/f'memory_{m}.csv')]);rows=[]
 for c in ['R99 broad','R64 balanced','R61 broad']:
  entries=load_entries(m,c);f=entries['fill_ordinal'];s=entries['side'];assert np.array_equal(t[f],entries['fill_ms']);ref=z[c+'__reference'];
  def grade(r,lat):
   j=f.astype('i8')+r;rr=np.clip(j,0,len(q)-1);k=j+1
   if lat:k=np.maximum(k,np.searchsorted(t,t[rr]+lat,side='left'))
   ee=np.clip(k,0,len(q)-1);known=(r>0)&(k<len(q))&(t[ee]-t[f]<=30000)&(np.searchsorted(bad,ee,side='right')==np.searchsorted(bad,f,side='right'));v=np.where(s==0,q['b'][ee].astype('i8')-q['a'][f]-2,q['b'][f].astype('i8')-q['a'][ee]-2);return v,known
  v,bk=grade(ref,0);vs,bs=grade(ref,250)
  for _,row in score[(score.config==c)].iterrows():
   p=row.policy;k=c+'__'+p;rq=(a[k] if k in a else z[k]);w,kk=grade(rq,0);ws,ks=grade(rq,250);mask=np.ones(len(f),bool) if row.side==-1 else s==row.side;common=mask&bk&kk;sc=mask&bs&ks;known=mask&kk;ss=mask&ks;metrics=dict(n=mask.sum(),known=known.sum(),wins=(known&(w>0)).sum(),net=w[known].sum(),common=common.sum(),delta=(w[common]-v[common]).sum(),new_unknown=(mask&bk&~kk).sum(),new_known=(mask&~bk&kk).sum(),loss2=(known&(w<=-200)).sum(),loss5=(known&(w<=-500)).sum(),stress_delta=(ws[sc]-vs[sc]).sum(),stress_known=ss.sum(),stress_net=ws[ss].sum());
   if k in a:metrics.update(harvest=(mask&(rq!=ref)).sum(),runner=0)
   else:
    kind=z[k+'__kind'];metrics.update(harvest=(mask&(kind==1)).sum(),runner=(mask&(kind==2)).sum())
   for fld,val in metrics.items():assert val==row[fld],(m,c,p,row.side,fld,val,row[fld])
   rows.append(dict(month=m,config=c,policy=p,side=row.side,metrics=len(metrics)))
 pd.DataFrame(rows).to_csv(D/f'verify_{m}.csv',index=False);print(m,len(rows),flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
