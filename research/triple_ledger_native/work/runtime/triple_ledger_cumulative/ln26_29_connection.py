"""Original LN26–29 frozen-reference chain. No fitting, no trading authority."""
from pathlib import Path
from types import SimpleNamespace
import ast,json,tempfile,subprocess,numpy as np,pandas as pd,lightgbm as lgb,numba as nb
from ln17_25_connection import W,O,quotes,run,emit,SPECS
R=W/'original_ln_later';R1=O/'LN04_LN12_R1';NAMES=['LN04_R1','LN12_R1','LN16','LN19','LN21','LN25']
D=lambda stage:R/stage/'results'
def js(p):return json.loads(p.read_text())
def func(stage,file,name,env=None,cls=None,jit=False):
 path=R/stage/file;tree=ast.parse(path.read_text());body=tree.body if cls is None else next(n.body for n in tree.body if isinstance(n,ast.ClassDef) and n.name==cls);n=next(n for n in body if isinstance(n,ast.FunctionDef) and n.name==name);n.decorator_list=[];e=dict(np=np,pd=pd,nb=nb,json=json,**(env or {}));exec(compile(ast.Module(body=[n],type_ignores=[]),str(path),'exec'),e);return nb.njit(e[name]) if jit else e[name]
def model(p):return lgb.Booster(model_file=str(p))
def predict(p,x):
 m=model(p);assert x.ndim==2 and x.shape[1]==m.num_feature(),(p,x.shape,m.num_feature());return m.predict(x,num_threads=2)
def build():
 for out,src,flags,libs in [('ln26_grid_reference',O/'LN15_LN16/grid.cpp',[],['-lz']),('ln26_r1_reference',R/'LN26/query_score.cpp',['-I',str(R1)],[]),('ln27_clock_reference',R/'LN27/clock.cpp',[],[])]:subprocess.run(['g++','-O2','-std=c++17','-fopenmp',*flags,str(src),*libs,'-o',str(W/out)],check=True)
RAW=lambda n:np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(n,))])
CLOCK=np.dtype([('t','<i8'),('fill','<i8'),('mask','<i4'),('x','<f4',(80,))]);SCORE=np.dtype([('t','<i8'),('fill','<i8'),('mask','<i4'),('p','<f4',(5,))]);SEL=np.dtype([('t','<i8'),('fill','<i8'),('mask','<i4'),('p','<f4',(4,)),('orig','<f4',(5,)),('parent','<f4'),('pside','<i4')]);OLD=np.dtype([('t','<i8'),('f','<i8'),('flags','i1',(5,)),('p','<f4',(2,3)),('prior','<f4',(2,)),('role','<f4')]);DEEP=np.dtype([('t','<i8'),('f','<i8'),('flags','i1',(5,)),('old','i1'),('gate','<f4'),('p','<f4',(2,3))])
def source_streams(q,root):
 q.tofile(root/'q.bin');quotes(q,root/'q.gz');grid=q['t']//250;idx=np.r_[0,np.flatnonzero(grid[1:]!=grid[:-1])+1];t=q['t'][idx];t=t[t<q['t'][-1]];np.savetxt(root/'r1_queries.txt',t,fmt='%d')
 raw={};r=run('ln26_r1_reference',[root/'q.bin','score',R1/'trained/LN04_R1.txt',R1/'trained/LN12_R1.txt',root/'r1_queries.txt'],RAW(4));raw['r1']=r;grid=O/'LN15_LN16';raw['16']=run('ln26_grid_reference',[root/'q.gz','score',*[grid/(n+'.txt') for n in ('rolling_control','fib_grid','lattice','lattice_only')]],RAW(8))
 for num,spec in [('19','ln19'),('21','ln21'),('25','ln23_24')]:
  d,cpp,width,models,_=SPECS[spec];n=2*len(models);dt=np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(n,)),('x','<f4',(width,))]);a=run(spec+'_recipient_tap',[root/'q.gz','score',*[O/d/(m+'.txt') for m in models]],dt);rr=np.empty(len(a),RAW(2 if num=='25' else n));rr['t']=a['t'];rr['fill']=a['fill'];rr['p']=a['p'][:,2:4] if num=='25' else a['p'];raw[num]=rr
 cfg_r=js(R1/'trained/selected.json');cfgs={'16':next(x for x in js(grid/'grid_selected.json') if x['name']=='lattice'),'19':next(x for x in js(O/'LN17_LN19/graph_selected.json') if x['name']=='graph'),'21':next(x for x in js(O/'LN20_LN22/selected.json') if x['name']=='micro_supervised'),'25':js(O/'LN23_LN25/selectedctx.json')['context50']};corr=pd.read_csv(O/'LN23_LN25/phase_context_fit.csv').correction.to_numpy('f4');specs=[(raw['16'],2,cfgs['16']['hi'],None),(raw['19'],1,cfgs['19']['hi'],None),(raw['21'],2,cfgs['21']['hi'],None),(raw['25'],0,cfgs['25']['h'],corr)]
 events=[]
 for k,(a,j,c,co) in enumerate([(r,0,cfg_r[NAMES[0]],None),(r,1,cfg_r[NAMES[1]],None),*[(a,j,cfgs[n],co) for (a,j,h,co),n in zip(specs,('16','19','21','25'))]]):
  p=a['p'][:,j*2:j*2+2].copy()
  if co is not None:
   total=p.sum(1);v=co[(a['t']//5000)%12]**.5;p*=(v/(1-total+v*total))[:,None]
  use=emit(a['fill'],p,float(c.get('hi',c.get('h'))),float(c.get('lo',c.get('l'))),int(c['mode']));events.append(pd.DataFrame(dict(t=a['t'][use],fill=a['fill'][use],side=np.where(p[use,0]>=p[use,1],1,-1),bit=1<<k)))
 e=pd.concat(events,ignore_index=True);g=e.groupby(['t','side'],sort=True).agg(fill=('fill','first'),lo=('fill','min'),hi=('fill','max'),mask=('bit','sum')).reset_index();assert (g.lo==g.hi).all();r0={k:g[k].to_numpy('i8') for k in ('t','fill','side','mask')};t=r0['t'];d=r0['side'];mask=r0['mask'];assert len(t)
 h=func('LN_COOP','router.py','event_history',jit=True)(t,d,mask);u,inv=np.unique(t,return_inverse=True);cc=func('LN_COOP','forensics.py','quote_context',jit=True)(q['t'],q['b'],q['a'],u)[inv];phase=(t%60000)/60000.;clock=(t%86400000)/86400000.;r0['X']=np.column_stack([h,d,np.sin(2*np.pi*phase),np.cos(2*np.pi*phase),phase,np.sin(2*np.pi*clock),np.cos(2*np.pi*clock),np.log1p(cc[:,0]),cc[:,1]*d,np.abs(cc[:,1]),np.log1p(cc[:,2]),cc[:,3]]).astype('f4')
 croot=root/'coop';croot.mkdir()
 for n,(a,j,hi,co),cfgfile in zip(('16','19','21','25'),specs,('grid_selected.json','graph_selected.json','selected.json','selectedctx.json')):
  dpath=croot/n;dpath.mkdir();a.tofile(dpath/'raw02.bin');orig={'16':grid,'19':O/'LN17_LN19','21':O/'LN20_LN22','25':O/'LN23_LN25'}[n];(dpath/cfgfile).write_bytes((orig/cfgfile).read_bytes())
  if co is not None:(dpath/'phase_context_fit.csv').write_bytes((orig/'phase_context_fit.csv').read_bytes())
 names=js(D('LN26')/'fit.json')['features'];sp=[('16',2,8,'grid_selected.json','lattice'),('19',1,4,'graph_selected.json','graph'),('21',2,6,'selected.json','micro_supervised'),('25',0,2,'selectedctx.json','context50')];x=func('LN26','research.py','augment',dict(C=croot,SPECS=sp,FN=names))(r0,2);r.tofile(root/'raw02.bin');xr=func('LN26','query_features.py','features',dict(D=root,SD=RAW(4),CFG=cfg_r,names=NAMES[:2]))(r0,2);full=np.column_stack([x,xr]).astype('f4');assert x.shape[1]==86 and full.shape[1]==100
 return r0,x,full,specs,[len(a) for a in events]
def stage26(q,root):
 r,x,full,specs,counts=source_streams(q,root);d=D('LN26');bm=model(D('LN_COOP')/'nonlinear_context.lgb');mods={n:model(d/(n+'.lgb')) for n in ['pooled','timing','direction','wait',*[f'expert{i}' for i in range(6)]]};scores=func('LN26','research.py','scores');sc=scores(r,x,mods);decode=func('LN26','research.py','decode',jit=True);pol={}
 for n,g in js(d/'selected.json')['chosen'].items():
  if g['name'] in sc[0]:
   ix=decode(r['t'],r['side'],sc[0][g['name']],sc[1],sc[2],*[g[k] for k in ('threshold','cooldown','penalty','waitcost','decay')]);pol[n]=(ix,r['side'][ix])
 ranked=func('LN26','rank_router.py','ranked',jit=True);rmods={p.stem:model(p) for p in (d/'rank').glob('*.lgb')};p=func('LN26','rank_router.py','predict',dict(BM=bm,scores=scores))(r,x,rmods,mods)
 for n,g in js(d/'rank/selected.json')['chosen'].items():
  ix,au=ranked(r['t'],r['side'],*p,*[g[k] for k in ('threshold','blend','boost','rearm','cd','pen','anchor')]);pol[n]=(ix,r['side'][ix])
 fmods={p.stem:model(p) for p in (d/'full').glob('*.lgb')};p=func('LN26','full_authority.py','predict_full',dict(BM=bm))(r,full,fmods);parent=None
 for n,g in js(d/'full/selected.json')['chosen'].items():
  ix,au=ranked(r['t'],r['side'],*p,*[g[k] for k in ('threshold','blend','boost','rearm','cd','pen','anchor')]);pol[n]=(ix,r['side'][ix]);
  if n=='full_best':parent=(r['t'][ix],r['fill'][ix],r['side'][ix],au)
 assert parent is not None and len(parent[0]);return r,x,full,p,parent,specs,pol,counts
def stage27(q,root,parent,specs):
 d=D('LN27');pt,pf,pd,auth=parent;np.savetxt(root/'query.txt',pt,fmt='%d');f=run('ln27_clock_reference',[root/'q.bin',root/'query.txt'],CLOCK);b=np.empty(len(f),SCORE)
 for k in ('t','fill','mask'):b[k]=f[k]
 x=f['x'];di=predict(d/'direct.lgb',x)[:,1:];a=predict(d/'arrival.lgb',x);s=predict(d/'direction.lgb',x);r=predict(d/'role.lgb',x);b['p']=np.column_stack([di,a*s,a*(1-s),r]);ix=np.searchsorted(b['t'],pt);assert np.array_equal(b['t'][ix],pt) and np.array_equal(b['fill'][ix],pf)
 ctx=SimpleNamespace(b=b,f=f,d=None,ix=ix,pt=pt,pd=pd.astype('i4'),auth=auth.astype('i4'),raw=specs);ctx.x=func('LN27','contextual.py','x',cls='Context').__get__(ctx);admit=func('LN27','admission.py','admit',jit=True);pol={};ps=np.zeros(len(b),'f4');psd=np.zeros(len(b),'i1');ps[ix]=predict(d/'parent_reliability.lgb',np.column_stack([x[ix],b['p'][ix],pd,np.eye(6,dtype='f4')[auth]]).astype('f4'));psd[ix]=pd
 for n,g in js(d/'selected.json').items():
  allow=((b['mask']&(1 if n=='renewal' else 2 if n=='marked' else 3))>0);v=b['p'][:,:2] if n in ('renewal','marked','direct') else b['p'][:,2:4] if n=='factor' else .5*(b['p'][:,:2]+b['p'][:,2:4]);v=v.copy();s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');s[~allow]=0;v[~allow]=0;i,ss,ch=admit(b['t'],v.max(1),s,b['p'][:,4],ps if n=='coop' else np.zeros_like(ps),psd if n=='coop' else np.zeros_like(psd),*[g[k] for k in ('threshold','ratio','cd','rearm','conflict')]);pol[n]=(b['t'][i],b['fill'][i],ss)
 selix=np.flatnonzero(((b['p'][:,:4].max(1)>=.045)&((b['mask']&3)>0))|((b['mask']&4)>0));z=np.zeros(len(selix),SEL);z['t']=b['t'][selix];z['fill']=b['fill'][selix];z['mask']=b['mask'][selix];z['orig']=b['p'][selix];xx=ctx.x(selix);z['p']=np.column_stack([predict(d/'context_joint.lgb',xx)[:,1:],predict(d/'context_novel.lgb',xx)[:,1:]]);j=np.searchsorted(selix,ix);assert np.array_equal(selix[j],ix);z['parent'][j]=predict(d/'context_parent.lgb',np.column_stack([ctx.x(ix),pd,np.eye(6,dtype='f4')[auth]]).astype('f4'));z['pside'][j]=pd
 for n,g in js(d/'integration_selected.json').items():
  v=(1-g['novel']-g['factor'])*z['p'][:,:2]+g['novel']*z['p'][:,2:]+g['factor']*z['orig'][:,2:4];s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');allow=(z['mask']&3)>0;v[~allow]=0;s[~allow]=0;i,ss,ch=admit(z['t'],v.max(1),s,z['orig'][:,4],z['parent'],z['pside'].astype('i1'),*[g[k] for k in ('threshold','ratio','cd','rearm','conflict')]);pol[n]=(z['t'][i],z['fill'][i],ss)
 return f,b,ctx,z,selix,pol,xx

def flags(t,streams,*,allow_missing_last=False):
 out=np.zeros((len(t),len(streams)),'i1')
 for j,(tt,ff,ss) in enumerate(streams):
  i=np.searchsorted(t,tt);ok=(i<len(t))&(t[np.minimum(i,len(t)-1)]==tt);assert ok.all() or (allow_missing_last and j==len(streams)-1),(j,int((~ok).sum()));out[i[ok],j]=ss[ok]
 return out

def stage28(z,ctx,selix,parent,pol):
 d=D('LN28');pflags=flags(z['t'],[parent[:3],*[pol[k] for k in ('LN27_best','LN27_balanced','LN27_robust','factor')]],allow_missing_last=True);v=np.maximum(z['p'][:,:2],z['orig'][:,2:4]);keep=np.flatnonzero((v.max(1)>=.09)|np.any(pflags!=0,axis=1));c=SimpleNamespace(b=z,t=z['t'],f=z['fill'],flags=pflags,c=ctx,fullix=selix,baseage=[z['t'][pflags[:,k]!=0] for k in range(5)],baseside=[pflags[pflags[:,k]!=0,k] for k in range(5)]);c.x=func('LN28','research.py','x',cls='Month').__get__(c)
 if any(not len(t) for t in c.baseage):raise ValueError('LN28 original prior streams require nonempty source support')
 a=np.zeros(len(keep),OLD);a['t']=c.t[keep];a['f']=c.f[keep];a['flags']=pflags[keep];a['prior']=.6*z['p'][keep,:2]+.4*z['p'][keep,2:4];a['role']=z['orig'][keep,4];role=np.empty((len(a),2,3),'f4');features=[]
 for k,s in enumerate((1,-1)):
  x=c.x(keep,s);features.append(x);a['p'][:,k]=np.column_stack([predict(d/(n+'.lgb'),x) for n in ('correct','novel','wait')]);role[:,k]=np.column_stack([predict(d/(n+'.lgb'),x) for n in ('first','subsequent','imminent')])
 score=func('LN28','decode.py','score');admit=func('LN28','decode.py','admit',jit=True);ps={};utilities={}
 for n,g in js(d/'selected.json').items():
  v,h=score(a,*[g[k] for k in ('blend','novel','protect','anyprotect')]);i,s,u=admit(a['t'],v,h,a['role'],tuple(g[k] for k in ('threshold','wait','debt','rearm','cd')));ps[n]=(a['t'][i],a['f'][i],s);utilities[n]=u
 utility=func('LN28','role_policy.py','utility');ar=func('LN28','role_policy.py','admit_role',jit=True)
 for n,g in js(d/'role_selected.json').items():
  v,s,h=utility((a,),role,*[g[k] for k in ('mix','protect','balanced','novel')]);i,sd,u=ar(a['t'],v,s,h,tuple(g[k] for k in ('threshold','boost','wait','debt','cd')));ps[n]=(a['t'][i],a['f'][i],sd);utilities[n]=u
 return a,role,features,ps,utilities

def stage29(f,b,ctx,old,role,pol,util,ln27, capture=None):
 d=D('LN29');gidx=np.array([0,1,2,3,6,7,8,9,10,11,12,13,14,15,16,20,21,22,23,24,28,29,30,31,32,36,37,38,39,40,44,45,46,47,48,68,69,70,71,72,73,74,75,76,77,78,79]);gx=func('LN29','research.py','gx',dict(GIDX=gidx))(b,f,np.arange(len(b)));g=predict(d/'gate.lgb',gx);ng=predict(d/'uncovered_gate.lgb',gx);fl=flags(b['t'],[*[pol[k] for k in ('role_primary','primary','preservation','role_subsequent')],ln27['LN27_balanced']]);oi=np.searchsorted(b['t'],old['t']);assert np.array_equal(b['t'][oi],old['t']);om=np.zeros(len(b),bool);om[oi]=True;forced=om|(fl!=0).any(1);keep=np.flatnonzero(forced|((g>=js(d/'gate_selected.json')['threshold'])&((b['mask']&3)>0)));ages=[b['t'][fl[:,k]!=0] for k in range(5)];sides=[fl[fl[:,k]!=0,k] for k in range(5)];assert all(len(t) for t in ages)
 pu=np.zeros(len(b),'f4');j=np.searchsorted(b['t'],pol['role_primary'][0]);pu[j]=util['role_primary'];c=SimpleNamespace(c=ctx,b=b,t=b['t'],f=b['fill'],g=g,flags=fl,old=om,ages=ages,sides=sides,keep=keep,o=old,r=role,oi=oi,pu=pu,pt=b['t'][j],puv=pu[j]);c.x=func('LN29','research.py','x',cls='Month').__get__(c);c.ex=func('LN29','refine.py','ex',cls='ExpertMonth').__get__(c)
 def deep(keep):
  c.keep=keep;a=np.zeros(len(keep),DEEP);a['t']=b['t'][keep];a['f']=b['fill'][keep];a['flags']=fl[keep];a['old']=om[keep];a['gate']=g[keep];xs=[]
  for k,s in enumerate((1,-1)):
   x=c.x(keep,s);xs.append(x);a['p'][:,k]=np.column_stack([predict(d/(n+'.lgb'),x) for n in ('correct','novel','subsequent')])
  c.deep=a;q=np.zeros((len(a),2),'f4');expert=[]
  for k,s in enumerate((1,-1)):
   for n,mask in zip(('parent_expert','expanded_expert','alternative_expert'),(a['flags'][:,0]==s,(a['old']==0)&(a['flags'][:,0]==0),(a['old']>0)&(a['flags'][:,0]==0))):
    ii=np.flatnonzero(mask)
    if len(ii):
     x=c.ex(ii,s);q[ii,k]=predict(d/(n+'.lgb'),x);expert.append((n,s,len(ii)))
  return a,q,xs,expert
 a,q,xs,expert=deep(keep);
 if capture is not None:
  # Preserve the actual original ExpertMonth.ex inputs, before alternate pool mutates c.
  capture['expert_features']={}
  for k,side in enumerate((1,-1)):
   for name,mask in zip(('parent_expert','expanded_expert','alternative_expert'),(a['flags'][:,0]==side,(a['old']==0)&(a['flags'][:,0]==0),(a['old']>0)&(a['flags'][:,0]==0))):
    ii=np.flatnonzero(mask);capture['expert_features'][(name,side)]=(ii,c.ex(ii,side) if len(ii) else np.empty((0,model(d/(name+'.lgb')).num_feature()),'f4'))
  capture['primary']=a;capture['deep_features']=tuple(xs);capture['gate_features']=gx;capture['gate_old']=om.copy();capture['gate_clock']=b.copy();capture['parent_policy']=pol['role_primary'];capture['baseline_policies']=[pol[n] for n in ('role_primary','primary','preservation','role_subsequent')]+[ln27['LN27_balanced']]
 ps={};utilf=func('LN29','policy.py','utility',dict(SIDES=np.array([1,-1],'i1')));ad=func('LN29','policy.py','admit',jit=True);credit=func('LN29','refine.py','credit_admit',jit=True)
 for n,v in js(d/'selected.json').items():
  x=utilf(a,*[v[k] for k in ('novel','protect','support','balanced')]);i,s,u=ad(a['t'],x,a['flags'],a['old'],a['gate'],np.ascontiguousarray(a['p'][:,:,2]),*[v[k] for k in ('threshold','cd','debt','boost','discount')]);ps[n]=(a['t'][i],a['f'][i],s)
 for n,v in js(d/'credit_selected.json').items():
  i,s,ch=credit(a['t'],a['flags'],a['old'],q,np.ascontiguousarray(a['p'][:,:,2]),*[v[k] for k in ('pcut','ncut','acut','cd','cap','boost','maxage')]);ps[n]=(a['t'][i],a['f'][i],s)
 alt=js(d/'uncovered_gate_selected.json');v=np.zeros(len(b),'f4')
 for w,p,(med,hi) in zip(alt['weights'],(g,ng,b['p'][:,:4].max(1)),alt['scales']):v+=w*(p-med)/max(hi-med,1e-7)
 altkeep=np.flatnonzero(om|((v>=alt['threshold'])&((b['mask']&3)>0)));aa,aq,axs,ae=deep(altkeep)
 for n,v in {'recalibrated':js(d/'alt_recalibrated_selected.json')}.items():
  i,s,ch=credit(aa['t'],aa['flags'],aa['old'],aq,np.ascontiguousarray(aa['p'][:,:,2]),*[v[k] for k in ('pcut','ncut','acut','cd','cap','boost','maxage')]);ps['alt:'+n]=(aa['t'][i],aa['f'][i],s)
 return a,q,xs,expert,aa,aq,ae,ps,g,ng

class LN2629Receiver:
 def __init__(self,front):self.front=front;self.q=front.q;self.lanes={};self.teacher={};self.streams={};self.policies={}
 def connect(self):
  q=self.q
  # Original scanners run once over the supplied quote tape; no artificial chunk reset.
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);r,x,full,p,parent,specs,pol26,counts=stage26(q,root);print('LN26',len(r['t']),len(parent[0]),flush=True);f,b,ctx,z,selix,pol27,xx=stage27(q,root,parent,specs);print('LN27',len(b),len(z),flush=True);old,role,x28,pol28,ut=stage28(z,ctx,selix,parent,pol27);print('LN28',len(old),flush=True);self.ln29_learning_inputs={};a,aq,x29,ex,alt,altq,altex,pol29,g,ng=stage29(f,b,ctx,old,role,pol28,ut,pol27,self.ln29_learning_inputs);print('LN29',len(a),len(alt),flush=True)
  # Additive original learner inputs; preserve complete original clock context and exact parent and competition features.
  pt,pf,ps,auth=parent;pi=ctx.ix;ci=np.arange(len(f));cx=ctx.x(ci)
  self.ln27_28_learning_inputs=dict(clock=f,scores=b,parent=parent,parent_indices=pi,context_indices=ci,context_x=cx,parent_x=np.column_stack([f['x'][pi],b['p'][pi],ps,np.eye(6,dtype='f4')[auth]]).astype('f4'),parent_context_x=np.column_stack([cx[pi],ps,np.eye(6,dtype='f4')[auth]]).astype('f4'),compete=old,compete_x=x28,incumbents=[parent[:3],*[pol27[n] for n in ('LN27_best','LN27_balanced','LN27_robust','factor')]])
  self.ln26_authority_learning_inputs=dict(r=r,x=x,full=full)
  self.parent_expert=(a,aq);self.side26=r['side'];self.streams={'LN26':(r['t'],r['fill'],full,np.column_stack(p[:4])),'LN27':(f['t'],f['fill'],f['x'],b['p']),'LN27_context':(z['t'],z['fill'],xx,z['p']),'LN28':(old['t'],old['f'],np.stack(x28,1),np.concatenate([old['p'],role],axis=2)),'LN29':(a['t'],a['f'],np.stack(x29,1),np.concatenate([a['p'],aq[:,:,None]],2))};self.teacher_streams={'LN26_base':(r['t'],r['fill'],r['X'],r['side']),'LN26_augmented':(r['t'],r['fill'],x,r['side']),'LN26_full':(r['t'],r['fill'],full,r['side']),'LN27_clock':(f['t'],f['fill'],f['x']),'LN27_context':(z['t'],z['fill'],xx),'LN28':(old['t'],old['f'],np.stack(x28,1)),'LN29':(a['t'],a['f'],np.stack(x29,1))};self.policies={'LN26':pol26,'LN27':pol27,'LN28':pol28,'LN29':pol29};stats={k:0 for k in self.streams};tot=known=0
  for lane in self.front.lane_map:
   key=ast.literal_eval(lane['key']);book,side=lane['teacher'];pack=[]
   for i in lane['paths']:
    rr=self.front.records[i];fill=int(rr['fill']);ready=int(rr['ready']);now=int(q['t'][fill]);snaps={}
    for n,(t,ft,features,forecast) in self.streams.items():
     j=int(np.searchsorted(t,now,'left'))-1
     if j<0 or ft[j]>now:continue
     if n=='LN26':
      while j>=0 and r['side'][j]!=(1 if side==0 else -1):j-=1
      if j<0 or ft[j]>now:continue
     sf=features[j];sp=forecast[j];snaps[n]=dict(decision_ms=int(t[j]),candidate_fill_ms=int(ft[j]),features=sf[side] if n in ('LN28','LN29') else sf,reference_forecast=sp[side] if n in ('LN28','LN29') else sp);stats[n]+=1
    if not snaps:continue
    pack.append(dict(identity=tuple(rr['identity']),ready_ms=int(q['t'][ready]),signed_cash=int(rr['cash']),objective_cash=int(rr['cash'])*(-1 if book==2 else 1),snapshots=snaps,reference_only=True));tot+=1;known+=int(len(snaps)==len(self.streams))
   self.lanes[key]=dict(source=(book,side),paths=pack,complete_opportunity_population=False,fit_allowed=False)
  return dict(recipient_origins=len(self.lanes),nonempty_origins=sum(bool(v['paths']) for v in self.lanes.values()),recipient_lanes=len({k[0] for k in self.lanes}),paths=tot,complete_snapshot_paths=known,deliveries=stats,specialist_proposals=counts,candidate_counts={'LN26':len(r['t']),'LN27':len(b),'LN27_context':len(z),'LN28':len(old),'LN29':len(a),'LN29_alt':len(alt)},policy_counts={k:{n:len(v[0]) for n,v in p.items()} for k,p in self.policies.items()},expert_groups=ex,alternate_expert_groups=altex,fit_called=False,authority_changed=False,reference_only=True,independent_teacher_population_complete=False)
 def mature_paths(self,key,cutoff_ms):return tuple(p for p in self.lanes[key]['paths'] if p['ready_ms']<cutoff_ms)
if __name__=='__main__':build()
