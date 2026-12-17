from research import *
# Cycle D: competing economic heads conditioned on a prior profitable mark.
# This is a distinct conditional reversal/recovery distribution, not another trailing distance.
def eligible(d):return (d.X[:,3]>0)&(d.X[:,5]>.02)&(d.X[:,1]>=.5)&(d.X[:,9]==0)
def train(d,m):
 y=d.base[d.i]<0;good=eligible(d)&d.train;heads=[];cols=variants['C'];worst=d.gain.min(1);loss=d.loss.mean(1)
 for s in (0,1):
  ix=np.flatnonzero(good&(d.side==s));ix=ix[::max(1,(len(ix)+180000-1)//180000)];X=d.features(ix,cols);z=y[ix];params=dict(n_estimators=58,max_depth=6,num_leaves=25,min_child_samples=180,learning_rate=.06,n_jobs=2,verbosity=-1,random_state=105,force_col_wise=True)
  h=lgb.LGBMClassifier(**params);h.fit(X,z);hs=[h.booster_]
  for mask,target in [(z,worst),(~z,worst),(z,loss)]:
   h=lgb.LGBMRegressor(**params);h.fit(X[mask],np.clip(target[ix[mask]],-30,30));hs.append(h.booster_)
  for k,h in enumerate(hs):h.save_model(str(OUT/f'D_m{m:02}_s{s}_h{k}.txt'))
  heads.append(hs)
 return heads

def score(d,heads):
 out=np.zeros((d.n,4),'f4');e=eligible(d)
 for s in (0,1):
  ii=np.flatnonzero(e&(d.side==s))
  for b in range(0,len(ii),100000):
   ix=ii[b:b+100000];X=d.features(ix,variants['C']);out[ix]=np.column_stack([h.predict(X,num_threads=2) for h in heads[s]])
 p=out[:,0];g=p*out[:,1]+(1-p)*out[:,2];loss=p*out[:,3];return e,p,g,loss

def act(s,g):
 e,p,robust,loss=s;threshold,credit,minimum,prob=g;return e&(p>=prob)&(loss>minimum)&(robust+credit*loss>threshold)

def run(m):
 path=OUT/f'D_m{m:02}.json'
 if path.exists():return
 tr=Data(m-1);te=Data(m);h=train(tr,m);p=score(tr,h);cal=[];best=None;rank=0
 for g in [(r,c,l,p) for r in (.02,.10,.25) for c in (0.,.5,1.5) for l in (.02,.10) for p in (.25,.5)]:
  r=grade(tr,act(p,g),tr.cal)
  cal.append(dict(gate=g,**r));k=min(r['loss_avoided_cents']);n=min(r['net_delta_cents'])
  if r['unknown']==0 and r['changed']>=15 and k>0 and n>=0 and k>rank:rank=k;best=g
 del tr,p;gc.collect();sc=score(te,h);r,w=grade(te,act(sc,best) if best else np.zeros(te.n,bool),keep=True);np.savez_compressed(OUT/f'D_m{m:02}_witness.npz',**w);path.write_text(json.dumps(dict(month=m,variant='D',prior_month=m-1,gate=best,grade=r,calibration=cal,base_net_cents=int(te.base.sum()),base_loss_cents=int(-te.base[te.base<0].sum()),anchors=te.N,trace_rows=te.n,filled=int((te.o[:,14]>0).sum())),indent=2));print('GRADE',m,'D',best,r,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
