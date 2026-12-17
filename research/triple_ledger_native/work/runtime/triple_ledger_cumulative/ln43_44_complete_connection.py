"""Additive LN43/LN44 original learner connections. No fitting, no active authority.
The existing endpoint-bounded controller outputs are reused; the independent
book targets are observed cash/path outcomes, not frozen model predictions.
Original historical fit-day rules are retained (not a prospective split).
"""
from pathlib import Path
import ast, json, subprocess, tempfile
import numpy as np
from ln43_44_teacher_connection import (W,R,H,I,Q,K,OUT,SCAN,DAY,HP,EP,IP,
    LN4344TeacherReceiver,teacher_population,group_scan,frozen,utility,original_parameters,predict)
RISK=np.dtype([('path','<i8'),('x','<f4',(58,)),('delta','<f4'),('cause','<i4'),('stage','<i4'),('group','<i4')])
RP=original_parameters(I/'fit.py')

def original_train_parameters(path, model_name=None):
    """Read the literal original lgb.train dict; do not execute training scripts."""
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='train' and node.args:
            try:
                params=eval(compile(ast.Expression(node.args[0]),str(path),'eval'),{'__builtins__':{},'dict':dict})
                rounds=next(ast.literal_eval(k.value) for k in node.keywords if k.arg=='num_boost_round')
                return params,rounds
            except (NameError,StopIteration,ValueError): pass
    raise ValueError(path)
PARAM={n:original_train_parameters(p) for n,p in {'timer_entry':H/'grade.py','event_entry':H/'event_grade.py','pair':I/'grade.py','action':I/'action.py'}.items()}

def build():
    s=(I/'sample.cpp').read_text();anchor='for(auto k:keys){';assert s.count(anchor)==1
    s=s.replace(anchor,'for(size_t i=0;i<keys.size();++i){auto k=keys[i];')
    anchor='out.write((char*)&r,sizeof(r));';assert s.count(anchor)==1
    s=s.replace(anchor,'int64_t source_path=int64_t(i);out.write((char*)&source_path,sizeof(source_path));'+anchor)
    p=W/'ln44_risk_teacher_path_tap.cpp';p.write_text(s)
    for src,exe in [(p,'ln44_risk_teacher_path_tap'),(I/'intervention_live.cpp','ln44_intervention_reference'),(I/'entry44.cpp','ln44_entry_reference')]:
        subprocess.run(['g++','-std=c++17','-O2','-I',str(I),str(src),'-o',str(W/exe)],check=True)

def run(exe,*args):subprocess.run([str(W/exe),*map(str,args)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def packet(x,y,params,rounds,**meta):
    assert x.ndim==2 and len(x)==len(y) and np.isfinite(x).all() and np.isfinite(y).all()
    return dict(x=x,y=y,params=dict(params),rounds=rounds,fit_allowed=False,**meta)

def sample_paths(d,idx,kind):
    """Original per-month caps and seed, with independent eligible book populations."""
    idx=np.asarray(idx,dtype='i8');rng=np.random.default_rng({'event':4343,'risk':4444,'intervention':4445,'direct':4303}[kind]);out=[];weights=[]
    # epoch-month identity is calendar month, not rolling 30-day approximation
    months=np.asarray(d['decision'],dtype='datetime64[ms]').astype('datetime64[M]')
    for m in np.unique(months[idx]):
        j=idx[months[idx]==m];j=j[d['ok' if kind in ('event','direct') else 'inter_ok'][j]]
        if kind in ('event','direct'):
            j=j[d['day'][j]>=2];n=min(len(j),3500 if kind=='event' else 15000)
            if n:out.extend(rng.choice(j,n,replace=False));weights.extend([len(j)/n]*n)
        else:
            schedule=((2,1000),(3,1000),(0,500),(1,500)) if kind=='risk' else ((2,2000),(3,2000),(0,900),(1,900))
            for group,cap in schedule:
                k=j[d['day'][j]==group];n=min(len(k),cap)
                if n:out.extend(rng.choice(k,n,replace=False));weights.extend([1.]*n)
    return np.asarray(out,'i8'),np.asarray(weights,'f4')

def event_jobs(d,idx,objective=True):
    ids,_=sample_paths(d,idx,'event');e=d['ev'][np.isin(d['ev']['path'],ids)];s=d['orientation'][e['path']] if objective else np.ones(len(e));allrows=np.ones(len(e),bool)
    return {n:packet(e['x'][m],np.clip(y[m],-5,5),dict(EP,objective=obj),48) for n,y,m,obj in [('short',e['d05']*s,allrows,'regression'),('long',e['d15']*s,allrows,'regression'),('barrier',(e['barrier']*s==1).astype('i1'),e['barrier']!=0,'binary')]}

def risk_jobs(d,idx,objective=True):
    ids,_=sample_paths(d,idx,'risk');e=d['risk'][np.isin(d['risk']['path'],ids)&(d['risk']['group']>=2)];s=d['orientation'][e['path']] if objective else np.ones(len(e));c=e['cause']*s
    return {n:packet(e['x'],np.clip(y,-5,5),dict(RP,objective=o),24) for n,y,o in [('up',(c==1).astype('i1'),'binary'),('down',(c==-1).astype('i1'),'binary'),('gain',e['delta']*s,'regression')]}

def intervention_jobs(d,idx,objective=True):
    ids,_=sample_paths(d,idx,'intervention');e=d['iv'][np.isin(d['iv']['path'],ids)&(d['iv']['group']>=2)];s=d['orientation'][e['path']] if objective else np.ones(len(e));return {n:packet(e['x'][e['type']==j],np.clip((e['delta']*s)[e['type']==j],-8,8),IP,48) for j,n in enumerate(('early','late'))}

def original_direct_net_class():
    # Exact source class, no top-level fitting script execution.
    import torch
    node=next(n for n in ast.parse((H/'direct.py').read_text()).body if isinstance(n,ast.ClassDef) and n.name=='Net')
    env={'nn':torch.nn};exec(compile(ast.Module(body=[node],type_ignores=[]),str(H/'direct.py'),'exec'),env);return env['Net']

def original_direct_loss(net,X,reward,w,epoch,i):
    import torch
    # Original direct.py reward-distribution and entropy objective, unchanged.
    z=net(X[i]);h=torch.sigmoid(z);survival=torch.cumprod(1-h,dim=1);pm=torch.cat([h*torch.cat([torch.ones_like(h[:,:1]),survival[:,:-1]],1),survival[:,-1:]],1);u=(pm*reward[i]).sum(1)
    entropy=-(pm*torch.log(pm+1e-8)).sum(1);return -(w[i]*(u+.005*(1-epoch/5)*entropy)).mean()


class BackwardPlan:
    """Exact 17-stage, two-fold source recurrence with externally supplied forecasts.
    This constructs learner arguments only. No fit or prediction is generated here.
    A separate signed historical plan may use the archived original bank, but native
    book-specific plans require independent forecasts with matching recipient identity.
    """
    def __init__(self,d,idx,recipient,objective=True):
        self.d=d;self.ids=np.asarray(idx,'i8');self.ids=self.ids[d['ok'][self.ids]];self.recipient=recipient;self.objective=objective
        self.day=d['day'][self.ids];self.rng=np.random.default_rng(4301);self.stage=16;self.pending=False
        mark=d['objective_mark' if objective else 'gross'][self.ids].astype('f4');self.u={n:utility(mark,*v) for n,v in {'economic':(0.,0.),'survival':(.35,.25)}.items()};self.future={n:v[:,-1].copy() for n,v in self.u.items()}
        h=self.ids[self.day==2];parts=[]
        for j in range(17):
            i=self.rng.choice(h,min(14000,len(h)),replace=False);parts.append((d['a']['s']['x'][i,j],d['objective_label' if objective else 'signed_label'][i,j],d['objective_recovery' if objective else 'signed_recovery'][i,j]))
        x,y,z=(np.concatenate([p[k] for p in parts]) for k in range(3));self.hazard={n:packet(x[m],y[m].astype('i1'),dict(HP,objective='binary'),50) for n,m in [('recovery',z),('extension',~z)]}
    def set_hazard_forecasts(self,prob,*,recipient,indices,independent,reference_only=False):
        if recipient!=self.recipient or not np.array_equal(indices,self.ids) or (self.objective and (not independent or reference_only)):raise ValueError('wrong bank/recipient or reference-only forecast')
        p=np.asarray(prob,'f4');assert p.shape==(len(self.ids),17) and np.isfinite(p).all() and ((p>=0)&(p<=1)).all();self.prob=p
    def stage_arguments(self):
        if self.stage<0 or self.pending:raise ValueError('wrong recurrence stage')
        j=self.stage;x=np.column_stack([self.d['a']['s']['x'][self.ids,j],self.prob[:,j]]);jobs={}
        for n in self.u:
            y=np.clip(self.future[n]-self.u[n][:,j],-10,10)
            for f in (3,4):
                i=np.flatnonzero(self.day==f)
                if len(i)>65000:i=self.rng.choice(i,65000,replace=False)
                jobs[n,f]=packet(x[i],y[i],dict(HP,objective='regression'),26,stage=j,fold=f)
        self.pending=True;return jobs
    def accept_stage_forecasts(self,forecasts,*,recipient,indices,stage,independent,reference_only=False):
        if recipient!=self.recipient or not np.array_equal(indices,self.ids) or stage!=self.stage or not self.pending or (self.objective and (not independent or reference_only)):raise ValueError('wrong continuation provenance')
        for n in self.u:
            p=np.asarray(forecasts[n],dtype='f4');assert p.shape==(len(self.ids),2) and np.isfinite(p).all();v=p.mean(1);v[self.day==3]=p[self.day==3,1];v[self.day==4]=p[self.day==4,0];self.future[n]=np.where(v>0,self.future[n],self.u[n][:,stage])
        self.stage-=1;self.pending=False
    def direct_arguments(self):
        ids,w=sample_paths(self.d,self.ids,'direct');ix={int(v):j for j,v in enumerate(self.ids)};p=self.prob[[ix[int(i)] for i in ids]];x=np.concatenate([self.d['a']['s']['x'][ids,:17],p[:,:,None]],axis=-1).astype('f4');reward=self.d['objective_mark' if self.objective else 'gross'][ids].copy();loss=(self.d['books'][ids]==2)&self.objective;reward[~loss]-=.02;oracle=self.d['objective_best' if self.objective else 'best'][ids];w=w/w.mean() if len(w) else w
        return {n:dict(x=x,reward=np.clip(reward if n=='direct_economic' else reward-.18*np.maximum(-reward-1,0)+.18*np.where(oracle[:,None]>0,np.maximum(reward,0),0),-10,10).astype('f4'),weight=w,widths=(34,48,24,1),epochs=5,optimizer='AdamW',lr=.0015,weight_decay=.005,batch_size=1024,gradient_clip=2.,seed=4303,net_class_factory=original_direct_net_class,loss_callable=original_direct_loss,fit_allowed=False) for n in ('direct_economic','direct_preservation')}

def source_membership(parent,keys):
    member=np.zeros((len(keys),2),bool);opposite_member=np.zeros_like(member)
    for z,name in enumerate(('LN41_clean_1.0','LN42_early100')):
        pid=parent.policy_names.index(name);r=parent.policy_rows[(parent.policy_rows['id']==pid)&(parent.policy_rows['admit']==1)];members={(int(a['ord'])+1,int(a['side'])) for a in r}
        member[:,z]=[(int(k['ord']),int(k['side'])) in members for k in keys]
        opposite_member[:,z]=[(int(k['ord']),-int(k['side'])) in members for k in keys]
    return member,opposite_member


class LN4344CompleteReceiver(LN4344TeacherReceiver):
    def __init__(self,front,policy=None):super().__init__(front);self.policy=policy
    def connect(self):
        receipt=super().connect();d=self.d;q=self.q;t=q['t'];keys=d['keys'];n=len(keys);d['decision']=t[keys['ord']-1];d['fill_ms']=t[keys['ord']];risk=[]
        # Reuse existing endpoint bound and exact source sampler. No path extension for Actual.
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);outputs={name:np.zeros((n,width),OUT) for name,width in [('event',4),('risk',4),('intervention',6)]};entry=np.empty((n,64),'f4')
            if self.policy is None:
                q.tofile(root/'q');keys.tofile(root/'k');run('ln44_entry_reference',root/'q',root/'k',root/'x');entry[:]=np.fromfile(root/'x','f4').reshape(n,64)
            else:
                assert self.policy.parent.front is self.front
                entry[:]=self.policy.parent.sequence[:,:64]
                for name,src in [('event','43_event'),('risk','44_risk'),('intervention','44_intervention')]:
                    outputs[name]=self.policy.policies[src].copy()
                    outputs[name]['status'][~self.policy.valid[src]]=0
            for end in np.unique(self.ends):
                ix=np.flatnonzero(self.ends==end);q[:end+1].tofile(root/'q');keys[ix].tofile(root/'k');good=ix[d['valid'][ix]];keys[good].tofile(root/'eligible');run('ln44_risk_teacher_path_tap',root/'q',root/'eligible',root/'risk');r=np.fromfile(root/'risk',RISK);r['path']=good[r['path']];risk.append(r)
                if self.policy is None:
                    for name,exe,model in [('event','ln43_event_reference',H),('risk','ln44_risk_reference',I),('intervention','ln44_intervention_reference',I)]:
                        run(exe,root/'q',root/'k',root/'o',model/'models');outputs[name][ix]=np.fromfile(root/'o',OUT).reshape(len(ix),-1)
        d['risk']=np.concatenate(risk);paired=np.full(n,-1,'i8');member=None;opposite_member=None
        lookup={tuple(m['identity']):i for i,m in enumerate(self.front.records)};assert len(lookup)==n
        for j,m in enumerate(self.front.records):
            tr,b,s=map(int,m['identity']);k=lookup.get((tr,b,1-s),-1)
            if k>=0 and keys[k]['ord']==keys[j]['ord']:paired[j]=k
        if self.policy is not None:
            p=self.policy.parent;assert p.front is self.front;member,opposite_member=source_membership(p,keys)
        return self.attach(receipt,entry,outputs,paired,member,opposite_member)
    def attach(self,receipt,entry,outputs,paired,member,opposite_member):
        d=self.d;n=len(d['keys']);self.outputs=outputs;self.entry84=np.column_stack([entry,d['a']['entry']]);self.entry24=np.full((n,24),np.nan,'f4');self.member=np.zeros((n,2),bool) if member is None else member;self.member_known=member is not None;self.paired=paired
        if self.member_known:
            self.entry24[:,:20]=d['a']['entry'];self.entry24[:,20:22]=member;self.entry24[:,22:]=opposite_member
        self.timer_scores={};self.direct_policy={}
        ix=np.flatnonzero(d['valid']);prob,x,mlp=frozen(d['a'][ix]);
        for name in ('economic','survival'):
            scores=np.column_stack([(predict(H/'models'/f'{name}_{j}_0.txt',x[:,j])+predict(H/'models'/f'{name}_{j}_1.txt',x[:,j]))*.5 for j in range(17)]) if len(ix) else np.empty((0,17));self.timer_scores[name]=scores
        hy=np.where(d['obs'][ix,:17]>.02,self.timer_scores['economic'],self.timer_scores['survival']);v=np.column_stack([hy<=0,np.ones(len(ix),bool)]).argmax(1);self.timer_mark=np.full(n,np.nan);self.timer_mark[ix]=d['gross'][ix,v]
        for name,p in mlp.items():
            for th in (.35,.50,.65):
                j=np.column_stack([p>=th,np.ones(len(ix),bool)]).argmax(1);self.direct_policy[name,th]=(ix,d['a']['s'][ix,j]['ord'],d['gross'][ix,j])
        self.risk_pair=np.full(n,np.nan);self.action_delta=np.full((n,3),np.nan)
        self.frozen_entry={};m=np.isfinite(self.entry24).all(1)&(self.entry24[:,20:].sum(1)>0)
        for name,model in [('timer_entry','entry'),('event_entry','event_entry')]:
            v=np.full(n,np.nan);v[m]=predict(H/'models'/f'{model}.txt',self.entry24[m]) if m.any() else np.empty(0);self.frozen_entry[name]=v
        self.frozen_pair=predict(I/'models'/'pair.txt',d['a']['entry']) if n else np.empty(0)
        self.frozen_action=np.column_stack([predict(I/'models'/f'action{j}.txt',self.entry84) for j in (1,2,3)]) if n else np.empty((0,3))
        for j,k in enumerate(self.paired):
            if k<0 or not(d['valid'][j] and d['valid'][k]):continue
            r=outputs['risk'];a=outputs['intervention'];
            if r[j,2]['status']==r[k,2]['status']==1:self.risk_pair[j]=(int(r[k,2]['mark'])-int(r[j,2]['mark']))/100
            if all(a[z,c]['status']==1 for z,c in ((j,0),(k,0),(j,2),(k,2))):self.action_delta[j]=np.array([a[k,0]['mark'],a[j,2]['mark'],a[k,2]['mark']],dtype='f8')/100-a[j,0]['mark']/100
        self.frozen_route={}
        for margin in (0.,.05,.15,.30):
            self.frozen_route['risk_pair',margin]=self.frozen_pair>margin
            v=np.column_stack([np.zeros(n),self.frozen_action]);self.frozen_route['joint_action',margin]=np.where(v.max(1)>margin,v.argmax(1),0)
        for name,v in self.frozen_entry.items():
            delta=np.full(n,np.nan);mask=self.paired>=0;delta[mask]=v[self.paired[mask]]-v[mask]
            for margin in (.05,.15):self.frozen_route[name,margin]=np.isfinite(delta)&(delta>margin)
        receipt.update(frozen_entry_heads=len(self.frozen_entry),frozen_pair_heads=1,frozen_action_heads=3,risk_rows=len(d['risk']),direct_policy_variants=len(self.direct_policy),paired_risk_known=int(np.isfinite(self.risk_pair).sum()),paired_action_known=int(np.isfinite(self.action_delta).all(1).sum()),membership_known=self.member_known,fit_called=False)
        return receipt
    def complete_inputs(self,key,cutoff,*,source_reference=False):
        if source_reference and not getattr(self,'source_reference_only',False):raise ValueError('reference flag on native receiver')
        ids=self.read(key,cutoff);d=self.d
        return learner_jobs(d,ids,key,self.entry24,self.entry84,self.member,self.timer_mark,self.outputs['event'][:,3],self.risk_pair,self.action_delta,not source_reference)

def learner_jobs(d,ids,key,entry24,entry84,member,timer_mark,event,risk_pair,action_delta,objective):
    ids=np.asarray(ids,'i8');sg=d['orientation'] if objective else np.ones(len(d['books']));f=d['day'];union=np.isfinite(entry24).all(1)&(entry24[:,20:].sum(1)>0);jobs={}
    for name,mask,x,y in [('timer_entry',d['ok']&(f==2)&union&np.isfinite(timer_mark),entry24,(timer_mark-.02)*sg),('event_entry',d['ok']&(f>=2)&union&(event['status']==1),entry24,(event['mark']/100-.02)*sg),('pair',d['inter_ok']&(f==4)&member[:,0]&np.isfinite(risk_pair),d['a']['entry'],risk_pair*sg)]:
        i=ids[mask[ids]];jobs[name]=packet(x[i],np.clip(y[i],-10,10),*PARAM[name],source_membership_required=True)
    clock=(d['decision']%DAY>=3600000)&d['valid']&(d['fill_ms']%DAY<DAY-32000)
    i=ids[(clock&(f==4)&member[:,0]&np.isfinite(action_delta).all(1))[ids]]
    for j in range(3):jobs[f'action{j+1}']=packet(entry84[i],np.clip(action_delta[i,j]*sg[i],-10,10),*PARAM['action'],source_membership_required=True)
    return dict(backward=BackwardPlan(d,ids,key,objective),event=event_jobs(d,ids,objective),risk=risk_jobs(d,ids,objective),intervention=intervention_jobs(d,ids,objective),entry_and_action=jobs,fit_called=False)

def pooled_inputs(receivers,key,cutoff):
    """Pool already connected matured book observations, not reconstructed caches.
    Original pooled hazard cap, monthly sample quotas and day folds operate once
    across the supplied months. No reference source or duplicate month may mix in.
    """
    rs=sorted(receivers,key=lambda r:int(r.q['t'][0]));assert rs
    fields=('a','books','decision','fill_ms','day','orientation','gross','objective_mark','best','objective_best','valid','ok','inter_ok','objective_label','objective_recovery','signed_label','signed_recovery');evfields=('ev','iv','risk');parts={n:[] for n in (*fields,*evfields)};extra={n:[] for n in ('entry24','entry84','member','timer_mark','event','risk_pair','action_delta')};offset=0;months=set();source=None
    for r in rs:
        if getattr(r,'source_reference_only',False):raise ValueError('historical reference cannot enter native learner pool')
        m=int(np.asarray(r.q['t'][0],dtype='datetime64[ms]').astype('datetime64[M]').astype('i8'))
        if m in months:raise ValueError('duplicate month input')
        months.add(m)
        if source is None:source=r.lanes[key][0]
        elif r.lanes[key][0]!=source:raise ValueError('recipient source mismatch')
        idx=r.read(key,cutoff);d=r.d;order=np.lexsort((d['keys']['side'][idx],d['keys']['ord'][idx]));idx=idx[order];mapidx=np.full(len(d['keys']),-1,'i8');mapidx[idx]=np.arange(len(idx))+offset;offset+=len(idx)
        for n in fields:parts[n].append(d[n][idx])
        for n in evfields:
            e=d[n][mapidx[d[n]['path']]>=0].copy();e['path']=mapidx[e['path']];parts[n].append(e)
        for n in extra:extra[n].append((r.outputs['event'][:,3] if n=='event' else getattr(r,n))[idx])
    d={n:np.concatenate(v) for n,v in parts.items()};a={n:np.concatenate(v) for n,v in extra.items()}
    return learner_jobs(d,np.arange(offset),key,**a,objective=True)

if __name__=='__main__':build()
