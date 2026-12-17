"""Direct asymmetric failure-versus-protection probabilities. Separate
virtual-market prior from native execution-matured evidence. No use of current
outcome; forward fit by prior calendar month and prequential residual update."""
import protect as p
from protect import *
from reference_risk import direct_labels,xf
import lightgbm as lgb
from scipy.special import softmax
NAMES=['parent','wu05_credible','reference_2x_conflict','native_tree_2x_conflict','offset_2x_conflict','ensemble_2x_conflict','ensemble_1x_conflict','ensemble_2x_all','guard_wu05','guard_wu05_2x','corroborated_2x_all']
def compute(a,z):
 b=a['base'];n=len(b);ids=a['ids'];row=np.arange(n);side=np.clip(b,0,1);clock=a['clock'];month=a['month'];valid=np.isin(b,[0,1]);conf=z['conf'];role=z['role'];g=a['group']
 Y=direct_labels(a['cash'],b[ids]);one=np.eye(5)[Y];obs=z['observation'];ok=z['actual_ok'];act=z['actual_cash']
 ref=np.zeros((n,5),'f8')
 jp=z['p'][:,3,0].reshape(n,5,5);strict=z['risk'][:,3,0,-1,0];damage=z['dir_risk'][:,3,0];alt=z['dir_risk'][:,3,1]
 joint=np.column_stack([strict,damage,np.maximum(alt-strict,0),jp[:,4,4],np.maximum(jp[:,:4,:4].sum((1,2))*z['cond_both'][:,3,2],0)]).astype('f8')
 joint=(joint+1e-9)/(joint.sum(1,keepdims=True)+5e-9)
 reff=xf(a['geom'],a['ctx'],clock,side)
 for m in np.unique(month):
  ix=month==m
  if m==1:ref[ix]=joint[ix]
  else:
   model=lgb.Booster(model_file=str(D/f'reference_risk_m{m:02}.txt'))
   ref[ix]=model.predict(reff[ix],num_threads=2)
 ref=(ref+1e-8)/(ref.sum(1,keepdims=True)+5e-8)
 # Named evidence includes every inherited path distribution, explicit source
 # uncertainty/weights, both roles, current physical geometry, and WU06 joint
 # trajectory probabilities. Native full 17 blocks mapped, not substituted.
 xx=np.column_stack([a['raw'],a['roll'],a['P'][row,side].reshape(n,-1),a['P'][row,1-side].reshape(n,-1),a['A'][row,side],a['A'][row,1-side],a['loss'][row,side]-a['loss'][row,1-side],reff,z['risk'].reshape(n,-1),z['dir_risk'].reshape(n,-1),joint,ref,np.eye(5)[role]])
 ext=projection(np.arcsinh(xx).astype('f4'),100,55073)
 X=np.ascontiguousarray(np.column_stack([np.ones(n),a['proj'],ext,reff,np.eye(5)[role],np.eye(3)[g%3],np.eye(5)[g//9],joint,ref,z['dir_risk'].reshape(n,-1)]),'f8')
 # Stable pointwise orientation; no global future feature normalization.
 X[:,1:]=np.tanh(X[:,1:]);xd=X/np.sqrt(1+np.sum(X[:,1:]**2,axis=1))[:,None]
 xt=np.column_stack([X,xx[:,0:20],z['risk'].reshape(n,-1)])
 # Frozen prior-native categorical model by month; source-month prior must be
 # matured before first offer in the new calendar month.
 tree=np.zeros_like(ref);tree_receipt=[]
 for m in np.unique(month):
  ix=month==m;j=np.flatnonzero(ok&(obs<clock[ix].min()));u=ids[j]
  if len(j)<50:tree[ix]=.5*(ref[ix]+joint[ix])
  else:
   assert (month[u]<m).all()
   model=lgb.train(dict(objective='multiclass',num_class=5,learning_rate=.06,num_leaves=9,min_data_in_leaf=28,feature_fraction=.7,lambda_l2=12.,verbosity=-1,num_threads=2,seed=55073,deterministic=True,force_col_wise=True),lgb.Dataset(xt[u],label=Y[j]),num_boost_round=55)
   model.save_model(str(D/f'native_risk_m{m:02}.txt'))
   v=model.predict(xt[ix],num_threads=2);strength=len(j)/(len(j)+150)
   tree[ix]=strength*v+(1-strength)*(.5*(ref[ix]+joint[ix]))
  tree_receipt.append(dict(month=int(m),prior_actual_matured=len(j),train_last_observed=int(obs[j].max()) if len(j) else None,first_issue=int(clock[ix].min())))
 tree=(tree+1e-8)/(tree.sum(1,keepdims=True)+5e-8)
 pred=np.zeros((n,5,5),'f4');# 0 ref, 1 native tree, 2 online offset, 3 joint, 4 coop
 pred[:,0]=ref;pred[:,1]=tree;pred[:,3]=joint
 prior=.5*(ref+joint);B=np.zeros((xd.shape[1],5));G=np.zeros_like(B)
 eglob=np.zeros(4);ng=0.;er=np.zeros((5,4));nr=np.zeros(5)
 order=np.argsort(obs,kind='stable');k=0;seen=0
 pick=np.tile(b[:,None],(1,len(NAMES)));pick[:,1]=z['pick'][:,2]
 for i in range(n):
  while k<len(order) and obs[order[k]]<clock[i]:
   j=int(order[k]);k+=1;u=int(ids[j]);assert u<i
   if not ok[j]:continue
   y=one[j];err=((pred[u,:4]-y)**2).sum(1);eglob=.995*eglob+err;ng=.995*ng+1
   er[role[u]]=.99*er[role[u]]+err;nr[role[u]]=.99*nr[role[u]]+1
   # Learn residual to the original virtual-risk prior; no learned teacher
   # uses a future label or labels a virtual alternative as observed cash.
   op=softmax(np.log(prior[u])+xd[u]@B);grad=xd[u,:,None]*(y-op)-.001*B
   G=.9995*G+grad**2;B+=.25*grad/np.sqrt(G+1);seen+=1
  pred[i,2]=softmax(np.log(prior[i])+xd[i]@B)
  err=(er[role[i]]+8*eglob/(ng+1))/(nr[role[i]]+8);w=np.exp(-5*(err-err.min()));w/=w.sum()
  pred[i,4]=w@pred[i,:4]
  if not valid[i]:continue
  v=pred[i]
  yes=lambda u,k: u[0]>k*u[1]
  if conf[i]:
   for j,pm in enumerate([v[0],v[1],v[2],v[4]]):
    if yes(pm,2):pick[i,j+2]=1-b[i]
   if yes(v[4],1):pick[i,6]=1-b[i]
  if yes(v[4],2):pick[i,7]=1-b[i]
  joint_positive=bool(z['risk'][i,3,0,-1,0]>z['risk'][i,3,0,-1,1])
  if pick[i,1]!=b[i] and v[4,0]-v[4,1]>.05 and joint_positive:
   pick[i,8]=1-b[i]
   if yes(v[4],2):pick[i,9]=1-b[i]
  if yes(v[4],2) and sum(yes(u,1) for u in v[:4])>=3 and joint_positive:pick[i,10]=1-b[i]
 assert np.all(pick[~valid]==b[~valid,None]);assert np.all(pick[~conf,:7]==b[~conf,None]);assert np.all((pick[:,8]==b)|(pick[:,1]!=b))
 bp=((pred[ids]-one[:,None])**2).sum(-1)
 p.METHODS=NAMES
 grade0,_=p.grade(a,dict(pick=pick,actual_ok=ok,actual_cash=act,conf=conf,Y=z['Y'],p=z['p']),len(np.load(W/'c55_wu05/native_temporal_predictions.npz')['base']))
 br={str(m):bp[ok&(month[ids]==m)].mean(0).tolist() for m in np.unique(month)}
 return dict(grade=grade0,brier=br,tree_training=tree_receipt,teachers_delivered=seen),dict(pred=pred,pick=pick,Y=Y,ids=ids,clock=clock,month=month,base=b,obs=obs,actual_ok=ok,B=B,G=G,role_loss=er,role_count=nr,global_loss=eglob,global_count=np.array(ng))
def main():
 flag='--june' in sys.argv
 pred=np.load(D/'native_temporal_predictions.npz');PATHS[4]=D/'m05_fast'
 if flag and len(PATHS)==5:PATHS.append(D/'m06_fast')
 a=get_data(pred);a['proj']=projection(a['F'],96,55051);del a['F']
 z=np.load(D/('protection_predictions.npz' if flag else 'protection_predictions_may_extended.npz'))
 assert np.array_equal(z['ids'],a['ids']) and np.array_equal(z['clock'],a['clock'])
 r,output=compute(a,z);suffix='' if flag else '_may_extended'
 (D/f'direct_result{suffix}.json').write_text(json.dumps(r,indent=2));np.savez_compressed(D/f'direct_predictions{suffix}.npz',**output)
 for k in ('all_actual_all','new_May_extension_actual_all','new_June_actual_all'):
  q=r['grade'][k];print(k,q['n'],q['high_dollar'],[(n,v['strict_zone_rescue'],v['direction_damage'],v['strict_zone_damage'],v['correct']) for n,v in q['methods'].items()],flush=True)
if __name__=='__main__':main()
