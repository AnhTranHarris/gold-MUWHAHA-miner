"""Source-native LN34–45 pretraining receivers. No fitting or trading authority.
Reference scores never become an independent book bank. Native actual labels stop at actual exit.
"""
from ln26_29_connection import W,R,D,func,predict,js
from ln26_33_teacher_connection import scan,DAY,TeacherReceiver
from ln17_25_connection import map_records
import ast,json,tempfile,subprocess,numpy as np
from pathlib import Path
from collections import Counter
TAP=np.dtype([('ord','<i8'),('t','<i8'),('channel','<i4'),('x','<f4',(124,)),('imp','<f4',(36,)),('path','<f4',(60,)),('context','<f4',(40,)),('clean','<f4',(2,76)),('votes','<i4',(4,)),('scores','<f4',(4,)),('vote','<i4')])
POL=np.dtype([('ord','<i8'),('t','<i8'),('id','<i4'),('side','<i4'),('admit','<i4'),('score','<f4')])
ROW35=np.dtype([('t','<i8'),('fill','<i8'),('state','<i4'),('clock','<i4'),('x','<f4',(64,)),('y','<f4',(2,8))])
ROW34E=np.dtype([('t','<i8'),('f','<i8'),('x','<f4',(76,)),('y','<f4',(2,8))])
KEY=np.dtype([('fill','<i8'),('end','<i8'),('side','<i4'),('book','<i4')])
LIFE=np.dtype([('path','<i4'),('kind','<i4'),('stage','<i4'),('horizon','<i4'),('observed','<i8'),('due','<i8'),('exit','<i8'),('x','<f4',(58,)),('delta','<f4'),('cause','<i4'),('known','<i4')])

def execute(name,*args):subprocess.run([str(W/name),*map(str,args)],check=True)
def build():
 from build_ln35_adverse import build as build_adverse
 build_adverse()
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp);(p/'LN34').mkdir();(p/'LN33_FIXED_ENTRY').symlink_to(R/'LN33',target_is_directory=True)
  for n,c in [('ln34_lifecycle','lifecycle'),('ln34_event_clock','event_clock')]:subprocess.run(['g++','-O2','-std=c++17','-I',str(p/'LN34'),str(R/'LN34'/(c+'.cpp')),'-o',str(W/n)],check=True)
 for n,c,inc in [('ln35_profit_scan',R/'LN35/scan_profit.cpp',[]),('ln34_45_entry_tap',W/'ln34_45_entry_tap.cpp',['-I',str(R/'LN36')]),('ln34_45_lifecycle_tap',W/'ln34_45_lifecycle_tap.cpp',[])]:subprocess.run(['g++','-O2','-std=c++17',*inc,str(c),'-o',str(W/n)],check=True)

def native_configs():
 g=js(D('LN36')/'event_settings.json');h=js(D('LN36')/'settings.json');groups=[[(f'LN36_{n}',n,g[n]['threshold']) for n in ('native','transfer','event_only','specialist','blend')]+[('LN36_confirmed','confirmed',h['confirmed_1x']['threshold'])]]
 g=js(D('LN37')/'settings.json');groups.append([(f'LN37_{n}',w,r,g[n]['threshold']) for n,w,r in [('ln36',0,0),('rule',0,1),('rule2',0,2),('impulse',1,0),('blend25',.25,0),('blend50',.5,0),('blend75',.75,0),('blend50_rule',.5,1),('blend50_rule2',.5,2)]])
 g=js(D('LN38')/'settings.json');groups.append([(f'LN38_{n}',g[n]['mode'],g[n]['threshold']) for n in ('ln36','reclaim')]);groups.append([(f'LN39_{family}_{n}',family,v['mode'],v['threshold']) for family,file in [('context','rules_settings.json'),('norm','norm_settings.json')] for n,v in js(D('LN39')/file).items() if isinstance(v,dict)])
 groups.append([(f'LN40_q{q}_base{b}',q,b) for q in (2,3,4) for b in (0,1)])
 g=js(D('LN41')/'settings.json');groups.append([(f'LN41_{n}',g[n]['threshold']) for n in ('clean_1.0','clean_0.5')]);g=js(D('LN41')/'broad_settings.json');groups.append([(f'LN41_{n}',g[n]['threshold']) for n in ('broad_1.0','broad_0.5')]);groups.append([(f'LN42_{n}',v['threshold'],v['weight']) for n,v in js(D('LN42')/'entry_settings.json').items()]);return groups

def forecast34(later,root):
 q=later.q;tq=q['t'];t,f,uv=later.streams['LN31_uncertain'][0],later.streams['LN31_uncertain'][1],later.streams['LN31_uncertain'][3];p=later.parent.parent_expert[1];j=np.searchsorted(tq,t,'right')-1;assert np.all(tq[j]==t);base=func('LN32','fit.py','basefeat',dict(DAY=DAY))(t,p);virtual=later.streams['LN33_shadow'][2];prev=later.streams['LN33_fixed'][3];geom=later.streams['LN31_full'][2];cal=js(D('LN31')/'uncertain_selected.json');import pandas as pd
 ab=pd.read_csv(D('LN31')/'uncertain_ablation.csv');th=float(ab[ab.weight==1].threshold.iloc[0]);v=uv/np.float32(cal['state_scale']);ad=func('LN30','research.py','admit',jit=True);ix=ad(t,v.max(1),th,1500);s=np.where(v[:,0]>=v[:,1],1,-1);anchors=np.empty(len(ix),dtype=[('t','<i8'),('side','<i4')]);anchors['t']=f[ix];anchors['side']=s[ix];anchors.tofile(root/'anchor.bin');t.astype('i8').tofile(root/'t.bin');execute('ln34_lifecycle',root/'q.bin',root/'anchor.bin',root/'t.bin',root/'life.bin',root/'y.bin');life=map_records(root/'life.bin','f4').reshape(-1,64);y=map_records(root/'y.bin','f4').reshape(-1,2,8);cols=np.r_[0:7,11:39,92:112,132:146];x=np.column_stack([base,uv,prev,q['a'][j]-q['b'][j],virtual,life,geom[:,cols]]).astype('f4');assert x.shape==(len(t),243)
 xx=np.stack([np.column_stack([x,np.full(len(x),1-2*s,'f4')]) for s in range(2)],1);d=D('LN34');pr=np.stack([np.column_stack([predict(d/(n+'.txt'),xx[:,s]) for n in ('ledger','passage','reward')]) for s in range(2)],1);cols=js(d/'compete_fit.json')['columns'];comp={n:np.stack([predict(d/('compete_'+n+'.txt'),xx[:,s,c]) for s in range(2)],1) for n,c in cols.items()};cfg=js(d/'settings.json');c=cfg['normalization'];pol={}
 for n,g in cfg['settings'].items():
  wl,we,wr=(g[k] for k in ('ledger_weight','economic_weight','reward_weight'));ledger=(1-wl)*prev/c['parent99']+wl*pr[:,:,0]/c['ledger99'];econ=(1-wr)*pr[:,:,1]/c['passage99']+wr*np.clip((pr[:,:,2]-c['reward_lo'])/(c['reward_hi']-c['reward_lo']),0,2);score=(1-we)*ledger+we*econ;pol[n]=len(ad(t,score.max(1),g['threshold'],g['cooldown_ms']))
 cfg=js(d/'compete_settings.json');
 for n,g in cfg['configs'].items():
  if 'weight' not in g:continue
  u=comp[g['model']][:,:,2]-comp[g['model']][:,:,0];a=g['weight'];v=(1-a)*prev/cfg['parent99']+a*np.clip((u-g['lo'])/(g['hi']-g['lo']),0,2);pol[n]=len(ad(t,v.max(1),g['threshold'],g['cooldown_ms']))
 execute('ln34_event_clock',root/'q.bin',root/'anchor.bin',root/'event.bin');e=map_records(root/'event.bin',ROW34E);ex=np.stack([np.column_stack([e['x'],np.full(len(e),1-2*s,'f4')]) for s in range(2)],1);ep=np.stack([np.column_stack([predict(d/(n+'.txt'),ex[:,s]) for n in ('event_ledger','event_reward')]) for s in range(2)],1)
 cfg=js(d/'event_clock_settings.json');nn=cfg['normalization'];tt=np.union1d(t,e['t']);bi=np.searchsorted(tt,t);ei=np.searchsorted(tt,e['t']);bb=np.zeros((len(tt),2));bb[bi]=prev/nn['parent99'];
 for n,g in cfg['configs'].items():
  w=g['economic_weight'];v=np.zeros_like(bb);v[ei]=(1-w)*ep[:,:,0]/nn['event99']+w*np.clip((ep[:,:,1]-nn['reward_lo'])/(nn['reward_hi']-nn['reward_lo']),0,2);sc=np.maximum(bb,g['event_scale']*v);pol[n]=len(ad(tt,sc.max(1),g['threshold'],1500))
 # Exact original LN33 fixed-mode proposal clock, with source archived calibration threshold.
 src=js(D('LN33')/'integrated_settings.json');integ=pd.read_csv(D('LN33')/'integrated.csv');thr=integ.loc[integ['mix']==1,'threshold'].unique();assert len(thr)==1
 fixed_ix=ad(t,prev.max(1)/src['fixed_scale'],float(thr[0]),src['cooldown_ms']);side=np.where(prev[fixed_ix,0]>=prev[fixed_ix,1],1,-1).astype('f4');px=np.column_stack([p[fixed_ix],prev[fixed_ix],pr[fixed_ix].reshape(-1,6),life[fixed_ix],virtual[fixed_ix],geom[fixed_ix][:,np.r_[0:7,11:39,92:112,132:146]],side]).astype('f4');lin=np.load(d/'paired_linear.npz');pl=(px-lin['mean'])/lin['scale']@lin['coef']+lin['intercept'];pt=predict(d/'paired_direction.txt',px);adv=pr[fixed_ix,0,2]-pr[fixed_ix,1,2];paired={};arbitration={};flips={}
 for n,g in js(d/'paired_settings.json')['configs'].items():
  mode=g['mode'];v={'relative_tree':pt,'relative_linear':pl,'prior_economic':adv}.get(mode,np.zeros(len(side)));flips[n]=int((v*side < -g['margin']).sum()) if mode!='none' else 0
 cc=js(d/'compete_settings.json');
 for n,g in cc['configs'].items():
  if 'margin' in g:
   u=comp[g['model']][fixed_ix,:,2]-comp[g['model']][fixed_ix,:,0];flips[n]=int(((u[:,0]-u[:,1])*side < -g['margin']).sum())
 z=life[fixed_ix].reshape(-1,4,2,8);w=np.minimum(z[:,:,0,0],z[:,:,1,0]);margin=z[:,:,0,1]-z[:,:,1,1];gap=z[:,:,:,3];exhaust=z[:,:,:,7];age=z[:,:,:,4];recent=np.sum(w[:,:2]*margin[:,:2],1)/(1+np.sum(w[:,:2],1));mature=np.sum(w[:,2:]*margin[:,2:],1)/(1+np.sum(w[:,2:],1));gg=np.sum(w[:,2:,None]*gap[:,2:,:],1)/(1+np.sum(w[:,2:],1)[:,None]);ee=np.sum(w[:,2:,None]*exhaust[:,2:,:],1)/(1+np.sum(w[:,2:],1)[:,None]);aa=np.sum(w[:,2:,None]*age[:,2:,:],1)/(1+np.sum(w[:,2:],1)[:,None]);lm=(prev[fixed_ix,0]-prev[fixed_ix,1])*side;k=(side<0).astype('i4');ii=np.arange(len(side));alt=-side
 for n,g in js(d/'event_settings.json')['configs'].items():
  mode=g['mode'];flip=adv*side < -g['economic_margin']
  if mode=='baseline':flip[:]=False
  elif mode=='continuation':flip&=(recent*alt>10)&(mature*alt>10)
  elif mode=='reversal':flip&=(mature*side>15)&(gg[ii,k]>30)&(ee[ii,k]>.45)&(aa[ii,k]>=1.)
  elif mode=='transition':flip&=(recent*alt>5)&(mature*side>10)
  elif mode=='weak_ledger':flip&=lm<.08
  arbitration[n]=int(flip.sum())
 return {'LN34_lifecycle':(t,f,xx,pr),'LN34_competing':(t,f,xx,np.concatenate(list(comp.values()),axis=2)),'LN34_paired':(t[fixed_ix],f[fixed_ix],px,np.column_stack([pt,pl])),'LN34_event':(e['t'],e['f'],ex,ep)},dict(candidates=len(t),events=len(e),anchors=len(anchors),reference_label_rows=int(np.isfinite(y).all((1,2)).sum()),reference_event_label_rows=int(np.isfinite(e['y']).all((1,2)).sum()),policy_counts=pol,original_fixed_parent_proposals=len(fixed_ix),paired_and_competing_flip_counts=flips,event_arbitration_flip_counts=arbitration)


def forecast35(root,return_rows=False):
 execute('ln35_profit_scan',root/'q.bin',root/'35.bin');a=map_records(root/'35.bin',ROW35);x=a['x'];s=a['state'];d=D('LN35');mc=predict(d/'market_common.txt',x[:,:32]);md=predict(d/'market_contrast.txt',x[:,:32]);fc=predict(d/'full_common.txt',x);fd=predict(d/'full_contrast.txt',x);sd=np.empty(len(x));
 for k in range(4):
  mask=s==k
  if mask.any():sd[mask]=predict(d/f'state{k}.txt',x[mask])
 fast=predict(d/'fast.txt',x);pred=np.stack([np.column_stack([c+v,c-v]) for c,v in [(mc,md),(fc,fd),(fc,sd),(fc,.5*fd+.5*sd),(fc,.65*fd+.35*fast)]],1);names=['market','virtual','state_specific','state_blend','fast_blend'];ad=func('LN35','research.py','admit',jit=True);pol={n:len(ad(a['t'],pred[:,names.index(v['model'])].max(1),v['threshold'],v['cooldown_ms'])) for n,v in js(d/'settings.json').items() if isinstance(v,dict) and 'model'in v};out=((a['t'],a['fill'],x,pred.transpose(0,2,1)),dict(candidates=len(a),states=np.bincount(s,minlength=4).tolist(),known_reference_outcomes=int(np.isfinite(a['y']).all((1,2)).sum()),policy_counts=pol));return (*out,a.copy()) if return_rows else out

def original_entry(root,q):
 groups=native_configs();names=[v[0] for g in groups for v in g];(root/'cfg').write_text('\n'.join(str(len(g))+'\n'+'\n'.join(' '.join(map(str,v[1:])) for v in g) for g in groups)+'\n');execute('ln34_45_entry_tap',root/'q.bin',root/'tap.bin',root/'pol.bin',R,root/'cfg');a=map_records(root/'tap.bin',TAP);p=map_records(root/'pol.bin',POL);assert np.all(q['t'][a['ord']]==a['t']);assert np.all(q['t'][p['ord']]==p['t']);keep=a['ord']+1<len(q);a=a[keep];p=p[p['ord']+1<len(q)];stats={n:int((p['admit'][p['id']==i]==1).sum()) for i,n in enumerate(names)};return a,p,names,stats

def prior_entry_features(a,q):
 t=a['t'];f=q['t'][a['ord']+1];x=a['x'];imp=np.column_stack([x,a['imp']]);path=np.column_stack([x,a['path']]);ctx=np.column_stack([x,a['path'],a['context']]);d=D('LN36');v=np.column_stack([predict(d/(n+'.txt'),x[:,:64] if n.startswith('control') else x) for n in ('control_d','control_c','flow_d','flow_c','flow_fast','flow_potential','event_d','event_c')]);u=np.column_stack([predict(D('LN37')/(n+'.txt'),imp) for n in ('imp_d','imp_c','imp_fast')]);union=(a['votes']!=0).any(1);clean=a['clean'][union];r=[];d=D('LN41');
 for s in range(2):r.append(np.column_stack([predict(d/(n+'.txt'),clean[:,s,70:] if n=='control' else clean[:,s]) for n in ('control','clean','prob')]+[predict(D('LN42')/'early.txt',clean[:,s])]))
 return {'LN36_flow':(t,f,x,v),'LN37_impulse':(t,f,imp,u),'LN38_reclaim':(t,f,path,a['scores'][:,2:3]),'LN39_context':(t,f,ctx,a['scores'][:,3:4]),'LN40_vote':(t,f,np.column_stack([a['votes'],a['scores']]),a['vote'][:,None]),'LN41_excursion':(t[union],f[union],clean,np.stack(r,1)[:,:,:3]),'LN42_early':(t[union],f[union],clean,np.stack(r,1)[:,:,3:])}

class LN3445Receiver:
 def __init__(self,front,later=None):self.front=front;self.q=front.q;self.later=later;self.lanes={};self.streams={};self.receipt={};self.pathrows={}
 def connect(self):
  q=self.q;t=q['t'];keys=np.empty(len(self.front.records),KEY);ends=[]
  for i,m in enumerate(self.front.records):
   f=int(m['fill']);b=int(m['book']);ex=int(m['exit']);ready=int(m['ready']);assert 0<f<ready<len(q);end=ex if b==0 and f<=ex<ready else f if b==0 else min(ready-1,int(np.searchsorted(t,t[f]+30000,'right')-1));keys[i]=(f,end,1 if m['side']==0 else -1,b);ends.append(end)
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);q.tofile(root/'q.bin');keys.tofile(root/'key.bin');
   if self.later is not None:self.streams,self.receipt['LN34']=forecast34(self.later,root)
   self.streams['LN35_state'],self.receipt['LN35'],self.ln35_source_rows=forecast35(root,return_rows=True);a,p,names,stats=original_entry(root,q);self.streams.update(prior_entry_features(a,q));self.policy_names=names;self.policy_rows=p;self.receipt['LN36_42']=dict(candidates=len(a),native_policy_counts=stats,union_events=int((a['votes']!=0).any(1).sum()))
   execute('ln34_45_lifecycle_tap',root/'q.bin',root/'key.bin',root/'life_tap.bin',root/'entry.bin');rows=map_records(root/'life_tap.bin',LIFE);seq=map_records(root/'entry.bin','f4').reshape(-1,284)
  self.rows=rows;self.sequence=seq;self.keys=keys;self.entry_refs={};self.life_refs={};self.rows_by_path={i:rows[rows['path']==i] for i in range(len(keys))};assert (rows['observed']<=keys['end'][rows['path']]).all() and (rows['observed']>=keys['fill'][rows['path']]).all();assert (rows['exit'][rows['known']!=0]<=keys['end'][rows['path'][rows['known']!=0]]).all()
  # Frozen original reference heads, not trained native bank. Independent entry direction retained.
  for k,n in [(43,'recovery'),(43,'extension'),(430,'short'),(430,'long'),(430,'barrier'),(44,'up'),(44,'down'),(44,'gain')]:
   z=rows[rows['kind']==k];width=33 if k==43 else 41 if k==430 else 58;self.life_refs[n]=(z,predict(R/('LN43' if k in (43,430) else 'LN44')/'models'/(n+'.txt'),z['x'][:,:width]) if len(z) else np.empty(0))
  # Source fold banks are diagnostic on February. No claims of out-of-fit evidence.
  for cut in (2,4,6):
   for n,c in [('context',np.arange(84)),('sequence',np.arange(84,284)),('combined',np.arange(284))]:
    for task in ('dir','econ'):self.entry_refs[f'fold{cut}_{n}_{task}']=predict(R/'LN45/models'/f'fold{cut}_{n}_{task}.txt',seq[:,c])
   for r in (0,1):self.entry_refs[f'fold{cut}_regime{r}_econ']=predict(R/'LN45/models'/f'fold{cut}_regime{r}_econ.txt',seq)
  # Original continuation policy coefficient matrices, no fit. Reference values at original timer clocks.
  self.coeffs=js(D('LN42')/'hold_coefficients.json')['models'];assert all(np.asarray(v).shape==(10,17) for v in self.coeffs.values());rr=rows[rows['kind']==42];self.continuation={n:np.where(rr['stage']<10,np.einsum('ij,ij->i',rr['x'][:,:17],np.asarray(c)[np.minimum(rr['stage'],9)]),np.nan) for n,c in self.coeffs.items()}
  counts=Counter();book_counts=Counter();self.teacher_inputs={};self.snapshot_by_path={};ref_by_path={n:{i:(z['observed'][z['path']==i],p[z['path']==i]) for i in range(len(keys))} for n,(z,p) in self.life_refs.items()}
  # Attach original per-origin causal observations and endpoint-bounded labels. Native cash is separate.
  for lane in self.front.lane_map:
   key=ast.literal_eval(lane['key']);b,s=lane['teacher'];rec=[];teacher=[]
   for i in lane['paths']:
    m=self.front.records[i];assert (m['book'],m['side'])==(b,s) or [m['book'],m['side']]==[b,s];ff=int(m['fill']);ready=int(t[int(m['ready'])]);snap={}
    for n,(dt,ft,x,pred) in self.streams.items():
     k=int(np.searchsorted(dt,t[ff],'left'))-1
     if k<0 or ft[k]>t[ff]:continue
     features=x[k,s] if x.ndim==3 else x[k];forecast=pred[k,s] if pred.ndim==3 else pred[k];snap[n]=dict(decision_ms=int(dt[k]),features=features,reference_forecast=forecast);counts[n]+=1
    sr=self.rows_by_path[i];valid=sr['known']!=0;obj=np.where(valid,sr['delta']*(-1 if b==2 else 1),np.nan);cause=np.where(valid,sr['cause']*(-1 if b==2 else 1),0);rec.append(dict(identity=tuple(m['identity']),ready_ms=ready,signed_cash=int(m['cash']),objective_cash=int(m['cash'])*(-1 if b==2 else 1),snapshots=snap,lifecycle=sr,loss_objective=obj,objective_cause=cause,sequence=seq[i],sequence_forecast={n:float(v[i]) for n,v in self.entry_refs.items()},reference_only=True));book_counts[b]+=1
    for kind in (42,43,430,44):counts[f'LN{kind}_events']+=int((sr['kind']==kind).sum());counts[f'LN{kind}_known']+=int(((sr['kind']==kind)&valid).sum())
    teacher.append(i)
   self.lanes[key]=dict(source=(b,s),paths=rec);self.teacher_inputs[key]=tuple(teacher)
  self.receipt.update(recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),book_paths=dict(book_counts),deliveries=dict(counts),unique_lifecycle_rows=len(rows),known_unique_lifecycle_rows=int((rows['known']!=0).sum()),sequence_reference_heads=len(self.entry_refs),life_reference_heads=len(self.life_refs),fit_called=False,authority_changed=False,reference_only=True,full_training_population=False)
  return self.receipt
 def read(self,key,cutoff_ms):
  """No packet read before all observations and outcome maturity. Fitting remains disabled."""
  return tuple(p for p in self.lanes[key]['paths'] if p['ready_ms']<cutoff_ms)
 def learner_inputs(self,key,cutoff_ms,kind):
  """Deferred original head arguments; masks preserved, never fit here."""
  p=self.read(key,cutoff_ms);width={42:17,43:33,430:41,44:58}[kind];r=np.concatenate([a['lifecycle'][a['lifecycle']['kind']==kind] for a in p]) if p else np.empty(0,LIFE);b=self.lanes[key]['source'][0];known=r['known']!=0;return dict(features=r['x'][:,:width],stage=r['stage'],horizon=r['horizon'],known=known,signed_delta=r['delta'],objective_delta=np.where(known,r['delta']*(-1 if b==2 else 1),np.nan),cause=np.where(known,r['cause']*(-1 if b==2 else 1),0),fit_allowed=False)
if __name__=='__main__':build()
