"""Endpoint-bounded original LN42–44 policies and LN45 paired targets.
All requests are counterfactual diagnostics; no active execution or fitting.
"""
from ln34_45_connection import W,R,D,execute,predict,js
import ast,tempfile,numpy as np
from pathlib import Path
from collections import Counter
K=np.dtype([('ord','<i8'),('side','<i4')]);O=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')])
CLOCK42=[250,500,1000,3000,5000,8000,12000,16000,20000,24000,28000]
class LN3445PolicyReceiver:
 def __init__(self,parent):self.parent=parent;self.q=parent.q;self.keys=parent.keys;self.lanes={};self.policies={};self.teachers={}
 def connect(self):
  p=self.parent;q=self.q;t=q['t'];keys=self.keys;n=len(keys);k=np.empty(n,K);k['ord']=keys['fill'];k['side']=keys['side'];out={}
  configs=[('42_event','ln42_event_reference',4,[]),('43_envelope','ln43_envelope_reference',3,[R/'LN43/models']),('43_event','ln43_event_reference',4,[R/'LN43/models']),('44_risk','ln44_risk_reference',4,[R/'LN44/models']),('44_intervention','ln44_intervention_reference',6,[R/'LN44/models'])]
  for model in ('mean','survival'):
   for margin in (-.05,0,.05):configs.append((f'42_native_{model}_{margin}','ln42_hold_reference',1,[0,D('LN42')/(model+'.coef'),margin]))
  for mode in (1,2):configs.append((f'42_native_control{mode}','ln42_hold_reference',1,[mode,D('LN42')/'mean.coef',0]))
  for name,exe,width,args in configs:out[name]=np.zeros((n,width),O);out[name]['ord']=-1;out[name]['age']=-1;out[name]['request']=-1
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp)
   for end in np.unique(keys['end']):
    ii=np.flatnonzero(keys['end']==end);q[:end+1].tofile(root/'q');k[ii].tofile(root/'k')
    for name,exe,width,args in configs:
     execute(exe,root/'q',root/'k',root/'out',*args);v=np.fromfile(root/'out',O).reshape(len(ii),width);out[name][ii]=v
  def mark(i,z):
   f=int(keys[i]['fill']);return q['b'][z].astype('i8')-int(q['a'][f]) if keys[i]['side']==1 else int(q['b'][f])-q['a'][z].astype('i8')
  def known(i,z):
   f=int(keys[i]['fill']);return f<z<=keys[i]['end'] and t[z]-t[f]<=30000 and not np.any(np.diff(t[f:z+1])>2000)
  def output(i,row):
   z=int(row['exit']);f=int(keys[i]['fill']);obs=int(row['observed']);return (z,int(t[z]-t[f]),int(row['due']),int(mark(i,z)),int(mark(i,np.arange(f,z+1)).min()),1) if known(i,z) else (-1,-1,int(row['due']),0,0,0)
  # Exact original sampled timer rules, independent from continuous native controls.
  names=[f'fixed_{CLOCK42[j]}' for j in (2,3,4,5,7,10)]+[f'{m}_{v}' for m in p.coeffs for v in (-.05,0,.05)]+[f'trail_{a}_{b}' for a,b in ((25,100),(50,100),(50,200),(100,200))]+[f'positive_{v}' for v in (25,50,100)]
  timer43=[f'{m}_{v}' for m in ('economic','survival','hybrid') for v in (-.04,0,.04)]+['fixed28'];scores={};hazard={}
  r=p.rows[p.rows['kind']==43];obs=np.array([mark(int(a['path']),int(a['observed'])) for a in r]);neg=obs<=2;pr=np.empty(len(r));
  for name,mask in [('recovery',neg),('extension',~neg)]:
   if mask.any():pr[mask]=predict(R/'LN43/models'/(name+'.txt'),r['x'][mask,:33])
  for j in range(17):
   mask=r['stage']==j
   if not mask.any():continue
   x=np.column_stack([r['x'][mask,:33],pr[mask]])
   for m in ('economic','survival'):
    path=R/'LN43/models';scores[m,j]=(predict(path/f'{m}_{j}_0.txt',x)+predict(path/f'{m}_{j}_1.txt',x))*.5
   for ix,e,s in zip(np.flatnonzero(mask),scores['economic',j],scores['survival',j]):hazard[int(r[ix]['path']),j]=(e,s,pr[ix])
  out['42_timer']=np.zeros((n,len(names)),O);out['43_timer']=np.zeros((n,len(timer43)),O)
  for name in ('42_timer','43_timer'):
   out[name]['ord']=-1;out[name]['age']=-1;out[name]['request']=-1
  event_teacher={};timer_teacher={};action_teacher={};action_prediction=np.column_stack([np.zeros(n)]+[predict(R/'LN44/models'/f'action{j}.txt',p.sequence[:,:84]) for j in (1,2,3)])
  counts=Counter();
  for i,rs in p.rows_by_path.items():
   f,end=int(keys[i]['fill']),int(keys[i]['end']);book=int(keys[i]['book']);sign=-1 if book==2 else 1;rows42={int(v['stage']):v for v in rs[rs['kind']==42]};rows43={int(v['stage']):v for v in rs[rs['kind']==43]}
   def first(rows,condition,last):
    for j,row in rows.items():
     if j<last and condition(j,row):return row
    return rows.get(last)
   for c,name in enumerate(names):
    if name.startswith('fixed_'):row=rows42.get(CLOCK42.index(int(name.split('_')[1])))
    elif name.startswith('trail_'):
     a,b=map(int,name.split('_')[1:]);row=first(rows42,lambda j,r: (mark(i,np.arange(f,int(r['observed'])+1)).max()>=25 and mark(i,np.arange(f,int(r['observed'])+1)).max()-mark(i,int(r['observed']))>=a) or mark(i,int(r['observed']))<=-b,10)
    elif name.startswith('positive_'):a=int(name.split('_')[1]);row=first(rows42,lambda j,r:mark(i,int(r['observed']))>=a,10)
    else:m,v=name.split('_');row=first(rows42,lambda j,r:float(r['x'][:17]@np.asarray(p.coeffs[m])[j])<=float(v),10)
    if row is not None:out['42_timer'][i,c]=output(i,row)
   for c,name in enumerate(timer43):
    if name=='fixed28':row=rows43.get(17)
    else:
     m,v=name.split('_');row=first(rows43,lambda j,r: (hazard[i,j][0] if m=='economic' or (m=='hybrid' and mark(i,int(r['observed']))>2) else hazard[i,j][1])<=float(v),17)
    if row is not None:out['43_timer'][i,c]=output(i,row)
   # Event43's original every-third-evaluation sample clock and known 500/1500 ms outcomes.
   e=rs[rs['kind']==430];ev=[]
   for a in e[2::3]:
    j=int(a['observed']);tm=int(t[j]);u=max(j+1,int(np.searchsorted(t,tm+500)));v=max(j+1,int(np.searchsorted(t,tm+1500)))
    if tm>=t[f]+28000 or v>end or u>v or t[v]>t[f]+30000 or t[j+1]-tm>2000 or t[v]-tm>3500 or np.any(np.diff(t[j:v+1])>2000):continue
    immediate=int(mark(i,j+1));dd=mark(i,np.arange(j+2,v+1))-immediate;ix=np.flatnonzero(np.abs(dd)>=25);cause=int(np.sign(dd[ix[0]])) if len(ix) else 0
    ev.append((a['x'][:41].copy(),(int(mark(i,u))-immediate)/100,(int(mark(i,v))-immediate)/100,cause))
   event_teacher[i]=ev
   # Original complete-timer learner population; incomplete Actual paths remain censored.
   timer_teacher[i]={}
   for width,rows,last in ((17,rows42,10),(33,rows43,17)):
    if len(rows)==last+1 and all(known(i,int(row['exit'])) for row in rows.values()):
     timer_teacher[i][width]=(np.stack([rows[j]['x'][:width] for j in range(last+1)]),np.array([rows[j]['delta'] for j in range(last+1)]),sign)
  valid={}
  for name,a in out.items():
   mask=np.zeros(a.shape,bool)
   for i,j in zip(*np.nonzero(a['status']==1)):
    z=int(a[i,j]['ord']);assert keys[i]['fill']<z<=keys[i]['end'];assert int(a[i,j]['mark'])==mark(i,z);mask[i,j]=known(i,z)
   valid[name]=mask;counts[name+'_known']=int(mask.sum());counts[name+'_raw_filled']=int((a['status']==1).sum())
  # Four original joint action outcomes from same book/anchor only; no synthetic Actual opposite.
  lookup={tuple(m['identity']):i for i,m in enumerate(p.front.records)};assert len(lookup)==n
  for i,k in enumerate(keys):
   trade,b,s=p.front.records[i]['identity'];other=lookup.get((trade,b,1-s));v=np.full(3,np.nan)
   if other is not None and keys[other]['fill']!=k['fill']:other=None
   if other is not None and all(valid['44_intervention'][a,b] for a,b in ((i,0),(other,0),(i,2),(other,2))):
    a=out['44_intervention'];base=int(a[i,0]['mark']);v=np.array([int(a[other,0]['mark'])-base,int(a[i,2]['mark'])-base,int(a[other,2]['mark'])-base])/100;v=np.clip(v,-10,10)
   action_teacher[i]=v
  # LN45 asymmetric direction and matched envelope economics, with original clock/embargo.
  self.ln45_targets={};self.ln45_reference_choices={}
  import pandas as pd
  calibration=pd.read_csv(R/'LN45/selection.csv')
  for cut in (2,4,6):
   cfg=calibration[calibration.fold==cut].set_index('model');rate=p.sequence[:,84+18+5*24];split=float(cfg.regime_rate_median.iloc[0]);a=p.entry_refs
   score={name:a[f'fold{cut}_{name}_econ'] for name in ('context','sequence','combined')};score['regime']=.5*np.where(rate>split,a[f'fold{cut}_regime1_econ'],a[f'fold{cut}_regime0_econ'])+.5*score['combined'];self.ln45_reference_choices[cut]={name:v>float(cfg.loc[name,'margin']) for name,v in score.items()}
  def complete(i):
   f,end=int(keys[i]['fill']),int(keys[i]['end']);z=int(np.searchsorted(t,t[f]+30000,'right'));return (33 in timer_teacher[i] and z-1<=end and (t[z-1]==t[f]+30000 or (z<len(t) and t[z]-t[z-1]<=2000)))
  for i,k in enumerate(keys):
   trade,b,s=p.front.records[i]['identity'];other=lookup.get((trade,b,1-s));f,end=int(k['fill']),int(k['end']);sign=-1 if b==2 else 1;v=[]
   for h in (1000,3000,5000):
    z=max(f+1,int(np.searchsorted(t,t[f]+h)));v.append(float(k['side'])*float(int(q['b'][z])+int(q['a'][z])-int(q['b'][f])-int(q['a'][f]))/200 if z<=end and t[z]-t[f]<=h+500 and known(i,z) else np.nan)
   econ=np.nan
   if other is not None and keys[other]['fill']==f and complete(i) and complete(other) and valid['43_envelope'][i,0] and valid['43_envelope'][other,0]:econ=float(np.clip((int(out['43_envelope'][other,0]['mark'])-int(out['43_envelope'][i,0]['mark']))/100,-10,10))
   clock=bool(t[f]-t[f-1]<=2000 and t[f-1]%86400000>=3600000 and t[f]%86400000<86400000-32000);self.ln45_targets[i]=dict(direction_signed=v,direction_objective=[sign*x for x in v],economic_signed=econ,economic_objective=sign*econ,source_clock_eligible=clock,paired_full_known=bool(np.isfinite(econ)),original_LN41_population=False)
  self.policies=out;self.valid=valid;self.event_teacher=event_teacher;self.timer_teacher=timer_teacher;self.action_teacher=action_teacher;self.action_prediction=action_prediction;self.action_choices={v:np.where(action_prediction.max(1)>v,action_prediction.argmax(1),0) for v in (0,.05,.15,.30)};self.timer_names={'42':names,'43':timer43}
  bookcounts=Counter();route=Counter()
  for lane in p.front.lane_map:
   key=ast.literal_eval(lane['key']);b,s=lane['teacher'];records=[]
   for i in lane['paths']:
    records.append((i,int(t[p.front.records[i]['ready']])));bookcounts[b]+=1
    for name,v in valid.items():route[name]+=int(v[i].sum())
    route['event_teacher']+=len(event_teacher[i]);route['timer42_complete']+=17 in timer_teacher[i];route['timer43_complete']+=33 in timer_teacher[i];route['action_complete']+=int(np.isfinite(action_teacher[i]).all());route['LN45_direction3_known']+=int(np.isfinite(self.ln45_targets[i]['direction_signed'][1]));route['LN45_economic_known']+=int(self.ln45_targets[i]['paired_full_known']);route['LN45_source_clock_and_pair']+=int(self.ln45_targets[i]['source_clock_eligible'] and self.ln45_targets[i]['paired_full_known'])
   self.lanes[key]={'source':(b,s),'records':records}
  return dict(origins=len(self.lanes),lanes=len({k[0] for k in self.lanes}),path_deliveries=sum(bookcounts.values()),policy_variants=sum(a.shape[1] for a in out.values()),unique_policy_counts=dict(counts),routed_known=dict(route),unique_event_teachers=sum(map(len,event_teacher.values())),action_complete_unique=int(sum(np.isfinite(v).all() for v in action_teacher.values())),fit_called=False,authority_changed=False,reference_only=True)
 def read(self,key,cutoff_ms):
  lane=self.lanes[key];sign=-1 if lane['source'][0]==2 else 1
  return tuple(dict(path=i,policies={n:a[i] for n,a in self.policies.items()},known={n:a[i] for n,a in self.valid.items()},event_teacher=self.event_teacher[i],event_objective=[(x,sign*d05,sign*d15,sign*c) for x,d05,d15,c in self.event_teacher[i]],timer_teacher=self.timer_teacher[i],ln45_targets=self.ln45_targets[i],action_signed=self.action_teacher[i],action_objective=sign*self.action_teacher[i],reference_only=True) for i,ready in lane['records'] if ready<cutoff_ms)
