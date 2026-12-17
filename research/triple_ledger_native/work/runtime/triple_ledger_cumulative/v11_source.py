"""Frozen R45–R49 source functions, archived trajectory heads and original C++ admission. No fit."""
from pathlib import Path
import ast,ctypes as C
import numpy as np,pandas as pd
from scipy.special import expit
from v9_source import load,ROW
from v10_source import ptr
NAMES=['R45_shape','R45_grammar','R46_analog','R47_disagree','R47_consensus','R48_joint','R48_expanded','R49_adaptive_matched','R49_adaptive_joint']
BD=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]);
def classes(path,names):
 tree=ast.parse(path.read_text());nodes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in names];assert len(nodes)==len(names)
 # Extract only original inference methods; omit fit/add/update constructors.
 for n in nodes:n.body=[x for x in n.body if isinstance(x,ast.FunctionDef) and x.name in ('pred','predict','z')]
 scope=dict(np=np,expit=expit);exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(path),'exec'),scope);return scope
class OriginalV11:
 def __init__(self,root):
  root=Path(root).resolve();self.r=load(root/'research.py',{'basis','traj','targets','bundle','switch_score','flip','metafeat','codes_for'});cl=classes(root/'research.py',{'RidgeBook','Grammar','Analog','Meta'});self.book=cl['RidgeBook']();self.grammar=cl['Grammar']();self.analog=cl['Analog']();self.meta=cl['Meta']();self.models={};self.th={};self.lib=C.CDLL(str(root.parent/'v11_router.so'));self.ad=self.lib.admission;self.ad.restype=C.c_int;self.ad.argtypes=[C.c_int]+[C.c_void_p]*4+[C.c_double,C.c_void_p];self.ada=self.lib.adaptive;self.ada.restype=C.c_int;self.ada.argtypes=[C.c_int]+[C.c_void_p]*11+[C.c_double,C.c_double,C.c_int,C.c_void_p]
  for mode in (0,1):
   cal=pd.read_csv(root/f'calibration_{mode}.csv')
   for m in range(1,10):
    self.models[mode,m]=None if m==1 else dict(np.load(root/f'model_{mode}_{m}.npz'));q=cal[cal.month==m].set_index('model').reindex(NAMES);self.th[mode,m]=np.r_[q.iloc[:5][['buy_flip','sell_flip']].to_numpy().ravel(),q.iloc[5:9].admission.to_numpy(),q.iloc[7:9].buy_flip.to_numpy()]
 def static(self,m,r,parent,V10,geo):
  n=len(r);z=self.r['basis'](geo);tr=self.r['traj'](geo);g=geo[:,320:];cd=self.r['codes_for'](tr);out=[]
  for mode in (0,1):
   b=np.zeros(n,BD)
   for j,k in enumerate(BD.names):b[k]=parent[:,5*mode+j]
   base=np.where(b['side']>=0,b['side'],b['score']>0).astype('i1');sc=V10[:,98+563*mode+422+9*8:98+563*mode+422+9*8+2].astype('f4');cov=V10[:,98+563*mode+420].astype('f4');th=self.th[mode,m];w=self.models[mode,m]
   if m==1:
    nn=np.zeros((n,6),'f4');aa=nn.copy();vv=np.zeros((n,2),'f4');nd=ad0=gd=np.zeros(n,'f4');an=nn.copy();aact=aa.copy();av=vv.copy();gg=np.full((n,5),.5,'f4');md=np.zeros(n,'f4');cons=np.zeros(n,'f4');q=nn.copy();newsc=sc.copy();ds=np.zeros((n,3),'f4');mz=np.zeros((n,75),'f4');win=q[:,:2];cash=q[:,2:4]
   else:
    nn,aa,vv,nd=self.r['bundle'](*self.book.predict(z,(w['native'],w['actual'],w['perfect'])));an,aact,av,ad0=self.r['bundle'](*self.analog.pred(tr,(w['analog_x'],w['analog_y'],w['analog_norm'],w['analog_temp'])));gg=self.grammar.pred(g,w['grammar_w'],w['grammar_prior']);gd=(.60*(gg[:,1]-gg[:,0])+.30*(gg[:,3]-gg[:,2])+.10*(2*gg[:,4]-1)).astype('f4');ds=np.column_stack([nd,gd,ad0]).astype('f4');mz=self.r['metafeat'](r,b,base,ds,nn,aa,vv,an,aact,av,gg);md=self.meta.predict(mz,base,w['meta'] if w['meta'].size else None);cons=(.45*nd+.15*gd+.40*ad0).astype('f4');q=.65*nn+.35*an;val=.48*np.clip(q[:,:2],0,1)+.32*np.clip(q[:,4:6],0,1)+.20*(.5+.5*np.tanh(q[:,2:4]));newsc=(.92*sc+.08*val*(.8+.2*cov[:,None])).astype('f4');win=np.clip(q[:,:2],0,1).astype('f4');cash=q[:,2:4].astype('f4')
   flipscore=[self.r['switch_score'](nd,base),self.r['switch_score'](gd,base),self.r['switch_score'](ad0,base),md,self.r['switch_score'](cons,base)];dirs=[base if m==1 else self.r['flip'](base,p,th[2*k:2*k+2]) for k,p in enumerate(flipscore)];assert mz.shape[1]==75
   out.append(np.column_stack([nn,aa,vv,nd,an,aact,av,ad0,gg,gd,ds,mz,md,cons,q,*flipscore,*dirs,np.broadcast_to(th,(n,16)),*dirs,newsc,win,cash,cons]));assert out[-1].shape[1]==160
  return np.column_stack([geo,z,tr,cd,*out])
 def route(self,r,side,score,th):
  a=[np.ascontiguousarray(x) for x in (r['dt'],r['t'],side.astype('i1'),score.astype('f4'))];o=np.empty(len(r),'i1');n=self.ad(len(r),*(ptr(x) for x in a),float(th),ptr(o));assert n==int((o>=0).sum());return o
 def adaptive(self,r,base,parent,score,win,cash,adv,codes,th,fl,matched):
  a=[np.ascontiguousarray(x) for x in (r['dt'],r['t'],base.astype('i1'),parent.astype('i1'),score.astype('f4'),win.astype('f4'),cash.astype('f4'),adv.astype('f4'),codes.astype('u2'),r['y'],r['valid'])];o=np.empty(len(r),'i1');n=self.ada(len(r),*(ptr(x) for x in a),float(th),float(fl),int(matched),ptr(o));assert n==int((o>=0).sum());return o
 def policy(self,m,r,parent,stat):
  out=[]
  for mode in (0,1):
   b=parent[:,5*mode+4].astype('i1');base=np.where(parent[:,5*mode]>=0,parent[:,5*mode],parent[:,5*mode+1]>0).astype('i1');th=self.th[mode,m]
   if m==1:out.extend([b[-1]]*9);continue
   s=stat[:,16*mode:16*(mode+1)];dirs=s[:,:5].astype('i1');sc=s[:,5:7];win=s[:,7:9];cash=s[:,9:11];cons=s[:,11];codes=s[:,12:16].astype('u2');out.extend([*[d if b[-1]>=0 else -1 for d in dirs[-1]],*[self.route(r,dirs[:,3],sc,th[10+k])[-1] for k in (0,1)],*[self.adaptive(r,base,b,sc,win,cash,cons,codes,th[12+k],th[14+k],int(k==0))[-1] for k in (0,1)]])
  return np.array(out,'f8')
