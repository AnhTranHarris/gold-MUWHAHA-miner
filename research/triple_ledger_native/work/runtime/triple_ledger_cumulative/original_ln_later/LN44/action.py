import os,sys,pathlib,json,subprocess,concurrent.futures
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN43'))
from common import *
from export import export
import lightgbm as lgb
P=pathlib.Path(__file__).resolve().parent;W=P.parent/'raw';M=P/'models';O=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);
def load44(m):
 q,k,y,mp=load(m);a=np.fromfile(W/f'live44_{m:02}.bin',O).reshape(len(k),6);i=mp['LN41'];return q,k,y,mp,a,i
for m in range(1,10):
 q,k,y,mp,a,i=load44(m);k[i].tofile(W/f'actkeys{m:02}.bin')
def run(m):
 subprocess.run([str(P/'entry44'),str(W/f'month{m:02}.bin'),str(W/f'actkeys{m:02}.bin'),str(W/f'actx{m:02}.bin')],check=True)
with concurrent.futures.ThreadPoolExecutor(4) as ex:list(ex.map(run,range(1,10)))
def feature(m):
 q,k,y,mp,a,i=load44(m);x=np.fromfile(W/f'actx{m:02}.bin','<f4').reshape(len(i),64);z=np.column_stack([x,y['entry'][i]]);assert np.isfinite(z).all();return q,k,y,mp,a,i,z
# Counterfactual actual policy payoff, not an oracle: original LN43, opposite LN43,
# original loss-early, opposite loss-early. Each available at the same original decision.
actions=[(0,0),(1,0),(0,2),(1,2)];xs=[];ys=[]
for m in range(1,10):
 q,k,y,mp,a,i,x=feature(m);t=q['t'][k['ord'][i]-1];f=q['t'][k['ord'][i]];g=(t//DAY%5==4)&(t%DAY>=3600000)&(f%DAY<DAY-32000)&(f-t<=2000)&(y['valid'][i]==1)&(y['valid'][i^1]==1);v=np.column_stack([a[i^s,p]['mark']/100. for s,p in actions]);ok=np.column_stack([a[i^s,p]['status']==1 for s,p in actions]).all(1);g&=ok;xs.append(x[g]);ys.append(np.clip(v[g,1:]-v[g,0:1],-10,10))
x=np.concatenate(xs);y=np.concatenate(ys);models=[]
for j in range(3):
 b=lgb.train(dict(objective='regression',verbosity=-1,learning_rate=.07,num_leaves=23,min_data_in_leaf=180,max_bin=63,lambda_l2=30.,num_threads=3,seed=4446,force_col_wise=True),lgb.Dataset(x,label=y[:,j]),num_boost_round=48);p=M/f'action{j+1}.txt';b.save_model(str(p));export(p);models.append(b)
fit_n=len(x);print('fit paths',fit_n,flush=True);rows=[];ports=[];routing=[];ledgers={}
for m in range(1,10):
 q,k,y,mp,a,i,x=feature(m);s=np.column_stack([np.zeros(len(i))]+[b.predict(x,num_threads=3) for b in models]);choices={'LN43':np.zeros(len(i),int),'loss_early':np.full(len(i),2,int)}
 for margin in [0.,.05,.15,.30]:
  c=s.argmax(1);choices[f'joint_{margin:.2f}']=np.where(s[np.arange(len(i)),c]>margin,c,0)
 for name,c in choices.items():
  side=np.array([actions[z][0] for z in c]);policy=np.array([actions[z][1] for z in c]);ii=i^side;# Build arrays only at unique entry paths; duplicates at the same ordinal are not expected.
  assert len(np.unique(i//2))==len(i)
  z=a[ii,policy];p=dict(v=np.zeros(len(k)),age=np.zeros(len(k),dtype='i8'),mae=np.zeros(len(k)),ord=np.full(len(k),-1,dtype='i8'),status=np.zeros(len(k),bool));p['v'][ii]=z['mark']/100.;p['age'][ii]=z['age'];p['mae'][ii]=z['mae']/100.;p['ord'][ii]=z['ord'];p['status'][ii]=z['status']==1
  t=q['t'][k['ord'][ii]-1];f=q['t'][k['ord'][ii]];g=(y['valid'][ii]==1)&(f-t<=2000);emb=(t%DAY>=120000)&(f%DAY<DAY-32000)
  for block,b in [('all',np.ones(len(ii),bool)),('cal',emb&(t//DAY%5==0)),('diag',emb&(t//DAY%5==1))]:
   j=ii[g&b];rows.append(dict(month=m,block=block,policy=name,**metrics(y,p['v'],p['age'],p['mae'],p['status'],j)));r,l=portfolio(q,k,y,p,ii,block);ports.append(dict(month=m,block=block,policy=name,**r));routing.append(dict(month=m,block=block,policy=name,**{f'action_{z}':int((c[b]==z).sum()) for z in range(4)}))
   if block=='all':ledgers[(m,name)]=l
 print('month',m,flush=True)
d=pd.DataFrame(rows);d.to_csv(P/'action_monthly.csv',index=False);g=d.groupby(['block','policy']).sum(numeric_only=True).drop(columns='month');n=g.n
for v in ['gross','oracle','mae']:g['mean_'+v]=g['sum_'+v]/n
g['mean_net_after_fee']=g.mean_gross-FEE;g['loss200_pct']=100*g.loss200/n;g['mean_hold_s']=g.sum_age/n/1000;g['capture_ratio']=g.sum_capture/g.sum_oracle_positive;g['loss_regret']=g.sum_loss_regret/g.oracle_nonpositive;g.to_csv(P/'action_summary.csv');print(g.loc['cal'][['mean_gross','capture_ratio','loss_regret','loss200_pct']],flush=True);print(g.loc['diag'][['mean_gross','capture_ratio','loss_regret','loss200_pct']],flush=True)
d=pd.DataFrame(ports);d.to_csv(P/'action_portfolio_monthly.csv',index=False);h=d.groupby(['block','policy']).agg({**{c:'sum' for c in ['proposals','admitted','completed','busy_skipped','order_expired','deadline_failures','terminal_unresolved','full_path_unverified','gross','net','wins']},'booked_dd':'max'});h['mean_net']=h.net/h.completed;h.to_csv(P/'action_portfolio_summary.csv');print(h.loc['cal'][['completed','net','mean_net']],flush=True);print(h.loc['diag'][['completed','net','mean_net']],flush=True);print(h.loc['all'][['completed','net','mean_net']],flush=True);pd.DataFrame(routing).to_csv(P/'action_counts.csv',index=False)
sel=g.loc['cal'].loc[[n for n in g.loc['cal'].index if n.startswith('joint_')]].mean_gross.idxmax();(P/'action_selection.json').write_text(json.dumps({'candidate':sel,'criterion':'calibration matched mean gross','fit_paths':fit_n,'fit_day_mod':[4],'entry_features':84},indent=2));print('selected',sel,flush=True)
for m in range(1,10):pd.DataFrame(ledgers[(m,sel)],columns=['path_index','entry_ordinal','exit_ordinal','side','gross_usd_per_oz','timely','duration_ms','full_path_unverified']).to_csv(P/f'ledger_action_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':4})
