"""Original RANGE03 directional and RANGE04 formation/cohort/confirmation receivers.
All model decisions are frozen research references; no live/fit authority.
Native population is not represented as archived R64 schedule parity.
"""
import ctypes as C,types,json,inspect,textwrap,zipfile,io
from collections import Counter
import numpy as np
from range01_native_connection import W,D as D1,L as L1,LL as LOSS,R as R1,TARGETS,ptr,gaps,packet
from h04_pretraining import original_defs
from hft02_03_connection import DeferredCall
D3=D1.parent/'HFT_RANGE03';D4=D1.parent/'HFT_RANGE04';P=C.c_void_p;I=C.c_int
S=C.CDLL(str(W/'range03_original_scan.so'));S.scan.argtypes=[P,I,P,I,P,P,P]
MO=C.CDLL(str(W/'range03_memory.so'));MO.replay.argtypes=[I]+[P]*7+[C.c_double,C.c_double,P,P]
AD=C.CDLL(str(W/'range04_adapt.so'));AD.adaptive.argtypes=[P]*7+[I]+[P]*2;AD.adaptive.restype=I
CO=C.CDLL(str(W/'range04_cohort.so'));CO.cohort.argtypes=[P]*4+[I,P]
CF=C.CDLL(str(W/'range04_confirmation.so'));CF.observe.argtypes=[P,I,P,I,I,P,P,P]
B=original_defs(W/'original_v12/research.py',('basis',),(),dict(np=np))['basis']
M=original_defs(D3/'models.py',('feature','solve','split','fit','predict','calibrate'),(),dict(np=np));MN=types.SimpleNamespace(**M)
U=original_defs(D3/'menu.py',('feat','fit','predict','cal'),(),dict(np=np,M=MN,AI=np.array([0,2,4,6,7,8,9,10,12,14,16,17,18,19,20]),A=15));U['TARGET']=TARGETS[U['AI']]+np.where(U['AI']>=11,15,0)
UN=types.SimpleNamespace(**U)
H=original_defs(D4/'range04_model.py',('features','base','split','labels','solve','fit','predict','adapt','scores','nominate','cal'),('A','K','PROJ','rng'),dict(np=np,M=MN,U=UN,L=AD,C=C,ptr=ptr))
# Keep original per-path maturity (>= source 32s, actual observed readiness).
orig=H['adapt'];src=textwrap.dedent(inspect.getsource(orig));src=src.replace("a['time']+32000", "a['maturity_ms']");exec(compile(src,str(D4/'range04_model.py')+':native-maturity','exec'),H)
HN=types.SimpleNamespace(**H)
CC=original_defs(D4/'cohort.py',('base','score'),(),dict(np=np,R=HN,oldbase=H['base']))
# Clone original functions with cohort base for this branch only.
CH=dict(H);CH['base']=CC['base'];CH['predict']=types.FunctionType(H['predict'].__code__,CH);CH['fit']=types.FunctionType(H['fit'].__code__,CH);CN=types.SimpleNamespace(**CH);CC['R']=CN
J=original_defs(D4/'confirm.py',('feat','fit','predict','select','calibrate'),('AI','A','DEL'),dict(np=np,R=HN,M=MN))
def bank(path):
 with np.load(path,allow_pickle=False) as a:return {k:a[k] for k in a.files}
def coeff(z,tag):return {k:z[tag+'_'+k] for k in ('0','1','teacher0','teacher1')}
def feature_packets(q,f,g_override=None):
 f=np.ascontiguousarray(f,'i4');assert np.all(np.diff(f)>=0) and f.min()>0 and f.max()<len(q)
 dc=np.zeros((len(f),2,80),'f4');x=np.zeros((len(f),60),'f4');g=np.zeros(len(f),'i4');S.scan(ptr(q),len(q),ptr(f),len(f),ptr(dc),ptr(x),ptr(g))
 if g_override is not None:
  for i,v in enumerate(f):
   if int(v) in g_override and g_override[int(v)]==0:g[i]=0
 z=np.stack([B(dc,x,g,s) for s in (0,1)],1);a=np.column_stack([f-1,np.full(len(f),-1,'i4')]).astype('i4');fast=np.zeros((len(f),2,82),'f4');d=np.ascontiguousarray(f-1);zero_side=np.zeros(len(f),'i1');L1.features(ptr(q),len(q),ptr(d),ptr(zero_side),ptr(a),len(f),ptr(fast));return z,fast[:,0,4:].copy(),g

def menu(q,f,end,loss=False,ai=None):
 t=q[:end];gg=gaps(t);ai=U['AI'] if ai is None else ai;n=len(ai);req=np.zeros((2,n),'i4');v=np.zeros((2,n,3),'i4');k=np.zeros_like(v,bool);lib=LOSS if loss else L1;ff=np.array([f],'i4');rr=np.zeros(1,'i4')
 for s in (0,1):
  side=np.array([s],'i1');anc=np.full((1,2),-1,'i4');rq=np.zeros((1,2,21),'i4');lib.requests(ptr(t),len(t),ptr(ff),ptr(side),ptr(rr),1,ptr(anc),ptr(rq));req[s]=rq[0,0,ai]
  for j,r in enumerate(req[s]):
   vv,kk,_,_=R1['grade'](t,gg,ff,side,np.array([r],'i4'));v[s,j]=vv[0];k[s,j]=kk[0]
 if loss:v=-v
 return req,v,k

class Range0304Receiver:
 def __init__(self,seq):
  self.seq=seq;self.q=seq.q;self.month=seq.month;self.lanes={};self.cache={};self.cohort={}
  # Original R64 provenance applies only to exact matched fill anchors.
  p='/mnt/data/AOVL30_v11_trajectory_opportunity_research.zip';self.g_override={}
  import os
  if os.path.exists(p):
   with zipfile.ZipFile(p) as a:
    rows=np.load(io.BytesIO(a.read('AOVL30_v11/R55_balanced_actual.npz')))['rows'];rows=rows[rows['month']==self.month];self.g_override={int(f):int(pop) for f,pop in zip(rows['entry_ordinal'],rows['population'])}
  allr={tuple(p['record']['identity']):p for lane in seq.lanes.values() for p in lane['paths']};f=np.array(sorted({int(p['record']['fill']) for p in allr.values()}),'i4');z,x,g=feature_packets(self.q,f,self.g_override);self.geometry={int(k):(z[i],x[i],g[i]) for i,k in enumerate(f)}
  # Original cohort kernel on the independent bounded book opportunity population.
  gap=np.ascontiguousarray(gaps(self.q),'i4')
  for b in (0,1,2):
   p=sorted((p for p in allr.values() if p['record']['book']==b),key=lambda p:(p['record']['fill'],p['record']['identity']));ff=np.array([a['record']['fill'] for a in p],'i4');ss=np.array([a['record']['side'] for a in p],'i1');x=np.zeros((len(p),48),'f4');CO.cohort(ptr(self.q),ptr(gap),ptr(ff),ptr(ss),len(p),ptr(x));self.cohort.update({tuple(a['record']['identity']):x[i] for i,a in enumerate(p)})
  self.prev=bank(W/'original_v12'/f'path_heads_{self.month}.npz') if self.month>1 else None
 def data(self,path):
  r=path['record'];ident=tuple(r['identity']);b,s,f,ex,ready=(int(r[k]) for k in ('book','side','fill','exit','ready'));q=self.q;end=(ex+1 if path['valid'] else f+1) if b==0 else ready+1;z,fast,g=self.geometry[f];adv=0. if self.prev is None else float(z[1]@self.prev['1_exclusive']-z[0]@self.prev['0_exclusive'])
  req,y,k=menu(q,f,end);o_req,o_y,o_k=menu(q,f,end,True) if b==2 else (req.copy(),y.copy(),k.copy())
  ref=packet(q,path,self.seq.reference_exits);rq=ref['req'][0,0,0];rv=ref['y'][0,0,0];rk=ref['k'][0,0,0];k &= path['valid'];o_k &= path['valid']
  if b==0:
   k[1-s]=False;o_k[1-s]=False;k[s]&=rk;o_k[s]&=rk
  if not path['valid']:rk=np.zeros(3,bool)
  # Actual and virtual comparisons retain native provenance; signed and oriented targets separate.
  d=dict(f=f,s=s,z=z,fast=fast,g=g,adv=adv,ts=q['t'][f-1],time=q['t'][f],maturity_ms=max(int(q['t'][ready]),int(q['t'][f])+32000),req=req,y=y,k=k,ref=rv,rk=rk,rq=rq,cohort=self.cohort[ident]);o=dict(d,req=o_req,y=o_y,k=o_k,ref=-rv if b==2 else rv)
  conf={}
  for delay in J['DEL']:
   d0=np.full(1,-1,'i4');f0=d0.copy();x=np.zeros((1,24),'f4');CF.observe(ptr(q[:end]),end,ptr(np.array([f],'i4')),1,delay,ptr(d0),ptr(f0),ptr(x));ok=f0[0]>=0
   cr=np.full((2,6),-26501,'i4');cy=np.zeros((2,6,3),'i4');ck=np.zeros_like(cy,bool);oy=cy.copy();oky=ck.copy();orr=cr.copy()
   if ok:
    cr,cy,ck=menu(q,int(f0[0]),end,False,J['AI']);orr,oy,oky=menu(q,int(f0[0]),end,True,J['AI']) if b==2 else (cr,cy.copy(),ck.copy())
    ck &= path['valid'] and b!=0;oky &= path['valid'] and b!=0
   conf[delay]=dict(f=f0[0],d=d0[0],x=x[0],req=cr,y=cy,k=ck,objective_req=orr,objective_y=oy,objective_k=oky)
  return d,o,conf
 @staticmethod
 def stack(ps):return {k:np.ascontiguousarray(np.asarray([p[k] for p in ps])) for k in ps[0]}
 def connect(self):
  m=self.month;stats=Counter();model_month=max(2,m);b3=bank(D3/f'fit_{model_month}.npz');bm=bank(D3/f'menu_fit_{model_month}.npz');b4=bank(D4/f'fit_{model_month}.npz');bc=bank(D4/'cohort'/f'fit_{model_month}.npz');bf=bank(D4/f'confirmation_fit_{model_month}.npz');vol=float(bank(D3/f'online_prior_{model_month}.npz')['vol']);
  for key,lane in self.seq.lanes.items():
   ps=sorted(lane['paths'],key=lambda p:(p['record']['fill'],p['record']['identity']));rows=[];objs=[];cr={j:[] for j in J['DEL']};b,s=lane['teacher']
   for p in ps:
    ident=tuple(p['record']['identity'])
    if ident not in self.cache:self.cache[ident]=self.data(p)
    d,o,c=self.cache[ident];rows.append(d);objs.append(o)
    for j in cr:cr[j].append(c[j])
   if not rows:continue
   a=self.stack(rows);o=self.stack(objs);n=len(rows);i=np.arange(n);ref={};refs4={};calls=[];a3=dict(a,y=a['y'][:,:,0],k=a['k'][:,:,0]);o3=dict(o,y=o['y'][:,:,0],k=o['k'][:,:,0]);assert np.all(np.diff(a['maturity_ms'])>=0)
   if m>1:
    for tag,kind in [('original1','original'),('full1','full'),('full3','full')]:
     out,pr,teacher=M['predict'](a3,coeff(b3,tag),kind)
     for k,v in out.items():
      for name in ([k,k+'_tail'] if k=='ledger' else [k]):ref[tag+'_'+name]=np.where(v>b3[tag+'_'+name+'_tab'][a['g'],a['s']],1-a['s'],a['s']).astype('i1')
    # Original four-window online policy replay: supply actual maturity clock, not synthetic settlement.
    p=np.ascontiguousarray(pr[:,:,3]+.35*(np.clip(teacher,0,1)-.5),'f4');ctx=np.ascontiguousarray(a['g']*4+(a['fast'][:,18]>0)*2+(a['fast'][:,20]>vol),'i4')
    for th,tag in [(.15,'15'),(.50,'50')]:
     ref['prior'+tag]=np.where(p[i,1-a['s']]-p[i,a['s']]>th,1-a['s'],a['s']).astype('i1')
     for cw,name in [(0,'actual'),(.35,'dual')]:
      out=np.empty(n,'i1');qa=np.zeros(4,'i8');args=[np.ascontiguousarray(v) for v in (a['ts'],a['maturity_ms']-32000,a['s'].astype('i1'),ctx,p,a3['y'],a3['k'].astype('u1'))];MO.replay(n,*map(ptr,args),th,cw,ptr(out),ptr(qa));ref[name+tag]=out;stats['range03_memory_support']+=int(qa[2]+qa[3])
    for tag in ['menu1','menu3']:
     out,_=U['predict'](a,coeff(bm,tag))
     for k,(choice,score) in out.items():
      use=score>bm[tag+'_'+k+'_tab'][a['g'],a['s']];ref[tag+'_'+k]=(np.where(use,choice//15,a['s']),np.where(use,a['req'][i,choice//15,choice%15],a['rq']))
    scores,diag=H['scores'](a,b4);stats['range04_memory_matured']+=diag['matured'];stats['range04_memory_support']+=sum(diag['support'])
    for k,score in scores.items():
     for name in ([k,k+'_loss_preserve'] if k in ('formation_economic','ledger_economic','dual_transition') else [k]):
      sel,sc=H['nominate'](a,score);use=sc>b4[name+'_threshold'][a['g'],a['s']];refs4[name]=(np.where(use,sel//15,a['s']),np.where(use,a['req'][i,sel//15,sel%15],a['rq']))
    sel,sc=H['nominate'](a,scores['formation_economic']);refs4['unrestricted_rank']=(np.where(sc>0,sel//15,a['s']),np.where(sc>0,a['req'][i,sel//15,sel%15],a['rq']))
    for k,score in CC['score'](a,bc).items():
     for name in ([k,k+'_loss_preserve'] if k!='cohort_cash' else [k]):
      sel,sc=H['nominate'](a,score);use=sc>bc[name+'_threshold'][a['g'],a['s']];refs4[name]=(np.where(use,sel//15,a['s']),np.where(use,a['req'][i,sel//15,sel%15],a['rq']))
   else:
    ref.update({k.removesuffix('_tab'):a['s'].copy() for k in b3 if k.endswith('_tab')})
    ref.update({name+tag:a['s'].copy() for name in ('actual','dual','prior') for tag in ('15','50')})
    ref.update({k.removesuffix('_tab'):(a['s'].copy(),a['rq'].copy()) for k in bm if k.endswith('_tab')})
    refs4.update({k.removesuffix('_threshold'):(a['s'].copy(),a['rq'].copy()) for k in list(b4)+list(bc) if k.endswith('_threshold')})
    refs4['unrestricted_rank']=(a['s'].copy(),a['rq'].copy())
   # Deferred independent directional normal-equation heads, not full historical folds.
   good=o3['k'].all((1,2))&(o['maturity_ms']<int(self.q['t'][-1])+1)
   if good.any():
    y=o3['y'][good,s]/100.;rob=y.min(1);lab=np.column_stack([y,rob,rob>0,np.maximum(rob,0),np.maximum(-rob,0),rob>=5]).astype('f4')
    for kind in ('original','full'):calls.append(DeferredCall.bind(M['solve'],M['feature'](o3,s,kind)[good],lab))
   good=o['k'].all((1,2,3))&o['rk'].all(1)&(o['maturity_ms']<int(self.q['t'][-1])+1)
   if good.any():
    lab=H['labels'](o,s)[good].reshape(good.sum(),-1)
    calls.append(DeferredCall.bind(M['solve'],H['base'](o,s)[good],lab,.035));calls.append(DeferredCall.bind(M['solve'],CC['base'](o,s)[good],lab,.035))
    y=o['y'][good,s]/100.;r=o['ref'][good]/100.;d=y-r[:,None,:];rob=y.min(2);rr=r.min(1)[:,None];lab=np.stack([*np.moveaxis(d,2,0),d.min(2),rob>0,(rr<=0)&(rob>0),(rr>0)&(rob<=0),(rr>=5)&(rob<5),(rr<5)&(rob>=5)],2).reshape(good.sum(),-1).astype('f4');calls.append(DeferredCall.bind(M['solve'],U['feat'](o,s)[good],lab))
   for delay,cp in cr.items():
    c=self.stack(cp);ca=dict(a,**c);valid=c['f']>=0;pred=J['predict'](ca,{str(si):bf[f'{delay}_{si}'] for si in (0,1)}) if m>1 else {}
    if m==1:
     for name in ('cash','economic','economic_loss_preserve','direction'):
      refs4[f'confirm{delay}_{name}']=(a['s'].copy(),np.where(valid,c['req'][i,a['s'],0],-26501),valid.copy())
    for k,v in pred.items():
     for name in ([k,k+'_loss_preserve'] if k=='economic' else [k]):
      ss,j,sc=J['select'](ca,v,k);use=valid&(sc>bf[f'{delay}_{name}_tab'][a['g'],a['s']]);rr=np.where(use,j,0);side=np.where(use,ss,a['s']);refs4[f'confirm{delay}_{name}']=(side,np.where(valid,c['req'][i,side,rr],-26501),valid.copy())
    good=c['objective_k'].all((1,2,3))&valid&(np.maximum(a['maturity_ms'],a['ts']+40000)<int(self.q['t'][-1])+1)
    if good.any():
     y=c['objective_y'][good,s]/100.;v=y.min(2);lab=np.stack([v,np.maximum(-v,0),v>0,v>=5],2).reshape(good.sum(),-1).astype('f4');calls.append(DeferredCall.bind(M['solve'],J['feat'](ca,s)[good],lab,.045))
    stats['confirmation_observed']+=int(valid.sum());stats['confirmation_known']+=int(c['k'].sum())
   self.lanes[key]=dict(signed=a,objective=o,range03=ref,range04=refs4,confirmation=cr,deferred=calls)
   stats.update(paths=n,range03_requests=len(ref)*n,range04_requests=len(refs4)*n,range03_policy_interfaces=len(ref),range04_policy_interfaces=len(refs4),known_signed=int(a['k'].sum()),known_objective=int(o['k'].sum()),deferred=len(calls),exact_R64_fill_matches=sum(int(f) in self.g_override for f in a['f']))
  return dict(stats,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),fit_called=False,authority_changed=False,reference_only=True,cohort_population='bounded native book opportunities',full_original_teacher_folds=False)

 def independent_adaptive_state(self,key,book_predictions,book_online_predictions,volatility_cut):
        """Operational original adaptive kernels on independent book forecasts.
        Caller must supply the correct earlier-trained book banks; no borrowed
        profit weights and no automatic fitting. Outputs are research-only.
        """
        a=self.lanes[key]['objective'];n=len(a['s']);p=np.ascontiguousarray(book_predictions,'f4');q=np.ascontiguousarray(book_online_predictions,'f4')
        if p.shape!=(n,30,6) or q.shape!=(n,2) or not np.isfinite(p).all() or not np.isfinite(q).all():raise ValueError('Independent earlier-trained forecast dimensions')
        hist,support,mature,checks=H['adapt'](a,p);ctx=np.ascontiguousarray(a['g']*4+(a['fast'][:,18]>0)*2+(a['fast'][:,20]>float(volatility_cut)),'i4');args=[np.ascontiguousarray(v) for v in (a['ts'],a['maturity_ms']-32000,a['s'].astype('i1'),ctx,q,a['y'][:,:,0],a['k'][:,:,0].astype('u1'))];online={}
        for th,tag in [(.15,'15'),(.50,'50')]:
            for cw,name in [(0.,'residual'),(.35,'dual')]:
                out=np.empty(n,'i1');qa=np.zeros(4,'i8');MO.replay(n,*map(ptr,args),th,cw,ptr(out),ptr(qa));online[name+tag]=(out,qa)
        return dict(history=hist,support=support,matured=mature,online=online,fit_called=False,authority_changed=False)
