"""Paired-market conditional target specialist with canonical direction
learning. Train conditional discrimination separate from absolute zone
reachability and both-hit protection; integrated shadow only."""
import protect as p
from protect import *
from reference_risk import xf
import lightgbm as lgb
from scipy.special import expit
NAMES=['parent','wu05_credible','conditional_tree_2x_conflict','conditional_offset_2x_conflict','conditional_coop_2x_conflict','conditional_coop_1x_conflict','conditional_coop_2x_all','conditional_guard_wu05_2x']
def compute(a,z,d):
 b=a['base'];side=np.clip(b,0,1);n=len(b);row=np.arange(n);ids=a['ids'];clock=a['clock'];month=a['month'];conf=z['conf'];role=z['role'];ok=z['actual_ok'];obs=z['observation'];valid=np.isin(b,[0,1])
 cash=a['cash'][:,:,-1,0];buy=cash[:,0];sell=cash[:,1];bh=buy>=150;sh=sell>=150;exclusive=bh^sh;both=bh&sh
 label=(bh&~sh).astype('i4');bothlabel=(buy>sell).astype('i4')
 # Prior joint distribution relative to parent -> canonical BUY probability.
 # Actual observed cash is never mirrored; only paired virtual teacher.
 joint=z['p'][:,3,0].reshape(n,5,5);res=z['risk'][:,3,0,-1,0];harm=z['risk'][:,3,0,-1,1];pe=res+harm;pb=joint[:,:4,:4].sum((1,2))
 parent_buy=np.where(side==0,harm,res)/(pe+1e-9);bp=np.where(side==0,z['cond_both'][:,3,0],z['cond_both'][:,3,1])
 dp=d['pred'][:,4];# direct ensemble conditional decisive probability: conservative prior
 dp0=np.where(side==0,dp[:,1],dp[:,0])/(dp[:,0]+dp[:,1]+1e-9)
 prior=np.clip(.6*parent_buy+.4*dp0,.002,.998)
 # Canonical side contrasts of all recipient-origin forecasts, native path
 # teachers and independent R99 proposal margins. Full native block projection
 # retained as contextual correction, not removed or used as target.
 roll=a['roll'].reshape(n,3,3,2,3,4);rd=(roll[:,:,:,0]-roll[:,:,:,1]).reshape(n,-1)
 raw=a['raw'];rd0=np.column_stack([raw[:,0]-raw[:,1],raw[:,2]-raw[:,3],raw[:,4]-raw[:,5]])
 pp=(a['P'][:,0]-a['P'][:,1]).reshape(n,-1);delta=a['A'][:,0]-a['A'][:,1]
 x0=np.column_stack([rd0,rd,pp,delta,a['loss'][:,0]-a['loss'][:,1],a['geom'],a['ctx'][:,1:],prior,parent_buy,bp,pe,pb,np.eye(5)[role]])
 ex=projection(np.arcsinh(x0).astype('f4'),96,55074)
 X=np.column_stack([np.ones(n),a['proj'],ex,x0[:,:3],a['geom'],prior,parent_buy,bp,pe,pb,np.eye(5)[role]])
 X[:,1:]=np.tanh(X[:,1:]);X=np.ascontiguousarray(X,'f8')
 # Norm-preserving interaction with canonical side contrast, for online
 # conditional residual model. Native context adds regime-conditioned edge.
 x=X/np.sqrt(1+np.sum(X[:,1:]**2,1))[:,None]
 tree=np.zeros(n);trees=[];xt=np.column_stack([X,x0])
 for m in np.unique(month):
  ix=month==m;j=np.flatnonzero(ok&exclusive&(obs<clock[ix].min()));u=ids[j]
  if len(j)<40 or np.unique(label[j]).size<2:tree[ix]=prior[ix]
  else:
   assert (month[u]<m).all()
   model=lgb.train(dict(objective='binary',learning_rate=.05,num_leaves=9,min_data_in_leaf=30,lambda_l2=10.,feature_fraction=.8,verbosity=-1,num_threads=2,deterministic=True,force_col_wise=True,seed=55074),lgb.Dataset(xt[u],label=label[j]),num_boost_round=60)
   model.save_model(str(D/f'conditional_risk_m{m:02}.txt'));s=len(j)/(len(j)+100)
   tree[ix]=s*model.predict(xt[ix],num_threads=2)+(1-s)*prior[ix]
  trees.append(dict(month=int(m),earlier_exclusive=len(j),earliest_issue=int(clock[ix].min()),latest_observed=int(obs[j].max()) if len(j) else None))
 tree=np.clip(tree,.002,.998)
 pred=np.zeros((n,4),'f4');pred[:,0]=prior;pred[:,1]=tree
 B=np.zeros(x.shape[1]);G=np.zeros_like(B);E=np.zeros(x.shape[1]);EG=np.zeros_like(E);BB=np.zeros(x.shape[1]);BG=np.zeros_like(BB)
 # Auxiliary reachability and both-hit heads use joint model as probability
 # reference. Exclusive/non-exclusive learned from EVERY prior matched pair.
 logit=lambda q:np.log(np.clip(q,1e-5,1-1e-5)/np.clip(1-q,1e-5,1-1e-5))
 rate=.35;eg=np.zeros(3);ng=0.;ee=np.zeros((5,3));nn=np.zeros(5);cur=0;order=np.argsort(obs,kind='stable');learned=np.zeros(3,'i8')
 pick=np.tile(b[:,None],(1,len(NAMES)));pick[:,1]=z['pick'][:,2];risk=np.zeros((n,3,2),'f4')
 for i in range(n):
  while cur<len(order) and obs[order[cur]]<clock[i]:
   j=int(order[cur]);cur+=1;u=int(ids[j]);assert u<i
   if not ok[j]:continue
   y=exclusive[j];q=expit(logit(pe[u])+x[u]@E);gr=x[u]*(y-q)-.001*E;EG=.9995*EG+gr**2;E+=rate*gr/np.sqrt(EG+1);learned[0]+=1
   if both[j] and buy[j]!=sell[j]:
    q=expit(logit(bp[u])+x[u]@BB);gr=x[u]*(bothlabel[j]-q)-.001*BB;BG=.9995*BG+gr**2;BB+=rate*gr/np.sqrt(BG+1);learned[2]+=1
   if not exclusive[j]:continue
   err=(pred[u,:3]-label[j])**2;eg=.995*eg+err;ng=.995*ng+1;ee[role[u]]=.99*ee[role[u]]+err;nn[role[u]]=.99*nn[role[u]]+1
   q=expit(logit(prior[u])+x[u]@B);gr=x[u]*(label[j]-q)-.001*B;G=.9995*G+gr**2;B+=rate*gr/np.sqrt(G+1);learned[1]+=1
  pred[i,2]=expit(logit(prior[i])+x[i]@B)
  err=(ee[role[i]]+8*eg/(ng+1))/(nn[role[i]]+8);w=np.exp(-5*(err-err.min()));w/=w.sum();pred[i,3]=w@pred[i,:3]
  exprob=expit(logit(pe[i])+x[i]@E);bprob=min(float(pb[i]),1-exprob)
  # P(parent superior|both hit) omits ties conservatively; parent risk is
  # included even when the alternate would also reach the minimum target.
  bhp=expit(logit(bp[i])+x[i]@BB);parentboth=bhp if side[i]==0 else 1-bhp
  for k,q in enumerate(pred[i,1:]):
   opp=q if side[i]==1 else 1-q
   rescue=exprob*opp;damage=exprob*(1-opp)+bprob*parentboth;risk[i,k]=rescue,damage
   if conf[i] and rescue>2*damage:pick[i,k+2]=1-b[i]
  r,h=risk[i,2]
  if conf[i] and r>h:pick[i,5]=1-b[i]
  if valid[i] and r>2*h:pick[i,6]=1-b[i]
  if pick[i,1]!=b[i] and r>2*h:pick[i,7]=1-b[i]
 assert np.all(pick[~valid]==b[~valid,None]);assert np.all(pick[~conf,:6]==b[~conf,None])
 p.METHODS=NAMES
 gr,_=p.grade(a,dict(pick=pick,actual_ok=ok,actual_cash=z['actual_cash'],conf=conf,Y=z['Y'],p=z['p']),len(np.load(W/'c55_wu05/native_temporal_predictions.npz')['base']))
 score={str(m):((pred[ids[ok&exclusive&(month[ids]==m)]]-label[ok&exclusive&(month[ids]==m),None])**2).mean(0).tolist() for m in np.unique(month) if (ok&exclusive&(month[ids]==m)).any()}
 return dict(grade=gr,conditional_brier=score,trees=trees,learned=learned.tolist()),dict(pick=pick,pred=pred,risk=risk,B=B,G=G,E=E,EG=EG,BB=BB,BG=BG,ids=ids,clock=clock,base=b,month=month,obs=obs,exclusive=exclusive,label=label,role_loss=ee,role_count=nn,global_loss=eg,global_count=np.array(ng))
def main():
 june='--june' in sys.argv;a0=np.load(D/'native_temporal_predictions.npz');PATHS[4]=D/'m05_fast'
 if june and len(PATHS)==5:PATHS.append(D/'m06_fast')
 a=get_data(a0);a['proj']=projection(a['F'],96,55051);del a['F'];s='' if june else '_may_extended';z=np.load(D/f'protection_predictions{s}.npz');d=np.load(D/f'direct_predictions{s}.npz')
 assert np.array_equal(z['ids'],a['ids']) and np.array_equal(d['clock'],a['clock'])
 r,v=compute(a,z,d);(D/f'factor_result{s}.json').write_text(json.dumps(r,indent=2));np.savez_compressed(D/f'factor_predictions{s}.npz',**v)
 for k in ('all_actual_all','new_May_extension_actual_all','new_June_actual_all'):
  q=r['grade'][k];print(k,q['n'],q['high_dollar'],[(n,v['strict_zone_rescue'],v['direction_damage'],v['strict_zone_damage'],v['correct']) for n,v in q['methods'].items()],flush=True)
if __name__=='__main__':main()
