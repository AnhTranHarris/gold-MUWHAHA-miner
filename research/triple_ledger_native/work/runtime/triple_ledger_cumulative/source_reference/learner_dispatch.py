"""Source-exact learner dispatch on the native three-book evidence.
No model fitting at import or in the readiness CLI. Explicit fit() calls are
for the later owner-authorized training stage. Preserve the original learners
and separate their native input domains; never synthesize a missing real side.
"""
from __future__ import annotations
import argparse, inspect, json, hashlib, ast, sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
import numpy as np
from scipy.special import expit
from scipy.linalg import solve
from native_training import NativeTraining, BOOKS, SIDES, EDGES
from training_contract import original, sha
ROOT=Path(__file__).resolve().parents[2]
VAULT=ROOT/'vault'

def load_original(v, names, globals_=(), extra=None, file='research.py'):
    return original(v,names,globals_,file,extra)

@dataclass
class Job:
    name:str; source:str; book:str; side:int; rows:np.ndarray; clock:np.ndarray; maturity:np.ndarray
    x:np.ndarray; y:np.ndarray; learner:Callable; args:tuple=(); kwargs:dict=field(default_factory=dict)
    mask:np.ndarray|None=None; domain:str='matched_entry'; signed_cash:np.ndarray|None=None
    def validate(self,cutoff):
        n=len(self.rows)
        assert n and self.x.ndim==2 and len(self.x)==len(self.y)==len(self.clock)==len(self.maturity)==n
        assert np.all(self.clock<self.maturity) and np.all(self.maturity<cutoff)
        assert np.isfinite(self.x).all() and np.isfinite(self.y).all()
        if self.mask is not None:assert self.mask.shape==self.y.shape and np.all(self.mask.sum(axis=1)>0)
        inspect.signature(self.learner).bind(self.x,self.y,*self.args,**self.kwargs)
        return dict(name=self.name,source=self.source,book=self.book,side=self.side,domain=self.domain,rows=n,features=self.x.shape[1],targets=list(self.y.shape[1:]),min_clock=int(self.clock.min()),max_maturity=int(self.maturity.max()),signature=str(inspect.signature(self.learner)))
    def fit(self):
        # This callable is not invoked by validate() or main().
        return self.learner(self.x,self.y,*self.args,**self.kwargs)

class Connection:
    def __init__(self,bank,receipt,contracts,cutoff=None):
        self.c=NativeTraining(bank,receipt);self.p=Path(contracts);self.cutoff=self.c.cutoff if cutoff is None else cutoff
        assert 0<self.cutoff<=self.c.cutoff
        self.m=np.load(self.p/'native_morphology_evidence.npz');self.st=np.load(self.p/'historical_stage_evidence.npz')
        assert np.array_equal(self.m['rows'],self.c.rows) and np.array_equal(self.m['fill'],self.c.fill)
        self.e=self.c.outcomes;self.rows=self.c.rows;self.fill=self.c.fill;self.side=self.c.side;self.jobs=[];self.unavailable=[]
        self.env={v:load_original(v,['fit']+({12:['targ'],13:['targets'],14:['labels'],15:['labels'],16:['statefeat'],17:['statefeat']}.get(v,[]))) for v in range(12,18)}
        self.v19=load_original(19,['basis','fit'],['rng','A','phase']);self.v20=load_original(20,['basis','fit','targets'],['COLS'])
    def read(self,name):return np.load(self.p/(name+'.npy'),mmap_mode='r',allow_pickle=False)
    def selection(self,b,s,paired=False):
        h=0 if b==0 else 2;e=self.e[:,b,:,h];a=e[:,s];ok=(a[:,7]>0)&(a[:,8]<self.cutoff)
        if b==0:ok &= self.side==s
        if paired:
            if b==0:raise ValueError('actual has no observed opposite-side outcome')
            ok &= (e[:,1-s,7]>0)&(e[:,1-s,8]<self.cutoff)
        i=np.flatnonzero(ok);mt=np.maximum(a[i,8],e[i,1-s,8]) if paired else a[i,8]
        cash=e[i,:,9].astype('f4') if paired else a[i,9].astype('f4');y=-cash if b==2 else cash
        return i,mt,cash,y
    def add(self,name,source,b,s,i,mt,x,y,fn,*args,mask=None,domain='matched_entry',cash=None,clock=None,rows=None,**kwargs):
        if not len(i):self.unavailable.append(name);return
        r=self.rows[i] if rows is None else rows;clock=self.fill[i]-1 if clock is None else clock
        self.jobs.append(Job(name,source,BOOKS[b],s,np.asarray(r),np.asarray(clock),np.asarray(mt),np.ascontiguousarray(x,dtype='f4'),np.asarray(y,dtype='f4'),fn,args,kwargs,mask,domain,cash))
    def ridge_families(self):
        # Original selected-action targets are the exact published target columns.
        # The full virtual pair target retains its original asymmetry, and loss
        # objective is severity, not a fabricated positive realized payoff.
        actual_reg={12:200.,13:220,14:250,15:260,16:220,17:300}
        for v,env in self.env.items():
            src=f'vault/AOVL30_v{v}/research.py:fit';fit=env['fit']
            for s in (0,1):
                X=self.read(f'v{v}_side{s}')
                i,mt,cash,y=self.selection(0,s);a=y
                if v==12:target=np.column_stack([a>0,np.arcsinh(a/100),a>20])
                elif v in (13,14,15):target=np.column_stack([a>0,a>20,np.arcsinh(a/100)])
                elif v==16:target=np.column_stack([a/100,a>0])
                else:target=np.column_stack([a>0,a/100])
                self.add(f'v{v}.actual.{s}',src,0,s,i,mt,X[self.rows[i]],target,fit,actual_reg[v],cash=cash)
                for b in (1,2):
                    i,mt,cash,y=self.selection(b,s,True);own=y[:,s];opp=y[:,1-s];xx=X[self.rows[i]];valid=np.ones(len(i),'i4')
                    if v==12:tar=env['targ'](y,s)
                    elif v==13:tar=env['targets']({'y':y,'valid':valid},s)
                    elif v==14:tar=env['labels']({'y':y,'valid':valid},s)
                    elif v==15:tar=env['labels']({'y':y,'valid':valid},np.arange(len(i)),s)
                    elif v==16:tar=np.column_stack([(own-opp)/100,(own>0).astype('f4')-(opp>0)])
                    else:tar=np.column_stack([own>0,own/100,(own>0).astype('f4')-(opp>0),np.clip((own-opp)/100,-10,10),(own>0)&~(opp>0),own>20])
                    self.add(f'v{v}.{BOOKS[b]}.global.{s}',src,b,s,i,mt,xx,tar,fit,cash=cash)
                    unique=(y.max(1)>0)&(y[:,0]!=y[:,1]);self.add(f'v{v}.{BOOKS[b]}.unique.{s}',src,b,s,i[unique],mt[unique],xx[unique],(y[unique].argmax(1)==s).astype('f4')[:,None],fit,actual_reg[v],cash=cash[unique])
                    # V12 and V13 original group-local experts retain separate
                    # coefficients and original minimum-support/reg values.
                    if v in (12,13):
                        if v==12:groups=np.zeros(len(i),'i4') # original native R12 reason=0
                        else:
                            f=load_original(13,['form'])['form'];groups=f(self.c.field('v13_formation_metadata',self.rows[i])[:,0].astype('i4'),s)
                        for g in range(4):
                            k=groups==g;minimum=500 if v==12 else 100
                            if k.sum()>minimum:self.add(f'v{v}.{BOOKS[b]}.local{g}.{s}',src,b,s,i[k],mt[k],xx[k],tar[k],fit,180 if v==12 else 220,cash=cash[k])
    def neural_and_distribution(self):
        # Use the original model and optimizer loop exactly; the earlier native
        # contract provides observed labels and masks instead of inventing p/y.
        import torch
        from torch import nn
        source=VAULT/'AOVL30_v18/research.py';tree=ast.parse(source.read_text());model=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Model');env={'nn':nn};exec(compile(ast.Module(body=[model],type_ignores=[]),str(source),'exec'),env)
        def train_masked(X,Y,mask,seed):
            mu=X.mean(0);sd=np.maximum(X.std(0),.05);X=torch.from_numpy(np.clip((X-mu)/sd,-8,8));y=torch.from_numpy(Y);w=torch.from_numpy(mask);torch.manual_seed(seed)
            net=env['Model'](X.shape[1]);opt=torch.optim.AdamW(net.parameters(),lr=.002,weight_decay=.015);net.train()
            for ep in range(5):
                for i in torch.randperm(len(X)).split(2048):
                    z=net(X[i]);v=y[i];a=w[i];l1=nn.functional.binary_cross_entropy_with_logits(z[:,:10],v[:,:10],reduction='none');l2=nn.functional.smooth_l1_loss(z[:,10:],v[:,10:],reduction='none');l=torch.cat([l1,l2],1);loss=(l*a).sum()/a.sum();opt.zero_grad();loss.backward();opt.step()
            net.eval();return dict(state=net.state_dict(),mu=mu,sd=sd)
        X=self.read('v18_neural_input');Y=self.m['neural_targets'];M=self.m['neural_target_mask'];mt=self.m['virtual_maturity_ordinals'];at=self.m['actual_settlement_ordinals']
        for b in range(3):
            for s in range(2):
                t=at[:,s] if b==0 else mt[:,b-1];i=np.flatnonzero((t>=0)&(t<self.cutoff)&(M[:,b,s].sum(1)>0));self.add(f'v18.{BOOKS[b]}.neural.{s}','vault/AOVL30_v18/research.py:Model,train optimizer loop',b,s,i,t[i],X[self.rows[i]],Y[i,b,s],train_masked,M[i,b,s],18007,mask=M[i,b,s])
        from sklearn.ensemble import ExtraTreesRegressor
        from sklearn.cluster import MiniBatchKMeans
        v21=load_original(21,['fit_mix','fit_forest'],extra={'ExtraTreesRegressor':ExtraTreesRegressor,'MiniBatchKMeans':MiniBatchKMeans});dist=self.m['virtual_distribution_32'];dm=self.m['virtual_distribution_mask'];morph=self.m['virtual_original_24']
        for b in (1,2):
            t=mt[:,b-1];i=np.flatnonzero((t>=0)&(t<self.cutoff)&(dm[:,b-1].all(1))&np.isfinite(morph[:,b-1]).all(1));z=dist[i,b-1]
            for tag,seed,clusters in [('duration',21107,64),('joint',21207,96)]:
                self.add(f'v21.{BOOKS[b]}.{tag}','vault/AOVL30_v21/research.py:fit_mix',b,-1,i,t[i],self.read('v21_'+tag)[self.rows[i]],z,v21['fit_mix'],seed,clusters)
            for s,tag in enumerate(SIDES):
                self.add(f'v21.{BOOKS[b]}.forest.{s}','vault/AOVL30_v21/research.py:fit_forest',b,s,i,t[i],self.read('v21_'+tag)[self.rows[i]],morph[i,b-1],v21['fit_forest'],z,s,21307+100*s)
        self.unavailable.append('V21 Actual joint distribution: original 32-coordinate joint path target needs both hypothetical sides; do not substitute for actual realized path.')
    def stages(self):
        # Original stage calculators address a NEW hypothetical entry at the
        # stage's own fill. Preserve that separate research domain, matched
        # to the common actual opportunity, not an invented actual stage fill.
        st=self.st;eligible=st['available'];f=st['hypothetical_fill_ordinals'];clock=st['source_ordinals'];mt=st['maturity_ordinals'];rawcash=st['signed_extrema_cents'];flow=st['original_direction_flow'];matched=self.rows
        def v19fit(x,y,reg=350):
            mu=x.mean(0);sd=np.maximum(x.std(0),.03);B=self.v19['basis'](x,mu,sd);return mu,sd,self.v19['fit'](B,y,reg)
        for k in range(3):
            for v in (19,20):
                l=k+(3 if v==20 else 0);name=f'v19_stage{k}_raw' if v==19 else f'v20_hazard_stage{k}_raw';X=self.read(name)
                # Eligibility depends on received fill quote; evidence ready
                # only after that quote AND virtual outcome maturation.
                good=eligible[l,matched]&(mt[l,matched]<self.cutoff)&(f[l,matched]<self.cutoff);ii=np.flatnonzero(good);r=matched[ii];m=mt[l,r];d=clock[l,r]
                for b in (1,2):
                    cash=rawcash[l,r,:,b-1];y=cash if b==1 else -cash;w=y>0
                    for s in (0,1):
                        a=y[:,s];o=y[:,1-s];sg=1-2*s
                        if v==19:
                            delta=flow[l,r];tar=np.column_stack([w[:,s],np.clip(a/100,-4,12),w[:,s]&~w[:,1-s],a>o,np.clip(sg*delta[:,0]/200,-4,4),np.clip(sg*delta[:,1]/200,-6,6),sg*delta[:,0]>0,sg*delta[:,1]>0]);self.add(f'v19.stage{k}.{BOOKS[b]}.{s}','vault/AOVL30_v19/research.py:basis,fit,train target',b,s,ii,m,X[r],tar,v19fit,domain='hypothetical_stage',cash=cash,clock=d)
                        else:
                            tar=self.v20['targets'](y,s)
                            for col,cols in enumerate(self.v20['COLS']):self.add(f'v20.stage{k}.{BOOKS[b]}.{s}.source{col}','vault/AOVL30_v20/research.py:fit,targets',b,s,ii,m,X[r][:,cols],tar,self.v20['fit'],20000+700+10*k+col*2+s,domain='hypothetical_stage',cash=cash,clock=d)
                # Actual stages exist only if the stage fill was the actual
                # execution fill; use realized cash and observed side only.
                for s in (0,1):
                    a=self.e[ii,0,s,0];ok=(self.side[ii]==s)&(f[l,r]==self.fill[ii])&(a[:,7]>0)&(a[:,8]<self.cutoff);j=ii[ok];rr=matched[j];z=a[ok,9].astype('f4');tar=np.column_stack([z>0,np.clip(z/100,-4 if v==19 else -5,12)])
                    if v==19:self.add(f'v19.stage{k}.actual.{s}','vault/AOVL30_v19/research.py:fit selected-side head',0,s,j,a[ok,8],X[rr],tar,v19fit,500,cash=z,clock=clock[l,rr])
                    else:
                        for col,cols in enumerate(self.v20['COLS']):self.add(f'v20.stage{k}.actual.{s}.source{col}','vault/AOVL30_v20/research.py:fit selected-side target columns',0,s,j,a[ok,8],X[rr][:,cols],tar,self.v20['fit'],20000+700+10*k+col*2+s,cash=z,clock=clock[l,rr])
    def earlier(self,scratch,month):
        """Restore independent original learners with book-specific training packets.
        No calls to fit/scaler.fit/optimizer occur while constructing jobs.
        """
        from connect import funcs, D, R, Q
        from sklearn.preprocessing import StandardScaler
        from sklearn.linear_model import Ridge, LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.cluster import MiniBatchKMeans
        from lightgbm import LGBMClassifier,LGBMRegressor
        import lightgbm as lgb
        import tempfile
        scratch=Path(scratch);m=month;n=self.c.n;ids=np.arange(n)
        a=np.load(scratch/'v5'/f'pred{m}.npz');rr=np.fromfile(scratch/'v6'/f'input{m}.bin',R);q=np.memmap(scratch/'raw'/f'month{m:02}.bin',Q,'r');raw=np.memmap(scratch/'work'/f'rows{m:02}.bin',D,'r');ii=a['i']
        assert len(rr)==n and np.array_equal(rr['f'],self.c.fills) and np.array_equal(raw['f'][ii],self.c.fills)
        assert np.array_equal(rr['p'],self.c.field('v6_actual_profit_heads'))
        x2=self.c.entry('v2_asymmetric_quote_windows_and_matured_probe',ids)
        assert np.array_equal(x2,raw['x'][ii])
        # V2 exact source function. All output artifacts go to an isolated
        # temporary directory when the owner subsequently authorizes fitting.
        def v2fit(X,Y,obj,name,s,rounds):
            with tempfile.TemporaryDirectory() as p:
                return funcs(2,'fit.py',['fit'],{'models':Path(p),'info':{},'lgb':lgb})['fit'](X,Y,obj,name,s,rounds)
        # V3 original weighted ridge normal equations, preserved directly from
        # formula.py. Regularizer depends on the exact native sample count.
        def v3fit(X,Y,weights):
            xx=X*np.sqrt(weights).astype('f4')[:,None];yy=Y*np.sqrt(weights).astype('f4');g=xx.T@xx;h=xx.T@yy;reg=np.eye(len(h))*len(Y)*.001;reg[0,0]=0
            return np.linalg.solve(g.astype('d')+reg,h.astype('d')).astype('f')
        v3basis=funcs(3,'formula.py',['basis'])['basis']
        v3bases={(ext,s):v3basis(raw[ii],q,s,ext)[0] for ext in (False,True) for s in (0,1)}
        def logistic(X,Y,C=.03,solver='lbfgs'):
            return make_pipeline(StandardScaler(),LogisticRegression(C=C,max_iter=150,solver=solver)).fit(X,Y)
        v5env=funcs(5,'research.py',['feats'],assigns=('cols',));seq=np.memmap(scratch/'v5'/f'seq{m:02}.bin','f4','r').reshape(-1,210);x5=v5env['feats'](raw,seq,ii)
        def v5fit(X,Y):
            return LGBMClassifier(n_estimators=48,num_leaves=23,max_depth=6,learning_rate=.07,min_child_samples=180,reg_lambda=5,verbosity=-1,n_jobs=4,max_bin=63,random_state=427).fit(X,Y)
        v6env=funcs(6,'dual.py',['feats','transform','ridge'],{'W':scratch/'work','T':scratch/'v6','P':scratch/'v5'});x6=v6env['feats'](a,m)
        def v6fit(X,Y,reg,weights=None):
            sc=StandardScaler().fit(X);z=v6env['transform'](X,sc)
            if weights is not None:z=z*weights[:,None];Y=Y*weights
            return sc,v6env['ridge'](z,Y,reg)
        v7=funcs(7,'fit.py',['load','sidecols','basis','reg'],{'P':scratch/'v6','T':scratch/'v7','V':scratch/'v5','F':192,'names':['Stream_experts','Dual_disagreement','Side_authority','Stream_joint'],'LGBMRegressor':LGBMRegressor});a7,o7,x7=v7['load'](m);assert np.array_equal(a7['f'],self.c.fills)
        v8=funcs(8,'fit.py',['basis'])
        def reg_scaled(X,Y,basis,alpha,weights=None):
            sc=StandardScaler().fit(X);z=basis(X,sc);r=Ridge(alpha=alpha).fit(z,Y,sample_weight=weights);return sc,r
        # Original V10 basis uses strictly backward neighbor density. The
        # retrospective return is discarded, not reused as an Actual label.
        v9=funcs(9,'research.py',['transform']);v10=funcs(10,'research.py',['neighbors','fit']);density,_=v10['neighbors'](rr['dt'].copy(),rr['y'].copy(),rr['valid'].copy());v9x=self.c.entry('v9_economic_resilience',ids);v10x=self.c.entry('v10_competitive_formation',ids)
        def gram10(X,Y):
            z=X.astype('f8');return v10['fit'](z.T@z,z.T@Y)
        # The exact V4 path's late and terminal marks are computed only from
        # covered native quote paths. Realized paths never extend past exit.
        # Original 15s/30s peaks are taken from the native ledger itself.
        late=np.full((len(self.rows),3,2),np.nan,'f4');ends=np.full((len(self.rows),3,2,2),np.nan,'f4');mature=np.full((len(self.rows),3,2),-1,'i8');first=q['t'];
        for j,f0 in enumerate(self.fill):
            f=int(f0);st=int(first[f]);h15=int(np.searchsorted(first,st+15000,'right'));h30=int(np.searchsorted(first,st+30000,'right'))
            for b in range(3):
                for s in (0,1):
                    E=self.e[j,b,s,0 if b==0 else 2];
                    if not E[7] or E[8]>=self.cutoff:continue
                    end=int(E[10])+1 if b==0 else h30;begin=f+1 if b==0 else f+2;ix=np.arange(begin,end)
                    if not len(ix):continue
                    z=(q['b'][ix].astype('i8')-int(q['a'][f])-2) if s==0 else (int(q['b'][f])-q['a'][ix].astype('i8')-2)
                    if b==2:z=-z
                    take=first[ix]>=st+15000
                    if take.any():late[j,b,s]=z[take].max()
                    before=first[ix]<=st+15000
                    if before.any() and end>=h15:ends[j,b,s,0]=z[np.flatnonzero(before)[-1]]
                    if end>=h30:ends[j,b,s,1]=z[-1]
                    mature[j,b,s]=E[8]
        x4=self.c.entry('v4_original_fusion_input',ids)
        for s in (0,1):
            for b in range(3):
                i,mt,cash,y=self.selection(b,s);xx=x2[self.rows[i]]
                for tag,cols in [('r1',128),('r2',228)]:
                    self.add(f'v2.{BOOKS[b]}.{tag}.prob.{s}','original/AOVL30_v2/fit.py:fit',b,s,i,mt,xx[:,:cols],(y>0).astype('f4'),v2fit,'binary',f'{tag}_{s}_prob',s,25,cash=cash)
                    self.add(f'v2.{BOOKS[b]}.{tag}.peak.{s}','original/AOVL30_v2/fit.py:fit',b,s,i,mt,xx[:,:cols],np.arcsinh(y/100),v2fit,'regression',f'{tag}_{s}_peak',s,28,cash=cash)
                if b==0:
                    self.add(f'v6.actual.{s}','original/AOVL30_v6/dual.py:transform,ridge',b,s,i,mt,x6[self.rows[i]],np.column_stack([y>0,np.arcsinh(y/100)]),v6fit,350.,cash=cash)
                    c=v7['sidecols'](s);self.add(f'v7.actual.{s}','vault/AOVL30_v7/fit.py:sidecols,basis,Ridge',b,s,i,mt,x7[self.rows[i]][:,c],np.column_stack([y>0,np.arcsinh(y/100)]),reg_scaled,v7['basis'],450.,cash=cash)
                    self.add(f'v4.actual.realized.{s}','original/AOVL30_v4/entry_whatif.py:LogisticRegression selected outcome',b,s,i,mt,x4[self.rows[i]],(y>0).astype('f4'),logistic,cash=cash)
                else:
                    ip,mp,cp,yp=self.selection(b,s,True);own=yp[:,s];opp=yp[:,1-s];u=(yp.max(1)>0)&(yp[:,0]!=yp[:,1]);ex=((yp>0).sum(1)==1)
                    for ext in (False,True):
                        tar=.65*(own>0)+.35*(np.tanh((own-opp)/200)+1)/2;weights=1+np.minimum(np.abs(own-opp)/400,2);self.add(f'v3.{BOOKS[b]}.ledger.ext{int(ext)}.{s}','original/AOVL30_v3/formula.py:basis,weighted ridge ledger target',b,s,ip[ex],mp[ex],v3bases[(ext,s)][self.rows[ip[ex]]],tar[ex],v3fit,weights[ex],cash=cp[ex])
                    weights=np.sqrt(1+np.minimum(np.abs(own-opp)/100,4)).astype('f4');self.add(f'v6.{BOOKS[b]}.unique.{s}','original/AOVL30_v6/dual.py:transform,ridge',b,s,ip[u],mp[u],x6[self.rows[ip[u]]],(yp[u].argmax(1)==s).astype('f4'),v6fit,500.,weights[u],cash=cp[u])
                    c=v7['sidecols'](s);weight=np.minimum(4,1+np.abs(own-opp)/100);self.add(f'v7.{BOOKS[b]}.unique.{s}','vault/AOVL30_v7/fit.py:sidecols,basis,weighted Ridge',b,s,ip[u],mp[u],x7[self.rows[ip[u]]][:,c],(yp[u].argmax(1)==s).astype('f4'),reg_scaled,v7['basis'],650.,weight[u],cash=cp[u]);chosen=self.side[ip]==s;target=np.column_stack([(opp>0).astype('f4')-(own>0),np.arcsinh((opp-own)/100)])
                    self.add(f'v7.{BOOKS[b]}.contrast.{s}','vault/AOVL30_v7/fit.py:basis,Ridge',b,s,ip[chosen],mp[chosen],x7[self.rows[ip[chosen]]],target[chosen],reg_scaled,v7['basis'],800.,cash=cp[chosen])
                    for z in range(2):self.add(f'v7.{BOOKS[b]}.tree{z}.{s}','vault/AOVL30_v7/fit.py:reg',b,s,ip[chosen],mp[chosen],x7[self.rows[ip[chosen]]],target[chosen,z],v7['reg'],1730+10*s+z,cash=cp[chosen])
                    for hh,h in [('p15',1),('p30',2)]:
                        E=self.e[:,b,s,h];ok=(E[:,7]>0)&(E[:,8]<self.cutoff);j=np.flatnonzero(ok);t=E[j,9]*(1 if b==1 else -1);self.add(f'v4.{BOOKS[b]}.{hh}.{s}','original/AOVL30_v4/entry_whatif.py:LogisticRegression',b,s,j,E[j,8],x4[self.rows[j]],(t>0).astype('f4'),logistic,cash=E[j,9]);
                    j=np.flatnonzero(np.isfinite(late[:,b,s]));
                    for tag,threshold in [('late',0),('late50',49),('late100',99)]:self.add(f'v4.{BOOKS[b]}.{tag}.{s}','original/AOVL30_v4/entry_whatif.py:LogisticRegression',b,s,j,mature[j,b,s],x4[self.rows[j]],(late[j,b,s]>threshold).astype('f4'),logistic,cash=late[j,b,s]*(1 if b==1 else -1))
                    for k in (0,1):
                        j=np.flatnonzero(np.isfinite(ends[:,b,s,k]));self.add(f'v4.{BOOKS[b]}.end{15+15*k}.{s}','original/AOVL30_v4/entry_whatif.py:LogisticRegression',b,s,j,mature[j,b,s],x4[self.rows[j]],(ends[j,b,s,k]>0).astype('f4'),logistic,cash=ends[j,b,s,k]*(1 if b==1 else -1))
                    # Original V4 competing-direction target, sole-positive
                    # native path labels, never actual inferred opposite side.
                    self.add(f'v4.{BOOKS[b]}.competing30.{s}','original/AOVL30_v4/competing.py:LogisticRegression',b,s,ip[ex],mp[ex],x4[self.rows[ip[ex]]],(yp[ex,s]>0).astype('f4'),logistic,cash=cp[ex]);self.add(f'v5.{BOOKS[b]}.sequence30.{s}','original/AOVL30_v5/research.py:sequence classifier',b,s,ip[ex],mp[ex],x5[self.rows[ip[ex]]],(yp[ex,s]>0).astype('f4'),v5fit,cash=cp[ex]);j=np.flatnonzero(np.isfinite(late[:,b,s]));self.add(f'v5.{BOOKS[b]}.late50.{s}','original/AOVL30_v5/research.py:sequence classifier',b,s,j,mature[j,b,s],x5[self.rows[j]],(late[j,b,s]>=50).astype('f4'),v5fit,cash=late[j,b,s]*(1 if b==1 else -1))
                if b==0:self.add(f'v5.actual.realized50.{s}','original/AOVL30_v5/research.py:sequence classifier selected-side label',b,s,i,mt,x5[self.rows[i]],(y>=50).astype('f4'),v5fit,cash=cash)
                for mode in (0,1):
                    x8=self.c.entry(f'v8_original_input_mode{mode}',ids);cols=np.r_[np.arange(168),168+s];z9=v9['transform'](x8,v9x);u10=np.tanh(np.column_stack([x8[:,::3],x8[:,-19:],v10x,v9x[:,::2],density]).astype('f4'));z10=np.column_stack([np.ones(n,'f4'),u10,u10*u10,u10[:,-36:]*u10[:,[-35]]]).astype('f4')
                    if b==0:
                        self.add(f'v8.mode{mode}.actual.{s}','vault/AOVL30_v8/fit.py:basis,Ridge',b,s,i,mt,x8[self.rows[i]][:,cols],np.column_stack([y>0,np.arcsinh(y/100)]),reg_scaled,v8['basis'],850.,cash=cash);self.add(f'v10.mode{mode}.actual.{s}','vault/AOVL30_v10/research.py:fit',b,s,i,mt,z10[self.rows[i]],np.column_stack([y>0,np.arcsinh(y/100)]),gram10,cash=cash)
                    else:
                        self.add(f'v8.mode{mode}.{BOOKS[b]}.unique.{s}','vault/AOVL30_v8/fit.py:basis,Ridge',b,s,ip[u],mp[u],x8[self.rows[ip[u]]][:,cols],(yp[u].argmax(1)==s).astype('f4'),reg_scaled,v8['basis'],1100.,cash=cp[u]);ch=self.side[ip]==s;tar=np.column_stack([(own<=0)&(opp>0),(own>0)&(opp<=0),np.arcsinh((opp-own)/100.)]);
                        for tag,cc in [('raw',np.arange(168)),('joint',np.arange(x8.shape[1]))]:self.add(f'v8.mode{mode}.{BOOKS[b]}.{tag}.{s}','vault/AOVL30_v8/fit.py:basis,Ridge',b,s,ip[ch],mp[ch],x8[self.rows[ip[ch]]][:,cc],tar[ch],reg_scaled,v8['basis'],900.,cash=cp[ch]);
                        self.add(f'v10.mode{mode}.{BOOKS[b]}.unique.{s}','vault/AOVL30_v10/research.py:fit',b,s,ip[u],mp[u],z10[self.rows[ip[u]]],(yp[u].argmax(1)==s).astype('f4'),gram10,cash=cp[u]);
        self.path_families(q,rr,v9,v10,density,v9x,v10x,ids)
        self.unavailable.extend(['V2 R3 exact economic execution arms require original two policy paths, not virtual extrema.', 'V3 reference imitation/native economic arm and lifecycle fit require original reference/policy domains.', 'V5 historical authority classifier and V7 broad prototypes need their specialized source populations; cooperative authority is not being fitted.', 'V10 full neighbor target fit requires full opportunity outcomes beyond matched trades.'])
    def path_families(self,q,rr,v9,v10,density,v9x,v10x,ids):
        from path_learner_evidence import evidence
        from connect import funcs
        p,l,d,m,match=evidence(self,q);self.path_peak_matches=match
        phi=funcs(8,'robust.py',['phi'])['phi'];n=len(ids)
        def gram(X,Y,reg):
            z=X.astype('f8');return solve(z.T@z+np.eye(z.shape[1])*reg,z.T@Y,assume_a='pos')
        for mode in (0,1):
            x8=self.c.entry(f'v8_original_input_mode{mode}',ids);z9=v9['transform'](x8,v9x);u=np.tanh(np.column_stack([x8[:,::3],x8[:,-19:],v10x,v9x[:,::2],density]).astype('f4'));z10=np.column_stack([np.ones(n,'f4'),u,u*u,u[:,-36:]*u[:,[-35]]]);z8=phi(x8)
            for b in range(3):
                for s in range(2):
                    i,mt,cash,y=self.selection(b,s);ok=np.isfinite(p[i,b,s]).all(1);i=i[ok];mt=mt[ok];cash=cash[ok];y=y[ok];L=l[i,b,s];P=p[i,b,s]
                    target=np.column_stack([y>0,y>10,y>20,y>50,y>100,y>200,np.arcsinh(y/100),P[:,1]/30000,P[:,2]/30000]);
                    if b==0:self.add(f'v9.mode{mode}.actual.path.{s}','vault/AOVL30_v9/scan.cpp:outcomes; research.py:Gram 1000',b,s,i,mt,z9[self.rows[i]],target,gram,1000.,cash=cash)
                    tar10=np.column_stack([y>0,y>20,y>100,np.tanh(L[:,4]/100),L[:,2]/30000,np.exp(np.minimum(0,L[:,1])/100),np.arcsinh(y/100),np.tanh(L[:,3]/100)])
                    self.add(f'v10.mode{mode}.{BOOKS[b]}.path.{s}','vault/AOVL30_v10/scan.cpp:labels10; research.py:fit',b,s,i,mt,z10[self.rows[i]],tar10,gram,900.,cash=cash)
                    if b==0:continue
                    ip,mp,cp,yp=self.selection(b,s,True);ok=(m[ip,b-1]>=0)&np.isfinite(p[ip,b]).all((1,2));ip=ip[ok];mp=np.maximum(mp[ok],m[ip,b-1]);cp=cp[ok];yp=yp[ok];delays=d[ip,b-1];P=p[ip,b];target=np.stack([*((yp>v).astype('f4') for v in [0,10,20,50,100,200]),np.arcsinh(yp/100),P[:,:,1]/30000,P[:,:,2]/30000,(delays>0).mean(1)],2).reshape(-1,20)
                    if s==0:self.add(f'v9.mode{mode}.{BOOKS[b]}.distribution','vault/AOVL30_v9/scan.cpp:outcomes; research.py:Gram 1000',b,-1,ip,mp,z9[self.rows[ip]],target,gram,1000.,cash=cp,domain='matched_with_independent_delays')
                    ch=self.side[ip]==s;yy=np.concatenate([yp[:,None,:],delays],1);vv=yy[:,:,s];alt=yy[:,:,1-s];h=(alt>0).astype('f4')-(vv>0).astype('f4');tar=np.column_stack([h[:,0],h.mean(1),np.arcsinh((alt[:,0]-vv[:,0])/100),np.arcsinh((alt.min(1)-vv.min(1))/100)])
                    self.add(f'v8.mode{mode}.{BOOKS[b]}.robust.{s}','vault/AOVL30_v8/scan.cpp:peak; robust.py:phi,Gram 650',b,s,ip[ch],mp[ch],z8[self.rows[ip[ch]]],tar[ch],gram,650.,cash=cp[ch],domain='matched_with_independent_delays')
    def stateful_v11(self):
        # The exact original classes are used; only their book accumulation
        # is split to avoid inventing Actual opposite-side outcomes.
        from connect import funcs
        import lightgbm as lgb
        from scipy.special import expit
        p=VAULT/'AOVL30_v11/research.py';env=load_original(11,['RidgeBook','Grammar','Analog','targets'],extra={'expit':expit});B=self.read('v11_basis');T=self.read('v11_analog_trajectory');G=self.c.field('v11_trajectory_convolution')[:,320:];ev=funcs(11,'event_research.py',['feature','train_lgb'],{'lgb':lgb});event=ev['feature'](self.c.field('v11_quote_event'),np.zeros(self.c.n,'i4'))
        def ridge(X,Y,b,s):
            book=env['RidgeBook'](X.shape[1]);
            if b==0:book.ag[s]+=X.T@X;book.ah[s]+=X.T@Y;book.na[s]+=len(X);return book.fit()[1][s]
            if b==1:book.g+=X.T@X;book.h+=X.T@Y;book.nn+=len(X);return book.fit()[0]
            book.vg+=X.T@X;book.vh+=X.T@Y;book.nv+=len(X);return book.fit()[2]
        def grammar(X,Y,slot):
            g=env['Grammar']();g.upd(X,Y.astype('i1'),slot);w,pr=g.coef();return w[slot],pr[slot]
        def analog(X,Y,b,s):
            ar=env['Analog']();rng=np.random.default_rng(11000)
            emptyX=np.empty((0,X.shape[1]),'f4');emptyY=np.empty((0,2),'f4');emptyS=np.empty(0,'i1')
            if b==0:
                ay=np.full((len(Y),2),np.nan,'f4');ay[:,s]=Y;ar.add(emptyX,emptyY,X,ay,np.full(len(Y),s,'i1'),rng)
            else:ar.add(X,Y,emptyX,emptyY,emptyS,rng)
            return ar.fit()
        for s in (0,1):
            i,mt,cash,y=self.selection(0,s);x=B[self.rows[i]];self.add(f'v11.actual.ridge.{s}',str(p.relative_to(ROOT))+':RidgeBook.fit',0,s,i,mt,x,np.column_stack([y>0,np.arcsinh(y/100),y>20]),ridge,0,s,cash=cash);self.add(f'v11.actual.grammar.{s}',str(p.relative_to(ROOT))+':Grammar.upd,coef',0,s,i,mt,G[self.rows[i]],(y>0).astype('f4'),grammar,2+s,cash=cash);self.add(f'v11.actual.analog.{s}',str(p.relative_to(ROOT))+':Analog.add,fit',0,s,i,mt,T[self.rows[i]],y,analog,0,s,cash=cash)
            for b in range(3):
                i,mt,cash,y=self.selection(b,s);X=event[self.rows[i]]
                for name,label,kind in [('positive',y>0,'binary'),('margin',y>20,'binary'),('utility',np.arcsinh(y/100),'regression')]:self.add(f'v11.{BOOKS[b]}.event.{name}.{s}','original/AOVL30_v11/event_research.py:feature,train_lgb',b,s,i,mt,X,label,ev['train_lgb'],kind,cash=cash)
            for b in (1,2):
                i,mt,cash,y=self.selection(b,s,True);tar=env['targets'](y);x=B[self.rows[i]];u=(y.max(1)>0)&(y[:,0]!=y[:,1]);
                if s==0:self.add(f'v11.{BOOKS[b]}.ridge.both',str(p.relative_to(ROOT))+':RidgeBook.fit',b,-1,i,mt,x,tar,ridge,1,0,cash=cash);self.add(f'v11.{BOOKS[b]}.unique.both',str(p.relative_to(ROOT))+':RidgeBook.fit',b,-1,i[u],mt[u],x[u],np.column_stack([y[u].argmax(1)==0,y[u].argmax(1)==1]),ridge,2,0,cash=cash[u]);self.add(f'v11.{BOOKS[b]}.analog.both',str(p.relative_to(ROOT))+':Analog.add,fit',b,-1,i,mt,T[self.rows[i]],y,analog,1,0,cash=cash)
                self.add(f'v11.{BOOKS[b]}.grammar.{s}',str(p.relative_to(ROOT))+':Grammar.upd,coef',b,s,i,mt,G[self.rows[i]],(y[:,s]>0).astype('f4'),grammar,s,cash=cash);self.add(f'v11.{BOOKS[b]}.grammar.unique.{s}',str(p.relative_to(ROOT))+':Grammar.upd,coef',b,s,i[u],mt[u],G[self.rows[i[u]]],(y[u].argmax(1)==1).astype('f4'),grammar,4,cash=cash[u])
        self.unavailable.append('V11 event coverage classifier and Meta disagreement learning need full opportunity and out-of-fit prediction populations, not a selected-trade subset.')
    def validate(self,scratch=None,month=7):
        if scratch is not None:self.earlier(scratch,month)
        self.stateful_v11()
        self.ridge_families();self.neural_and_distribution();self.stages()
        report=[j.validate(self.cutoff) for j in self.jobs];assert len({j.name for j in self.jobs})==len(report)
        # Each job has access to native peer outcome packets via the original
        # reciprocal interface. This is evidence binding, not policy fitting.
        counts={};c=self.c
        for b,(t,r) in enumerate(EDGES):
            h1=0 if t==0 else 2;h2=0 if r==0 else 2;counts[str(b)]=sum(len(c.paired('v11_trajectory_convolution',b,s,d,h1,h2,self.cutoff)['rows']) for s in (0,1) for d in (0,1))
        assert all(counts.values());return dict(cutoff=self.cutoff,source_bank_sha256=c.manifest['family_inputs_sha256'],native_evidence_sha256=sha(Path(str(c.receipt)+'.evidence')),bound_jobs=len(report),book_jobs={b:sum(j.book==b for j in self.jobs) for b in BOOKS},family_jobs={str(v):sum(j.name.startswith(f'v{v}.') for j in self.jobs) for v in range(2,22)},six_path_pair_counts=counts,fit_executed=False,path_peak_matches=getattr(self,"path_peak_matches",0),jobs=report,unavailable=self.unavailable,limitations=['Original V2–V11 learner callbacks retain distinct target domains; complete historical fit/router integration is not claimed. V13 coverage/neighbor, V14 shadow cost, V15 capacity cost, V16/V17 branch/capacity/tree heads, V19 contrastive/wait and V20 sequential/first-passage fit heads still require their own exact outcome contracts. The V21 Actual joint target is unavailable on unexecuted side. Stage records are explicitly hypothetical new-entry observations, not actual outcomes. No learned cooperative authority or model promotion.'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('bank');p.add_argument('native');p.add_argument('contracts');p.add_argument('output',type=Path);p.add_argument('--cutoff',type=int);p.add_argument('--scratch',type=Path);p.add_argument('--month',type=int,default=7);a=p.parse_args();r=Connection(a.bank,a.native,a.contracts,a.cutoff).validate(a.scratch,a.month);a.output.write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k not in ('jobs','limitations','unavailable')},indent=2))
