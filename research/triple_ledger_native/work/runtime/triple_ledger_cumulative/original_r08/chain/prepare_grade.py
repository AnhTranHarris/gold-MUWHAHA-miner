"""Exact real-quote branch receipts -> causal opportunity-chain context and paired multi-horizon labels.
No future rows or settlement fields enter context; branch outcomes only in matured labels.
"""
from pathlib import Path
import ctypes as C, numpy as np, json, hashlib, csv, struct, sys, pandas as pd
D=Path(__file__).resolve().parent; P=Path('/mnt/data/R08_H3R_20261201'); R=Path('/tmp/hg_integrated/root'); Q=Path('/tmp/hg_entryfix/raw/month07.bin')
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(Q)=='2dead821ea2cca9089715c36bc6b06e8fe4fa3eefd7f13b1a0535ae5f5574bc8'
q=np.memmap(Q,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r'); t=q['t'];reserve=np.ascontiguousarray(np.load(R/'plerci_seq/chain_table_07.npz')['reserve'],'f4');cal=pd.read_csv(R/'plerci/shock_cal_07.csv').iloc[0];buffer=float(cal.gap_buffer)
lib=C.CDLL(sys.argv[1]);I=C.c_int;V=C.c_void_p;L=C.c_int64;F=C.c_double
lib.oc_features.argtypes=[V,V,V,V,I,I,I,I,F,F,F,I,V,F,V];lib.oc_features.restype=None
lib.oc_clear.restype=None;lib.oc_add.argtypes=[I]*4+[L]*3+[V]*2;lib.oc_add.restype=I;lib.oc_choose.argtypes=[I,I,L,V,I,F,I,V];lib.oc_choose.restype=I
def ptr(a):return a.ctypes.data
def real(x):return struct.unpack('d',struct.pack('q',x))[0]
def cx(f,s,o,r):
 i,j=r['target'];z=r['capture']['snapshot'];x=np.empty(44,'f4');lib.oc_features(ptr(q),ptr(f),ptr(s),ptr(o),len(f),j,i,r['side'],real(z[18]),real(z[19]),real(z[20]),z[14],ptr(reserve),buffer,ptr(x));return x

def ref(f,s,o,r):
 i,j=r['target'];now=t[j];side=r['side'];past=f<j;ad=past&(o[:,0]==1);cl=ad&(o[:,1]>=f)&(o[:,1]<=j);jend=np.where(cl,o[:,1],j);end=t[jend];arr=[]
 for w in (7000,14000,45000,180000):
  start=now-w;a=past&(t[f]>=start);n=int(a.sum());closed=cl&(end>=start);k=closed.sum();occ=np.maximum(0,end-np.maximum(start,t[f]))[ad].sum();arr.extend([np.tanh(n/8),((o[:,0]==2)&a).sum()/max(1,n),(np.isin(o[:,0],[3,4])&a).sum()/max(1,n),((s!=side)&a).sum()/max(1,n),np.tanh(k/5),np.tanh(o[closed,5].sum()/100/max(1,k)),np.tanh(occ/w),np.tanh(min(w,now-t[f[past][-1]])/w if past.any() else 1)])
 ix=np.flatnonzero(cl);ix=ix[np.lexsort((ix,o[ix,1]))][-3:];v=o[ix,5]//np.maximum(1,o[ix,16]);code=0
 for k in v:code=code*3+(2 if k>0 else 1 if k<0 else 0)
 neg=np.maximum(0,-v).sum();b=0 if neg==0 else 1 if neg<=50 else 2 if neg<=200 else 3;extra=reserve[4*code+b];snap=r['capture']['snapshot'];bal,eq,margin=map(real,snap[18:21]);units=snap[14];need=(q[j]['a']/500+q[j]['a']-q[j]['b']+2)/100;spare=min(bal,eq)/(100*units)-need;op=ad&~cl;capacity=0 if bal<=0 else 1 if bal<100100 else min(6,3+int(bal/10000000));arr.extend([code/26,b/3,np.tanh(o[ix,5].sum()/300),np.tanh(extra/10),np.tanh(spare/20),np.tanh((spare-buffer-extra)/20),capacity/6,op.sum()/6,np.tanh((np.where(s[op]==side,1,-1)*o[op,16]).sum()/3),np.tanh((eq-margin)/10000),np.tanh(np.log1p(max(0,bal/100))/5),np.tanh((now-t[f[i]])/10000)])
 return np.array(arr,'f4')

def marked(f,s,o,j):
 ad=(o[:,0]==1)&(f<=j);closed=ad&(o[:,1]>=f)&(o[:,1]<=j);op=ad&~closed
 return int(o[closed,5].sum()+np.sum(o[op,16]*np.where(s[op],q['b'][f[op]]-q['a'][j]-2,q['b'][j]-q['a'][f[op]]-2)))

def load(d,r,b):
 z=np.load(d/(b['name']+'.npz'),allow_pickle=False);f,s,o,st,diag=[np.ascontiguousarray(z[k]) for k in ['f','s','o','state','diag']];u=o[:,14]>0;j=o[u,1];v=o[u,5];assert len(j)==b['closed'] and (j>=f[u]).all() and (j<=r['last_quote']).all();assert np.array_equal(v,o[u,16]*np.where(s[u],q['b'][f[u]]-q['a'][j]-2,q['b'][j]-q['a'][f[u]]-2));assert v.sum()==b['net_cents']==round(st[0]-r['capital']*100);assert -v[v<0].sum()==b['gross_loss_cents'] and v[v>0].sum()==b['gross_profit_cents'];assert sha(d/(b['name']+'_episodes.bin'))==b['episode_sha256'];return f,s,o,st,diag

def rows():
 g=json.loads((P/'grade_receipt.json').read_text());ids=set(g['accepted_discovery']+g['accepted_evaluation']);out=[];checks=0;mut=0;hor=0
 for root,scenario,plan in [(P,'nominal', [x for x in json.loads((P/'plan.json').read_text()) if x['id'] in ids]),(D,'mixed100',json.loads((D/'plan.json').read_text()))]:
  for p in sorted(plan,key=lambda x:x['start']):
   d=root/'evidence'/p['id'];r=json.loads((d/'receipt.json').read_text());assert r['source_pin']=='2dead821ea2cca9089715c36bc6b06e8fe4fa3eefd7f13b1a0535ae5f5574bc8';r.update(id=p['id'],partition=p['partition'],scenario=scenario)
   f,s,o,st,diag=load(d,r,r['base']);cap=load(d,r,r['capture']);assert all(np.array_equal(a,b) for a,b in zip((f,s,o,st,diag),cap));i,j=r['target'];assert t[j]==r['target_time'];checks+=2
   v=cx(f,s,o,r);np.testing.assert_allclose(v,ref(f,s,o,r),rtol=2e-6,atol=2e-6);future=o.copy();future[f>=j]=0;notclosed=(f<j)&(o[:,0]==1)&(o[:,1]>j);future[notclosed,1]=j+1;future[notclosed,5]=987654321;future[notclosed,14]=0;assert np.array_equal(v,cx(f,s,future,r));mut+=1
   x=np.r_[r['features'],v].astype('f4');outcomes=[]
   for b in r['branches']:
    ff,ss,a,_,_=load(d,r,b);checks+=1;assert np.array_equal(f,ff) and np.array_equal(s,ss);assert b['snapshot']==r['capture']['snapshot'] and b['features']==r['features'];settled=(o[:,14]>0)&(o[:,1]<j);assert np.array_equal(a[settled],o[settled]);assert np.array_equal(a[f<j,0],o[f<j,0]);u=o[:,14]>0;w=a[:,14]>0;other=np.arange(len(o))!=i;new=w&~u&other;removed=u&~w&other;shared=w&u&other;lo=min(a[i,1],o[i,1]);hi=max(a[i,1],o[i,1]);inside=(f>lo)&(f<hi);direct=int(a[i,5]-o[i,5]);released=int(a[new&inside,5].sum());later=int(a[new&~inside,5].sum());displaced=-int(o[removed,5].sum());sharednet=int((a[shared,5]-o[shared,5]).sum());net=direct+released+later+displaced+sharednet;assert net==b['net_delta_cents'];assert direct==b['target_delta_cents'];ys=[]
    for h in (30000,90000,180000):
     k=int(np.searchsorted(t,r['target_time']+h,'right')-1);assert k<=r['last_quote'],(p['id'],h);ys.append(marked(f,s,a,k)-marked(f,s,o,k));hor+=1
    y=[direct,released,later,displaced,sharednet,b['gross_loss_avoided_cents'],*ys,net];outcomes.append(dict(policy=b['variant'],y=y))
   out.append(dict(id=p['id'],cluster=int(p['id'][1:]),partition=p['partition'],scenario=scenario,decision=r['target_time'],mature=r['end_time'],side=r['side'],group=r['capture']['snapshot'][11],risk=r['loss_weight'],features=x.tolist(),outcomes=outcomes,baseline_net=r['base']['net_cents'],baseline_loss=r['base']['gross_loss_cents'],first_quote=r['first_quote'],last_quote=r['last_quote']))
 (D/'evidence_features.json').write_text(json.dumps(out,separators=(',',':')));(D/'verification.json').write_text(json.dumps(dict(native_receipt_checks=checks,prefix_reference=mut,future_mutation=mut,horizon_checks=hor,quote_sha256=sha(Q),reserve_sha256=sha(R/'plerci_seq/chain_table_07.npz'),calibration_sha256=sha(R/'plerci/shock_cal_07.csv'),buffer=buffer),indent=2));return out

def add(r,a,book):
 x=np.ascontiguousarray(r['features'],'f4');y=np.ascontiguousarray(a['y'],'f8');assert lib.oc_add(book,r['side'],a['policy'],r['group'],r['decision'],r['mature'],r['cluster'],ptr(x),ptr(y))==1

def choose(r,mode,now=None):
 x=np.array(r['features'],'f4');out=np.zeros(15,'f8');a=lib.oc_choose(r['side'],r['group'],r['decision'] if now is None else now,ptr(x),mode,r['risk'],0,ptr(out));assert a in (0,7,9,10);return a,out.tolist()

def grade(data):
 grades=[];decisions=[];tests=0
 for train_scenario,eval_scenario in [('nominal','nominal'),('nominal','mixed100'),('mixed100','mixed100')]:
  train=sorted([r for r in data if r['partition']=='discovery' and r['scenario']==train_scenario],key=lambda r:r['decision']);test=sorted([r for r in data if r['partition']=='evaluation' and r['scenario']==eval_scenario],key=lambda r:r['decision']);assert max(r['mature'] for r in train)<min(r['decision'] for r in test)
  for mode in (1,2,3,4):
   lib.oc_clear();counts=[0,0];before=choose(train[0],mode);add(train[0],train[0]['outcomes'][1],0);assert choose(train[0],mode)==before and choose(train[0],mode,train[0]['mature'])==before;tests+=2;lib.oc_clear()
   samples=[]
   for r in train:
    actual=(7,9,10)[counts[r['side']]%3];counts[r['side']]+=1
    for a in r['outcomes']:add(r,a,0 if a['policy']==actual else 1);samples.append(dict(r,book=0 if a['policy']==actual else 1,action=a['policy'],y=a['y']))
   if train_scenario==eval_scenario and mode==1:(D/f'frozen_{train_scenario}.json').write_text(json.dumps(samples,separators=(',',':')))
   for adapt in (False,True):
    if adapt and train_scenario!=eval_scenario:continue
    # Reload frozen samples for every ablation, then permit only matured prior-window feedback.
    lib.oc_clear()
    for r in samples:add(r,dict(policy=r['action'],y=r['y']),r['book'])
    rr=[]
    for r in test:
     a,est=choose(r,mode);y=next((b['y'] for b in r['outcomes'] if b['policy']==a),[0]*10);d=dict(train=train_scenario,evaluation=eval_scenario,mode=mode,adaptive=adapt,id=r['id'],side=r['side'],policy=a,net=y[9],loss=y[5],target=y[0],downstream=sum(y[1:5]),predictions=est);rr.append(d);decisions.append(d)
     if adapt and train_scenario==eval_scenario:
      for b in r['outcomes']:add(r,b,0 if b['policy']==a else 1)
    grades.append(dict(train=train_scenario,evaluation=eval_scenario,mode=mode,adaptive=adapt,windows=len(rr),active=sum(v['policy']!=0 for v in rr),net=sum(v['net'] for v in rr),loss=sum(v['loss'] for v in rr),target=sum(v['target'] for v in rr),downstream=sum(v['downstream'] for v in rr)))
 with (D/'grades.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(grades[0]));w.writeheader();w.writerows(grades)
 (D/'decisions.json').write_text(json.dumps(decisions,separators=(',',':')));print('maturity checks',tests);print(*grades,sep='\n')
if __name__=='__main__':grade(rows())
