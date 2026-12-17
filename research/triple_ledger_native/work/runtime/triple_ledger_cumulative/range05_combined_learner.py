"""Original joint reference/positive-teacher fit input connection, no fitting."""
import inspect,types
import numpy as np
from range05_positive_teacher_connection import PositiveTeacher,ROOT,QT,R,SIDES,TARGET,ro
from range05_source import AI,LAT,ptr
from range05_callbacks import population
from v9_source import load
class CombinedLearner(PositiveTeacher):
 def source_history(self,m):
  q=np.memmap(self.raw/f'month{m:02}.bin',QT,'r');teacher=self.history(m,len(q)-1);assert teacher['complete_history'];f,pop,s=population(m,q);s=s.astype('i1');t=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);ask=np.ascontiguousarray(q['a']);gap=np.r_[0,np.cumsum(np.diff(t)>2000,dtype='i4')];n=len(f)
  a=self.source.geometry(q,f-1,pop,s,f,m);ys=[];ks=[];rr=[]
  for side in (0,1):
   sd=np.full(n,side,'i1');anchors=np.full((n,2),-1,'i4');req=np.empty((n,2,21),'i4');timer=np.zeros(n,'i4');self.source.menu.requests(ptr(q),len(q),ptr(f),ptr(sd),ptr(timer),n,ptr(anchors),ptr(req));req=np.ascontiguousarray(req[:,0,AI]);rt=np.where(req<0,t[f,None]+(-req-1),t[np.maximum(req,0)]);start=np.where(req<0,np.searchsorted(t,rt,'right'),req+1);assert np.all((rt>=t[f,None])&(rt-t[f,None]<=26500));vs=[];ok=[]
   for lat in LAT:
    e=np.maximum(start,np.searchsorted(t,rt+lat));ee=np.minimum(e,len(t)-1);ok.append((e<len(t))&(gap[ee]==gap[f,None])&(t[ee]-t[f,None]<30000));vs.append(b[ee]-ask[f,None]-2 if side==0 else b[f,None]-ask[ee]-2)
   ys.append(np.stack(vs,2));ks.append(np.stack(ok,2));rr.append(req)
  with np.load(R/'menu'/f'decisions_{m}.npz') as z:
   np.testing.assert_array_equal(z['f'],f);np.testing.assert_array_equal(z['strict_side'],s);rq=z['strict_request']
  grade=load(ROOT/'original_range05/HFT_RANGE01/run.py',{'grade'},dict(LAT=LAT))['grade'];ref,rk,_,_=grade(q,gap,f,s,rq)
  a.update(f=f,ts=t[f-1],time=t[f],y=np.stack(ys,1),k=np.stack(ks,1),req=np.stack(rr,1),ref=ref,rk=rk,rq=rq,month=m,complete_history=True,**{k:teacher[k] for k in ('sz','sfast','slead','spath','sco','ss','sv','st')})
  return a
 def bind_joint(self,recipient,kind,hist,target_month):
  if recipient not in SIDES or kind not in ('current','phase','bilateral'):raise ValueError('recipient/variant')
  if [a['month'] for a in hist]!=list(range(max(1,target_month-3),target_month)) or any(not a['complete_history'] for a in hist):raise ValueError('original complete prior-month history required')
  # Execute original sampling/target construction, capturing the solver arguments.
  def capture(x,y,reg):return inspect.signature(self.solve).bind(ro(x),ro(y),reg)
  fit=load(R/'research.py',{'fit'},dict(M=types.SimpleNamespace(split=self.split),U=types.SimpleNamespace(TARGET=TARGET),feat=self.source.r['feat'],labels=self.source.r['labels'],solve=capture))['fit'];out=fit(hist,kind);s=recipient[1]
  return dict(recipient=recipient,kind=kind,source_months=[a['month'] for a in hist],source_domain='historical_reference_and_positive_teacher',solver=self.solve,reference_arguments=out[f'b{s}'],teacher_arguments=out[f't{s}'],frozen_authority=False)
