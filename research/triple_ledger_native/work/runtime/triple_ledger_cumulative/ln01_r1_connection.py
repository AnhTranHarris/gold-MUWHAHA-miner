"""LN01 original and explicitly reconstructed LN04_R1/LN12_R1 recipients.
Original native scanners, policy clocks and learner data contracts. No fitting.
Historical LN01 is negative research, not an approved active strategy.
"""
import ast, json, subprocess, tempfile
from pathlib import Path
from collections import Counter
import numpy as np
from ln17_25_connection import quotes, run
from build_ln01_r1_connection import W,O
S=O/'LN01';R=O/'LN04_LN12_R1'
T=np.dtype([('t','<i8'),('fill','<i8'),('label','<i4'),('x','<f4',(104,)),('hold','<f4')]);F=np.dtype([('t','<i8'),('fill','<i8'),('bid','<i4'),('ask','<i4'),('p','<f4',(5,)),('x','<f4',(104,)),('envelope','<f8',(2,3))]);P=np.dtype([('t','<i8'),('fill','<i8'),('struct','<f4',(360,)),('geom','<f4',(112,))]);B=np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(4,))]);RT=np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('struct','<f4',(360,)),('geom','<f4',(112,))])
MODELS=[S/(name+'.txt') for name in ('entry','hold','favorable','adverse')];R1MODELS=[R/'trained'/(name+'.txt') for name in ('LN04_R1','LN12_R1')]
# Extract original decoder, no main/calibration/fit invocation.
node=next(n for n in ast.parse((R/'decoder.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='emit');node.decorator_list=[];env={'np':np};exec(compile(ast.Module(body=[node],type_ignores=[]),str(R/'decoder.py'),'exec'),env);emit=env['emit']

def original_parameters(path):
 node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=='params' for k in n.targets));env={};exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env);return env['params']
EP=original_parameters(S/'fit.py');XP=original_parameters(S/'fit_exit.py');RPAR=json.loads((R/'trained/model_metadata.json').read_text())

class LN01R1Receiver:
 def __init__(self,front):self.front=front;self.q=front.q;self.lanes={};self.teachers={};self.policy={};self.historical={}
 def refs(self,b):
  q=self.q;groups={};paths={}
  for r in self.front.records:
   if r['book']!=b:continue
   f,e,j,s=map(int,(r['fill'],r['exit'],r['ready'],r['side']))
   if not 0<f<e<j<len(q) or q['t'][e]-q['t'][f]>30000 or np.any(np.diff(q['t'][f:e+1])>2000):continue
   v=q['b'][f:e+1].astype('i8')-int(q['a'][f])-2 if s==0 else int(q['b'][f])-q['a'][f:e+1].astype('i8')-2
   if v[-1]!=int(r['cash']):continue
   # Native signed marks through actual selected endpoint; never extend Actual.
   trade=int(r['identity'][0]);groups.setdefault(trade,[]).append(r);paths[(trade,s)]=v
  rows=[];metrics=[]
  for trade,rs in groups.items():
   if b!=0:
    if len(rs)!=2 or len({r['side'] for r in rs})!=2:continue
    rs=sorted(rs,key=lambda r:int(r['cash'])*(1 if b==1 else -1),reverse=True)
    if rs[0]['cash']==rs[1]['cash'] or int(rs[0]['cash'])*(1 if b==1 else -1)<=0:continue
   elif len(rs)!=1:continue
   r=rs[0];s=int(r['side']);f,e,j=map(int,(r['fill'],r['exit'],r['ready']));v=paths[trade,s];o=v*(-1 if b==2 else 1)
   rows.append((trade,f,int(q['t'][f]),int(q['t'][e]),1 if s==0 else -1,int(q['t'][j]),int(r['cash'])))
   metrics.append((int(v.max()),int(v.min()),int(o.max()),int(o.min())))
  order=sorted(range(len(rows)),key=lambda i:(rows[i][2],rows[i][1],rows[i][0]));return np.asarray([rows[i] for i in order],'i8').reshape(-1,7),np.asarray([metrics[i] for i in order],'i8').reshape(-1,4)
 def teacher(self,b,gz,raw,tmp):
  refs,metrics=self.refs(b);p=tmp/f'refs{b}';np.savetxt(p,refs[:,:5],fmt='%d');assert len(refs)>0
  a=run('ln01_source_scan',[gz,'train',p],T);r=run('ln_r1_source_rebuild',[raw,'train',p],RT)
  def valid(arr,label):
   # Exact original nearest, strict tie/ambiguity censor. Missing negative population stays unknown.
   match=np.full(len(arr),-1,'i8');ready=np.full(len(arr),-1,'i8')
   for i,row in enumerate(arr):
    if not row[label]:continue
    v=np.abs(refs[:,2]-int(row['fill']));d=v.min();ix=np.flatnonzero(v==d)
    if d>1000 or len(ix)!=1:continue
    j=int(ix[0]);rr=refs[j];expected=1 if rr[4]==1 else 2
    if int(row[label])!=expected or int(row['t'])>=rr[3] or int(row['fill'])>rr[3]:continue
    match[i]=j;ready[i]=max(int(rr[5]),int(row['fill'])+1000)
   return match,ready
  ia,ta=valid(a,'label');ir,tr=valid(r,'y');known=ia>=0
  assert np.allclose(a['hold'][known],(refs[ia[known],3]-refs[ia[known],2])/1000,atol=1e-5)
  return dict(refs=refs,metrics=metrics,ln01=a,ln01_match=ia,ln01_ready=ta,r1=r,r1_match=ir,r1_ready=tr,complete_population=False)
 def learner_inputs(self,key,cutoff):
  lane=self.lanes[key];b,s=lane['teacher'];d=self.teachers[b];a=d['ln01'];ia=d['ln01_match'];ok=(ia>=0)&(d['ln01_ready']<cutoff);a=a[ok];m=d['metrics'][ia[ok]];y=a['label'];x=a['x'];hx=np.column_stack([x,np.where(y==1,1,-1)]).astype('f4');hy=np.log(np.maximum(.001,a['hold']));r=d['r1'];kr=(d['r1_match']>=0)&(d['r1_ready']<cutoff);r=r[kr]
  def packet(x,y,params,rounds,weight=None,**extra):return dict(x=x,y=y,params=params,num_boost_round=rounds,weight=weight,source_book=b,recipient=key,fit_allowed=False,complete_population=False,**extra)
  # Original LN01 quantile formulas on book-oriented executable extrema. Signed extrema retained separately.
  out={'entry':packet(x,y,dict(EP,objective='multiclass',num_class=3),24,np.where(y==0,96,8),requires_complete_background=True), 'hold':packet(hx,hy,dict(EP,objective='quantile',alpha=.5),20), 'favorable':packet(hx,np.log1p(np.maximum(0,m[:,2])),dict(XP,alpha=.5),20,signed_extrema=m[:,:2]), 'adverse':packet(hx,np.log1p(np.maximum(0,-m[:,3])),dict(XP,alpha=.8),20,signed_extrema=m[:,:2])}
  for name,col in [('LN04_R1','struct'),('LN12_R1','geom')]:out[name]=packet(r[col],r['y'],RPAR[name]['parameters'],32,r['w'],requires_complete_background=True,reconstruction_not_original=True)
  return out
 def envelope_policy(self,m,raw):
  # Exact inherited LN01 run.cpp exit conditions, no forced sample-tail close.
  # Native quote/settlement bounds are stricter than the original research run.
  q=self.q;t=q['t'];f,e,ready,b,side=map(int,(m['fill'],m['exit'],m['ready'],m['book'],m['side']))
  if b==0:
   if not f<e<ready:return dict(known=False,request=-1,exit=-1,reason='actual_endpoint_unavailable')
   end=e
  else:end=min(ready-1,int(np.searchsorted(t,t[f]+30000,'right'))-1)
  if end<=f:return dict(known=False,request=-1,exit=-1,reason='endpoint_unavailable')
  dur=max(1,int(np.floor(1000*np.exp(raw[0])+.5)));target=max(1.,float(np.expm1(raw[1])));risk=max(1.,float(np.expm1(raw[2])));due=int(t[f])+dur;px=int(q['a'][f] if side==0 else q['b'][f]);j=f
  def mark(i):return int(q['b'][i])-px-2 if side==0 else px-int(q['a'][i])-2
  while j<=end:
   z=int(np.searchsorted(t,t[j],'right')) # actual next strictly-later group
   if z>end:break
   if t[z]-t[z-1]>2000:return dict(known=False,request=-1,exit=-1,reason='gap')
   v=mark(z-1)
   if t[z-1]>=due or v>=target or v<=-risk:return dict(known=True,request=z-1,exit=z,signed_cash=mark(z),due_ms=due,target=target,risk=risk,reason='timer' if t[z-1]>=due else 'favorable' if v>=target else 'adverse')
   j=z
  return dict(known=False,request=-1,exit=-1,reason='no_eligible_exit_before_endpoint',due_ms=due,target=target,risk=risk)
 def read(self,key,cutoff):return tuple(p for p in self.lanes[key]['paths'] if p['ready_ms']<cutoff)
 def connect(self):
  import pandas as pd
  q=self.q;stats=Counter();books=Counter();cutoff=int(q['t'][-1])+1
  # Shared disk-backed output, original continuous scanner state.
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);gz=root/'q.gz';raw=root/'q.bin';quotes(q,gz);q.tofile(raw)
   a=run('ln01_recipient_tap',[gz,'score',*MODELS],F);p=run('ln_r1_source_rebuild',[raw,'probe'],P);r=run('ln_r1_source_rebuild',[raw,'score',*R1MODELS],B)
   assert np.array_equal(p['t'],r['t']) and np.array_equal(p['fill'],r['fill']);assert np.isfinite(a['x']).all() and np.isfinite(a['envelope']).all() and np.isfinite(r['p']).all()
   assert np.all(a['t']<a['fill']) and np.all(np.diff(a['t'])>0) and np.all(p['t']<p['fill']);self.streams=(a,p,r)
   cal=json.loads((S/'calibration.json').read_text())['selected'];csv=root/'policy.csv';out=subprocess.run([str(W/'ln01_source_run'),str(gz),str(cal['hi']),str(cal['lo']),*map(str,MODELS)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);csv.write_bytes(out.stdout);policy=pd.read_csv(csv);port=subprocess.check_output([str(W/'ln01_source_portfolio'),str(gz),str(csv)]).decode();portfolio=np.loadtxt(port.splitlines(),delimiter=',',dtype='i8',ndmin=2);assert portfolio[0,2]==sum(policy.kind.isin(['X','C'])) and portfolio[0,5]==policy.loc[policy.kind.isin(['X','C']),'net_cents'].sum() and np.all(portfolio[:,1]==portfolio[:,2]);self.policy['LN01']=policy
   for b in range(3):self.teachers[b]=self.teacher(b,gz,raw,root)
  config=json.loads((R/'trained/selected.json').read_text())
  for j,n in enumerate(('LN04_R1','LN12_R1')):
   c=config[n];v=r['p'][:,j*2:j*2+2];ix=emit(r['fill'],v,c['hi'],c['lo'],c['mode']);self.policy[n]=np.column_stack([r['t'][ix],r['fill'][ix],np.where(v[ix,0]>=v[ix,1],1,-1)])
   # Actual archived proposal records preserve original forward split and exact reported counts.
   hist=[]
   for m in range(5,10):
    h=pd.read_csv(R/'trained'/f'{n}_proposals_{m:02}.csv.gz');assert (h.decision_time_msc<h.fill_time_msc).all() and set(h.side.unique())<={-1,1};assert h.decision_time_msc.is_monotonic_increasing
    hist.append(dict(month=m,rows=len(h),stage='calibration' if m==5 else 'historical_forward_diagnostic'))
   assert hist[0]['rows']==c['proposals'];self.historical[n]=hist
  for lane in self.front.lane_map:
   key=ast.literal_eval(lane['key']);b,s=lane['teacher'];paths=[]
   for j in lane['paths']:
    m=self.front.records[j];f=int(m['fill']);now=int(q['t'][f]);i=int(np.searchsorted(a['t'],now,'left'))-1;k=int(np.searchsorted(p['t'],now,'left'))-1
    if min(i,k)<0 or a['fill'][i]>now or p['fill'][k]>now:continue
    pol=self.envelope_policy(m,a['envelope'][i,s]);stats['envelope_policy_known']+=int(pol['known']);stats['envelope_policy_censored']+=int(not pol['known']);stats['envelope_policy_book_'+str(b)]+=int(pol['known']);paths.append(dict(original_signed_envelope_policy=pol,identity=tuple(m['identity']),ready_ms=int(q['t'][m['ready']]),signed_cash=int(m['cash']),objective_cash=int(m['cash'])*(-1 if b==2 else 1),ln01_feature=a['x'][i],ln01_direction=a['p'][i,:3],ln01_envelope=a['envelope'][i,s],r1_structure=p['struct'][k],r1_geometry=p['geom'][k],r1_predictions=r['p'][k],decision_ms=(int(a['t'][i]),int(p['t'][k])),reference_only=True))
   self.lanes[key]=dict(teacher=(b,s),paths=paths);stats['paths']+=len(paths);books[b]+=len(paths);bindings=self.learner_inputs(key,cutoff);stats['learner_bindings']+=len(bindings);stats['known_ln01_teacher_deliveries']+=len(bindings['entry']['y']);stats['known_r1_teacher_deliveries']+=len(bindings['LN04_R1']['y']);stats['maturity_rejections']+=len(paths)-len(self.read(key,int(q['t'][0])));assert not self.learner_inputs(key,int(q['t'][0]))['entry']['y'].size
  teachers={str(b):dict(reference_paths=len(d['refs']),ln01_sampled_rows=len(d['ln01']),ln01_known=int((d['ln01_match']>=0).sum()),r1_sampled_rows=len(d['r1']),r1_known=int((d['r1_match']>=0).sum())) for b,d in self.teachers.items()}
  return dict(stats,recipient_origins=len(self.lanes),nonempty_origins=sum(bool(l['paths']) for l in self.lanes.values()),recipient_lanes=len({k[0] for k in self.lanes}),book_deliveries=dict(books),ln01_candidate_rows=len(a),r1_candidate_rows=len(p),ln01_original_policy_proposals=int(sum(policy.kind=='P')),ln01_original_policy_settlements=int(sum(policy.kind.isin(['X','C']))),original_portfolio_capacities=portfolio[:,0].tolist(),portfolio_reference_settlements=portfolio[:,2].tolist(),r1_reference_policy_requests={k:len(self.policy[k]) for k in ('LN04_R1','LN12_R1')},historical_r1_proposals=self.historical,teachers=teachers,fit_called=False,authority_changed=False,complete_independent_population=False,original_ln04_ln12_recovered=False)
