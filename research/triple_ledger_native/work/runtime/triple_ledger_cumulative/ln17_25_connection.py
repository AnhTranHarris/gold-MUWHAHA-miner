"""Original LN17–25 frozen scanner/recipient and bounded teacher connection.
No model fitting or authority. The frozen Jan–Apr banks are diagnostic on Feb.
Candidate clocks stay separate from actual fills; off-window labels are unknown
on an incomplete native opportunity sample. No virtual cash credits the account.
"""
from pathlib import Path
from collections import Counter
import ast, gzip, hashlib, json, subprocess, tempfile
import numpy as np
from ln17_25_build import W,O,SPECS

HZ=np.array([5000,10000,15000,20000,30000,45000,60000,180000],dtype='i8')
AUXD=np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(754,)),('aux','<f4',(8,5))]); MICROD=np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(754,)),('micro','<f4',(72,)),('target','<f4',(5,)),('pad','V4')])

def original_function(path,name):
 node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name);node.decorator_list=[];env={'np':np};exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env);return env[name]
emit=original_function(O/'LN17_LN19/grade_base.py','emit');phase_apply=original_function(O/'LN23_LN25/context.py','apply')

def quotes(q,p):
 with gzip.open(p,'wt',compresslevel=1) as f:
  f.write('time,time_msc,bid,ask\n')
  for i in range(0,len(q),100000):
   a=q[i:i+100000];np.savetxt(f,np.c_[a['t']//1000,a['t'],a['b']/100.,a['a']/100.],fmt=['%d','%d','%.2f','%.2f'],delimiter=',')

def run(exe,args,dtype):
 # Keep the entire original scanner invocation continuous. The packed records
 # are mapped from scratch storage instead of duplicating stdout into Python RAM.
 # Private writable mappings preserve existing teacher-mask writes, and the
 # file is released automatically when its last NumPy view is released.
 dtype=np.dtype(dtype)
 with tempfile.TemporaryFile(dir=W.parent) as out:
  subprocess.run([str(W/exe),*map(str,args)],check=True,stdout=out,stderr=subprocess.PIPE)
  size=out.tell();assert size%dtype.itemsize==0,(exe,size,dtype.itemsize)
  return np.memmap(out,dtype=dtype,mode='c',shape=(size//dtype.itemsize,)) if size else np.empty(0,dtype)

def map_records(path,dtype):
 """Map native output with the original packed layout; permit scratch cleanup.
 No row resampling or scanner resets. Private writes cannot modify source bytes.
 """
 dtype=np.dtype(dtype);size=Path(path).stat().st_size
 if size%dtype.itemsize:raise ValueError(f'invalid packed record size: {path}')
 return np.memmap(path,dtype=dtype,mode='c',shape=(size//dtype.itemsize,)) if size else np.empty(0,dtype)

def scan(path):
 streams={};policies={}
 for name,(d,cpp,width,models,fields) in SPECS.items():
  model_names=tuple(m for m in models if m not in ('forecast','control_aux')) if name=='ln22' else models;n=2*len(model_names)
  dtype=np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(n,)),('x','<f4',(width,))]);a=run(name+'_recipient_tap',[path,'score',*[O/d/(m+'.txt') for m in models]],dtype)
  assert len(a) and np.all(a['t']<a['fill']) and np.all(np.diff(a['t'])>0) and np.isfinite(a['x']).all() and np.isfinite(a['p']).all(),name
  assert np.min(a['p'])>=0 and np.max(a['p'].reshape(-1,n//2,2).sum(2))<=1.000001,name
  streams[name]=a
  settings={'ln17':['grid_selected.json'],'ln18':['kernel_selected.json'],'ln19':['graph_selected.json'],'ln20':['aux_selected.json'],'ln21':['selected.json'],'ln22':['innov_selected.json'],'ln23_24':['selected.json','selectedelastic.json','selectedctx.json']}[name]
  for fn in settings:
   z=json.loads((O/d/fn).read_text());z=list(z.values()) if isinstance(z,dict) else z
   for row in z:
    k=row['name'];p=None
    if k.startswith('context'):
     import csv
     ratio=np.array([float(x['correction']) for x in csv.DictReader((O/d/'phase_context_fit.csv').open())],'f4');p=phase_apply(a,ratio,int(k[7:])/100,model_names.index('proto'))
    elif k in model_names:p=a['p'][:,2*model_names.index(k):2*model_names.index(k)+2].copy()
    if p is None:continue
    # original policy hysteresis on the original continuous candidate stream
    ix=emit(a['fill'],p,float(row.get('hi',row.get('h'))),float(row.get('lo',row.get('l'))),int(row['mode']));policies[name+':'+k]=(a['t'][ix],a['fill'][ix],np.argmax(p[ix],1))
 return streams,policies

class LN1725Receiver:
 def __init__(self,frontier):self.front=frontier;self.q=frontier.q;self.lanes={};self.teachers={};self.streams={};self.policies={}
 def valid(self,r):
  f,e,j,b,s=map(int,(r['fill'],r['exit'],r['ready'],r['book'],r['side']));q=self.q
  if not 0<f<e<j<len(q):return False
  v=int(q['b'][e])-int(q['a'][f])-2 if s==0 else int(q['b'][f])-int(q['a'][e])-2
  return v==int(r['cash']) and q['t'][e]-q['t'][f]<=30000
 def references(self,b):
  # One selected side per trade, original multiclass reference semantics.
  # Profit maximizes signed cash; loss minimizes it. Ties stay ambiguous.
  groups={}
  for r in self.front.records:
   if r['book']==b and self.valid(r):groups.setdefault(r['identity'][0],[]).append(r)
  out=[]
  for rs in groups.values():
   if b:
    if len({r['side'] for r in rs})!=2:continue
    rs=sorted(rs,key=lambda r:r['cash']*(1 if b==1 else -1),reverse=True)
    if rs[0]['cash']==rs[1]['cash']:continue
   r=rs[0]
   if b and int(r['cash'])*(1 if b==1 else -1)<=0:continue
   f,e,j=r['fill'],r['exit'],r['ready'];q=self.q
   out.append((r['identity'][0],f,int(q['t'][f]),int(q['t'][e]),1 if r['side']==0 else -1,int(q['t'][j]),int(r['cash'])))
  return np.asarray(sorted(out,key=lambda a:(a[2],a[1],a[0])),dtype='i8').reshape(-1,7)
 def teacher(self,b,path,root):
  refs=self.references(b);p=root/f'book{b}.txt';np.savetxt(p,refs[:,:5],fmt='%d');out={'references':refs,'fit_ready':False,'complete_population':False}
  if not len(refs):return out
  specs=[('sync','ln17_recipient_tap',np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('on','<i4'),('barrier','<i4'),('x','<f4',(616,))]),[]),('kernel','ln18_recipient_tap',np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('on','<i4'),('barrier','<i4'),('x','<f4',(754,))]),[]),('aux','ln20_original_teacher',AUXD,[]),('micro','ln21_recipient_tap',MICROD,[]),('trajectory','ln23_24_recipient_tap',np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(198,))]),[]),('innovation','ln22_recipient_tap',np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(58,)),('base','<f4',(2,))]),[O/'LN20_LN22'/f'{x}.txt' for x in ('control_aux','micro_supervised','forecast')])]
  for key,exe,dtype,args in specs:
   a=run(exe,[path,'train',*args,p],dtype) # exact original sampling, no fit
   y=a['y'];m=np.zeros(len(a),bool);ends=np.full(len(a),-1,'i8');jref=np.full(len(a),-1,'i8')
   for i,t in enumerate(a['fill']):
    ids=np.flatnonzero(abs(refs[:,2]-t)<=1000)
    if len(ids)!=1 or not y[i]:continue
    j=ids[0];r=refs[j];expected=1 if r[4]==1 else 2;end=r[3] if b==0 else r[5]
    if y[i]!=expected or a['t'][i]>=end or t>end:continue
    m[i]=True;jref[i]=j;ends[i]=end
   # Store signed labels unchanged; censor all endpoints after book horizon.
   if key=='aux':
    known=(a['aux'][:,:,0]>0)&m[:,None]&(a['fill'][:,None]+HZ[None,:]<ends[:,None]);a['aux'][~known]=0
   elif key=='micro':
    known=(a['target'][:,0]>0)&m&(a['fill']<=ends);a['target'][~known]=0
   else:known=np.zeros(len(a),bool)
   out[key]=dict(rows=a,known_entry=m,known_aux=known,reference_row=jref,reference_only=(key=='innovation'))
  return out
 def learner_contracts(self,key,b):
  """Original data contracts and destination ownership. No training commands.
  Original scripts are preserved unmodified; inputs include masks which must be
  resolved before staging complete original-format training files. Innovation
  and phase learners additionally require matching earlier independent banks.
  """
  jobs={}
  specs=(('LN17_LN19','fit.py','sync',('neutral','fibonacci','uniform')),('LN17_LN19','fit_kernel.py','kernel',('event_kernel','kernel_only')),('LN17_LN19','graph_fit.py','kernel',('additive','graph')),('LN20_LN22','fit_aux.py','aux',('control_aux','frozen_aux','joint_aux')),('LN20_LN22','fit_micro.py','micro',('micro_control','micro_supervised')),('LN20_LN22','fit_forecast.py','micro',('forecast',)),('LN20_LN22','fit_innov.py','innovation',('forecast_control','innovation')),('LN23_LN25','fit.py','trajectory',('control','proto','contrast','teacher','hard','aligned','elastic')),('LN23_LN25','context.py','trajectory',('phase_context',)))
  for d,script,kind,variants in specs:
   a=self.teachers[b].get(kind)
   if a is None:continue
   for variant in variants:
    jobs[variant]=dict(script=O/d/script,recipient=key,source_book=b,variant=variant,packet=a,requires_complete_chronology=True,requires_independent_prior=variant in ('micro_control','micro_supervised','forecast_control','innovation','phase_context','hard'),fit_allowed=False)
  return jobs
 def mature_paths(self,key,cutoff_ms):
  """Recipient-facing read: neither virtual objective nor Actual cash before maturity."""
  return tuple(p for p in self.lanes[key]['paths'] if p['ready_ms']<cutoff_ms)
 def mature_teacher(self,key,kind,cutoff_ms):
  """Strict source-book reference maturity. The incomplete negative population
  is never converted to a complete set of eligible examples."""
  lane=self.lanes[key];p=lane['teacher_data'][kind];r=lane['teacher_data']['references'];j=p['reference_row'];ok=p['known_entry']&(j>=0);k=np.flatnonzero(ok);ok[k]=r[j[k],5]<cutoff_ms
  return dict(rows=p['rows'][ok],known_aux=p['known_aux'][ok],reference_only=p['reference_only'],complete_population=False)
 def connect(self,*,legacy_teacher=True):
  q=self.q;stats=Counter();by=Counter();
  # Continuous scanner invocation; no quote-count cutoff or state reset.
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);p=root/'q.gz';quotes(q,p);self.streams,self.policies=scan(p)
   for b in range(3):
    # The ordinary cumulative driver now uses complete admission-journal
    # learners. Keep the previous sparse teacher scan only for legacy reference tests.
    self.teachers[b]=self.teacher(b,p,root) if legacy_teacher else {'references':self.references(b),'fit_ready':False,'complete_population':False}
  for lane in self.front.lane_map:
   key=ast.literal_eval(lane['key']);b,s=lane['teacher'];paths=[]
   for i in lane['paths']:
    r=self.front.records[i];f=int(r['fill']);ready=int(r['ready']);assert 0<f<ready<len(q);now=int(q['t'][f]);snap={}
    for name,a in self.streams.items():
     # Last complete original observation group strictly before native fill.
     # Candidate next quote is metadata, never passed as a predictor.
     j=int(np.searchsorted(a['t'],now,'left'))-1
     if j<0 or a['fill'][j]>now:continue
     snap[name]=dict(decision_ms=int(a['t'][j]),candidate_fill_ms=int(a['fill'][j]),native_fill_ms=now,feature=a['x'][j],frozen_reference=a['p'][j],exact_candidate_fill=bool(a['fill'][j]==now))
     stats['feature_deliveries']+=1;stats['frozen_direction_coordinates']+=len(a['p'][j]);stats['exact_candidate_fill']+=int(a['fill'][j]==now)
    if len(snap)!=len(SPECS):continue
    paths.append(dict(identity=tuple(r['identity']),ready_ms=int(q['t'][ready]),signed_cash=int(r['cash']),objective_cash=int(r['cash'])*(-1 if b==2 else 1),snapshots=snap,reference_only=True))
   self.lanes[key]=dict(teacher=(b,s),paths=paths,teacher_data=self.teachers[b],learner_contracts=self.learner_contracts(key,b));stats['paths']+=len(paths);by[b]+=len(paths)
  t={str(b):dict(references=len(v['references']),aux_rows=len(v.get('aux',{}).get('rows',[])),micro_rows=len(v.get('micro',{}).get('rows',[])),known_entry=int(v.get('aux',{}).get('known_entry',np.array([])).sum()),known_horizon=int(v.get('aux',{}).get('known_aux',np.array([])).sum()),known_micro=int(v.get('micro',{}).get('known_aux',np.array([])).sum())) for b,v in self.teachers.items()}
  return dict(stats,recipient_origins=len(self.lanes),nonempty_origins=sum(bool(v['paths']) for v in self.lanes.values()),recipient_lanes=len({k[0] for k in self.lanes}),by_book=dict(by),candidate_rows={k:len(v) for k,v in self.streams.items()},frozen_policy_variants=len(self.policies),frozen_policy_selections={k:len(v[0]) for k,v in self.policies.items()},teacher=t,learner_contracts=sum(len(v['learner_contracts']) for v in self.lanes.values()),sampled_teacher_rows={str(b):{k:dict(rows=len(p['rows']),known_entry=int(p['known_entry'].sum())) for k,p in v.items() if isinstance(p,dict)} for b,v in self.teachers.items()},fit_called=False,authority_changed=False,reference_only=True,independent_full_training_ready=False)
