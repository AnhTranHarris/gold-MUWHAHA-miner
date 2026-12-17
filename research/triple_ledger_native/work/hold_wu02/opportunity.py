"""Third widening pass, selected-action policy calibration. An opportunity head
learns whether *any* eligible contract can improve without target damage;
separate heads learn whether the previously frozen model's top alternative
actually does so. Fit only on earlier out-of-fit proposals (nested walk-forward)."""
from train import *
def hold_proposal(m):
 d=hold_read(m);a=d['a'];p=np.load(D/f'hold_predictions_m{m:02}.npz')['p'];x=[];b=[];op=[];good=[];damage=[];proposal=[]
 for s,e,f in zip(d['st'],d['end'],d['base']):
  ix=np.arange(s,e);ix=ix[ix!=f]
  # fixed, outcome-independent ranking; alternative probability still must be
  # screened on earlier out-of-fit selected-action outcomes.
  j=ix[np.argmax(p[ix,0]-100*p[ix,2])];v=p[ix];x.append(np.r_[d['X'][j],p[j],v.mean(0),v.std(0),np.quantile(v,[.1,.5,.9],axis=0).ravel(),len(ix)])
  admissible=(d['Y'][ix]>=25)&~d['zone'][ix];op.append(admissible.any());good.append(d['Y'][j]>=25 and not d['zone'][j]);damage.append(d['det'][j]);proposal.append(j);b.append(f)
 return dict(d=d,X=np.asarray(x,'f4'),op=np.array(op),good=np.array(good),damage=np.array(damage),proposal=np.array(proposal),base=np.array(b))
def ef(m):
 d=entry_read(m);idx=np.flatnonzero(d['matched']);b=d['base'][idx];v=np.load(D/f'directional_predictions_m{m:02}.npz');s=v['side'];r=np.arange(len(idx));p=s[r,b];a=s[r,1-b];t=d['teacher'][idx,:,0];y=t[r,1-b];base=t[r,b];X=np.column_stack([d['X'][idx],b,p,a,a-p,v['pair']]).astype('f4')
 return dict(d=d,idx=idx,base=b,proposal=1-b,X=X,op=(y>=150)&(y>base),good=(y>=150)&(y-base>=25),damage=((base>=150)&((y<150)|(y-base<=-25))))
def fit(records):
 X=np.concatenate([d['X'] for d in records]);w=None
 if 'identity' in records[0]['d'].get('a',{}):
  w=[]
  for d in records:
   _,i,c=np.unique(d['d']['a']['identity'][d['base'],0],return_counts=True,return_inverse=True);w.extend(1/c[i])
  w=np.array(w);w/=w.mean()
 return {k:classifier(X,np.concatenate([d[k] for d in records]),w) for k in ('op','good','damage')}
def evaluate(m,d,model,hold):
 X=d['X'];p=np.column_stack([pred(model[k],X) for k in ('op','good','damage')]);o,g,l=p.T
 gates=[(o>=.5)&(g>=.5),(o>=.55)&(g>=.55)&(l<=.20)&(g>=2*l),(o>=.65)&(g>=.65)&(l<=.1)&(g>=3*l)]
 y={}
 for key,u in zip(('opportunity_only','cooperative_selected_action','strict_damage_budget'),gates):
  ch=np.where(u,d['proposal'],d['base']);y[key]=summary(d['d'],ch) if hold else esummary(d['d'],d['idx'],d['base'],ch)
 y['oracle_possible_count']=int(d['op'].sum());y['frozen_proposal_good_count']=int(d['good'].sum());y['frozen_proposal_damage_count']=int(d['damage'].sum())
 np.savez_compressed(D/f'{"hold" if hold else "entry"}_meta_prediction_m{m:02}.npz',p=p,base=d['base'],proposal=d['proposal'],gates=np.stack(gates))
 return y
if __name__=='__main__':
 result={};ep=[];hp=[]
 for m in range(2,7):
  e=ef(m);r={}
  if ep:
   mod=fit(ep);r['entry']=evaluate(m,e,mod,False);joblib.dump(mod,D/f'entry_meta_model_m{m:02}.joblib',compress=3)
  ep.append(e)
  if m>=3:
   h=hold_proposal(m)
   if hp:
    mod=fit(hp);r['hold']=evaluate(m,h,mod,True);joblib.dump(mod,D/f'hold_meta_model_m{m:02}.joblib',compress=3)
   # compact the previously scored context; original action rows remain on disk.
   h['d']=dict(a=dict(identity=h['d']['a']['identity']));hp.append(h)
  result[m]=r;(D/'opportunity_results.json').write_text(json.dumps(result,indent=2)+'\n');print(m,json.dumps(r),flush=True)
