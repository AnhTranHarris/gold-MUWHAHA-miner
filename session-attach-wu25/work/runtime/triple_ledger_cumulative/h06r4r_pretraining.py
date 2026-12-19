"""Source-exact H06R 4R frozen inference and independent native learner inputs.
No fitting, optimization, or order authority. Source and native paths stay distinct.
"""
import ctypes as C
import json
from types import SimpleNamespace, MappingProxyType
import numpy as np
import pandas as pd
from h06r4q_pretraining import RaceSource, NativeRace, CONFIGS, ORIGINS, LAT, NA, scan, W, P4
from h06r4c_pretraining import H, D, ro, sha, original_defs, immutable_npz, ptr
from h06r4p_pretraining import V
R4=P4.parent/'H06R4R'
L=C.CDLL(str(W/'h06r4r_original_project.so'))
L.project.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p];L.project.restype=None
# Shared globals are essential: the original trace routine assigns the frozen
# projection and phase on p4 before calling its basis/state feature functions.
import types
p4=types.ModuleType('h06r4r_original_basis');p4.O=V
p4.__dict__['np']=np
original_defs(V/'research.py',('basis','statefeat'),(),p4.__dict__)
f4=SimpleNamespace(**original_defs(next(D.glob('*CYCLE4F*'))/'run.py',('score',),(),dict(np=np,h=SimpleNamespace(**H))))
R=original_defs(R4/'run.py',('pred','design','rawproj','trace','hazardpred','feats','policy','decide','score'),('MODES','ROLES','INF'),dict(np=np,L=L,ptr=ptr,B=R4.parent,p4=p4,q4=SimpleNamespace(NA=NA),f4=f4,h=SimpleNamespace(**H)))
MODES=tuple(R['MODES']);ROLES=tuple(R['ROLES'])
# Only change selected-side assertion for explicitly marked native hypothetical
# side projections. No formula changes; source trace retains original assertion.
import ast
_tree=ast.parse((R4/'run.py').read_text())
_fn=next(x for x in _tree.body if isinstance(x,ast.FunctionDef) and x.name=='trace');_fn.name='native_trace'
_assert=next(x for x in ast.walk(_fn) if isinstance(x,ast.Assert));assert isinstance(_assert.test,ast.BoolOp) and len(_assert.test.values)==2
_assert.test=_assert.test.values[0]
exec(compile(ast.fix_missing_locations(ast.Module(body=[_fn],type_ignores=[])),str(R4/'run.py'),'exec'),R)

def flatten(q,gap,a,month,trace=False,labels=True):
    z=dict(a);i,j=np.where(z['o']>0);z['i']=i.astype('i4');z['off']=z['o'][i,j];z['x']=z['x'][i,j];z['y']=z['y'][i,j];z['g']=(z['s'][i]*3+z['x'][:,11]).astype('i1');z['t']=q['t'][z['f']];z['basis']=R['design'](z['x']);z['trace'],checks=R['trace'](q,z,month) if trace else (np.zeros((len(i),16),'f4'),0)
    if labels:
        diff=[];known=[];damage=[]
        for lat in LAT:
            v,k,_=H['grade'](q,gap,z['f'][i],z['s'][i],z['off'],lat);b,bk,_=H['grade'](q,gap,z['f'],z['s'],z['r'],lat)
            diff.append(v-b[i]);known.append(k&bk[i]);damage.append((b[i]>0)&(v<=0))
        z['delta']=np.min(diff,axis=0).clip(-1500,1500).astype('f4');z['known']=np.logical_and.reduce(known);z['damage']=np.logical_or.reduce(damage)
    return z,checks

def hazard_targets(z):
    y=z['y'];event=y[:,:,:,0];hot=np.eye(4,dtype='f4')[event];ret=(y[:,:,:,3]==1).astype('f4');cash=np.where(y[:,:,:,1]!=NA,np.clip((y[:,:,:,1]-z['x'][:,0,None,None]*100)/200,-5,5),0).astype('f4');return np.concatenate([hot,ret[:,:,:,None],cash[:,:,:,None]],axis=3).reshape(len(y),54)

def args(z,mask,ap=None,sp=None):
    """Exact original ridge argument contracts; no solver invoked."""
    if ap is None:
        Y=hazard_targets(z)
        for g in range(6):
            k=np.flatnonzero(mask[z['i']]&(z['g']==g));yield dict(group=g,mode='hazard',x=ro(z['basis'][k]),y=ro(Y[k]),enabled=len(k)>=80,ridge_diagonal=max(10,len(k)*.004))
    else:
        for mode in MODES:
            X=R['feats'](z,mode,ap,sp)
            for g in range(6):
                k=np.flatnonzero(mask[z['i']]&z['known']&(z['g']==g));Y=z['delta'][k]-(15 if g%3==2 else 75)*z['damage'][k];yield dict(group=g,mode=mode,x=ro(X[k]),y=ro(Y),enabled=len(k)>=80,ridge_diagonal=max(10,len(k)*.004))

class EconomicSource:
    def __init__(self,race):
        self.race=race;self.month=race.month;self.q=race.q;self.gap=race.gap;self.bank={};self.gates={};self._fold_cache={}
        m=self.month
        if getattr(race,'received_only',False):
            from received_quote_input import verify_model_assets
            verify_model_assets(R4,m,[f'models_{m}.npz',f'gates_{m}.json'])
        else:
            for n,h in json.loads((R4/f'complete_{m}.json').read_text()).items():assert sha(R4/n)==h
        self.gates=json.loads((R4/f'gates_{m}.json').read_text())
        for n,w in immutable_npz(R4/f'models_{m}.npz').items():
            a,g=n.rsplit('_',1);self.bank.setdefault(a,{})[int(g)]=w
    def sample(self,origin):return flatten(self.q,self.gap,self.race.sample(origin),self.month,origin==CONFIGS[0],origin!='source')
    def forecasts(self,z):return R['hazardpred'](z,self.bank.get('actual_h',{})),R['hazardpred'](z,self.bank.get('source_h',{}))
    def requests(self,z,origin):
        req={'reference':z['r']};ap,sp=self.forecasts(z)
        if self.month==1:return req,ap,sp
        for mode in MODES:
            if mode=='trace_race' and origin!=CONFIGS[0]:continue
            p=R['policy'](z,mode,ap,sp,self.bank.get(mode,{}))
            for role in ROLES:
                key=mode+'_'+role;req[key]=R['decide'](z,p,self.gates[key],role);req[key+'_shadow']=R['decide'](z,p,0,role)
            a,b=req[mode+'_profit'],req[mode+'_loss'];r=z['r'];req[mode+'_combined']=np.where(a==r,b,np.where(b==r,a,np.minimum(a,b)))
        return req,ap,sp
    def check_samples(self):
        rows=[];qa=[];fore=[];total=0
        for origin in CONFIGS:
            z,c=self.sample(origin);req,ap,sp=self.requests(z,origin);n=len(z['f']);qa.append(dict(month=self.month,config=origin,paths=n,events=len(z['i']),projection_prefix=c))
            old=immutable_npz(R4/f'decisions_{self.month}.npz');np.testing.assert_array_equal(z['ix'],old[origin+'_indices'])
            for k,v in req.items():
                np.testing.assert_array_equal(v,old[origin+'_'+k]);total+=len(v)
                for lat in LAT:rows.append(dict(month=self.month,config=origin,policy=k,lat=lat,**R['score'](self.q,self.gap,z,v,np.ones(n,bool),lat)))
            if self.month>1:
                Y=np.eye(4)[z['y'][:,:,:,0]]
                for nm,v in [('actual',ap),('source',sp)]:
                    p=v.reshape(-1,3,3,6)[:,:,:,:4];fore.append(dict(month=self.month,config=origin,model=nm,n=int(np.prod(Y.shape[:3])),brier_sum=float(((p-Y)**2).sum())))
        pd.testing.assert_frame_equal(pd.DataFrame(rows),pd.read_csv(R4/f'score_{self.month}.csv'),check_dtype=False)
        pd.testing.assert_frame_equal(pd.DataFrame(qa),pd.read_csv(R4/f'qa_{self.month}.csv'),check_dtype=False)
        if fore:pd.testing.assert_frame_equal(pd.DataFrame(fore),pd.read_csv(R4/f'forecast_{self.month}.csv'),check_dtype=False,rtol=1e-6)
        return dict(month=self.month,paths=sum(a['paths'] for a in qa),events=sum(a['events'] for a in qa),requests=total,score_rows=len(rows),projection_checks=sum(a['projection_prefix'] for a in qa),forecast_rows=len(fore))
    def fold_inputs(self,prior):
        if self.month!=prior.month+1:raise ValueError('original chronological prior month only')
        z,_=prior.sample(CONFIGS[0]);src,_=prior.sample('source');days=np.unique(z['t']//86400000);a=days[int(.35*len(days))]*86400000;b=days[int(.65*len(days))]*86400000;ap,sp=self.forecasts(z)
        for name,d in [('actual_h',z),('source_h',src)]:
            for x in args(d,d['t']+32000<a):yield dict(x,origin=name,phase='hazard',split=a)
        for x in args(z,(z['t']>=a)&(z['t']+32000<b),ap,sp):yield dict(x,phase='economic',split=b)
    def calibration_rows(self,prior):
        if self.month!=prior.month+1:raise ValueError('original chronological prior month only')
        z,_=prior.sample(CONFIGS[0]);days=np.unique(z['t']//86400000);b=days[int(.65*len(days))]*86400000;cm=z['t']>=b;ap,sp=self.forecasts(z)
        for mode in MODES:
            p=R['policy'](z,mode,ap,sp,self.bank.get(mode,{}))
            for role in ROLES:
                for th in (0,10,25,50,100):
                    rr=R['decide'](z,p,th,role);sc=[R['score'](prior.q,prior.gap,z,rr,cm,lat) for lat in LAT];yield dict(month=self.month,policy=mode+'_'+role,threshold=th,worst_delta=min(x['delta_cents'] for x in sc),lost_known=max(x['lost_known'] for x in sc),changed=sc[0]['changed'])

class NativeEconomics:
    """Every 4Q native book/side lane supplies original 4R inference and
    target contracts. Reference 4R policy remains non-authoritative. Actual
    uses true request; virtual target uses its signed observed extremum, not
    a fictional request or latency-settled native trade."""
    def __init__(self,source,race):
        self.source=source;self.race=race;self.cutoff=race.cutoff;self.histories={k:[] for k in race.histories};self.cache={};q=source.q[:self.cutoff];gap=source.gap[:self.cutoff]
        packs=[(k,v) for k,v in race.cache.items() if v is not None];matched=[];maps={};tf=source.race.trace.z['f']
        for k,v in packs:
            f=int(v['evidence'][1]);j=int(np.searchsorted(tf,f))
            if j<len(tf) and tf[j]==f:matched.append((k,v,j))
        if matched:
            ff=np.array([v['evidence'][1] for _,v,_ in matched],'i4');ss=np.array([k[2] for k,_,_ in matched],'i1');ix=np.array([j for _,_,j in matched],'i4');ii=np.repeat(np.arange(len(matched),dtype='i4'),[len(v['event']) for _,v,_ in matched]);off=np.concatenate([v['event']-v['evidence'][1] for _,v,_ in matched]).astype('i4')
            tr,self.projection_checks=R['native_trace'](q,dict(f=ff,s=ss,ix=ix,i=ii,off=off),source.month)
            for j,(k,v,_) in enumerate(matched):maps[k]=ro(tr[ii==j])
        else:self.projection_checks=0
        for k,v in packs:
            f=int(v['evidence'][1]);b,s=k[1:];x=v['features'];n=len(x);off=(v['event']-f).astype('i4');z=dict(i=np.zeros(n,'i4'),f=np.array([f],'i4'),s=np.array([s],'i1'),r=np.array([v['boundary']-f],'i4'),off=off,x=x,y=v['labels'],g=(s*3+x[:,11]).astype('i1'),basis=R['design'](x),trace=maps.get(k));ap,sp=source.forecasts(z)
            # 4R exact hypothetical 3-latency alternate grade. Keep virtual
            # signed reference cash separate from original Actual reference grade.
            base=[];alternative=[];known=[];damage=[];sign=-1 if b==2 else 1
            for lat in LAT:
                a,ak,_=H['grade'](q,gap,np.full(n,f,'i4'),np.full(n,s,'i1'),off,lat)
                if b==0:
                    bb,bk,_=H['grade'](q,gap,z['f'],z['s'],z['r'],lat);bv=int(bb[0]);ok=bool(bk[0])
                    if lat==0 and ok:assert bv==v['signed_cash']
                else:bv=v['signed_cash'];ok=True
                base.append(bv);alternative.append(a);known.append(ak&ok);damage.append((sign*bv>0)&(sign*a<=0))
            alt=np.stack(alternative,axis=1);base=np.asarray(base,'i8');ok=np.logical_and.reduce(known);delta=np.min(sign*(alt-base),axis=1).clip(-1500,1500).astype('f4');dmg=np.logical_or.reduce(damage)
            # Distinct native book target; original source objective is unchanged.
            z.update(delta=delta,known=ok,damage=dmg);scores={};features={};targets={};requests={}
            for mode in MODES:
                if mode=='trace_race' and z['trace'] is None:continue
                features[mode]=ro(R['feats'](z,mode,ap,sp));scores[mode]=ro(R['policy'](z,mode,ap,sp,source.bank.get(mode,{}))) if source.month>1 else None
                targets[mode]=ro(delta-np.where(z['g']%3==2,15,75)*dmg)
                if source.month>1:
                    rr={role:ro(R['decide'](z,scores[mode],source.gates[mode+'_'+role],role)) for role in ROLES}
                    rr.update({role+'_shadow':ro(R['decide'](z,scores[mode],0,role)) for role in ROLES})
                    a,breq=rr['profit'],rr['loss'];r=z['r'];rr['combined']=ro(np.where(a==r,breq,np.where(breq==r,a,np.minimum(a,breq))))
                    requests[mode]=MappingProxyType(rr)
            self.cache[k]=MappingProxyType(dict(race=v,book=b,side=s,event=v['event'],group=ro(z['g']),basis=ro(z['basis']),hazard_target=ro(hazard_targets(z)),actual_hazard=ro(ap),source_hazard=ro(sp),trace=z['trace'],features=MappingProxyType(features),frozen_scores=MappingProxyType(scores),reference_requests=MappingProxyType(requests),economic_targets=MappingProxyType(targets),known=ro(ok),baseline_signed_cash=ro(base),alternative_signed_cash=ro(alt),ready=v['ready']))
        for key,rows in race.histories.items():
            for ident,a,b,ready in rows:
                def get(v):return self.cache[(int(v['evidence'][0]),int(v['evidence'][4]),int(v['evidence'][5]))]
                self.histories[key].append((ident,get(a),get(b) if b is not None else None,ready))
    def read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid recipient/frontier')
        return tuple(x for x in self.histories[key] if x[-1]<cutoff)
    def target_inputs(self,key,cutoff):
        for ident,a,b,ready in self.read(key,cutoff):yield dict(identity=ident,own=a,peer=b,ready=ready)
    def source_learner_arguments(self,key,prior):
        if key not in self.histories:raise ValueError('invalid recipient')
        # Source samples carry their original side; the recipient consumes its
        # corresponding original side groups, not a relabelled Actual outcome.
        if prior.month not in self.source._fold_cache:self.source._fold_cache[prior.month]=tuple(self.source.fold_inputs(prior))
        for x in self.source._fold_cache[prior.month]:
            if x['group']//3==key[1]:yield dict(x,recipient=key,reference_only=True)
    def learner_arguments(self,key,cutoff,peer=False):
        rows=[r[2 if peer else 1] for r in self.read(key,cutoff)];rows=[r for r in rows if r is not None]
        if not rows:return
        for mode in ('hazard',)+MODES:
            for g in range(6):
                xx=[];yy=[]
                for p in rows:
                    if mode!='hazard' and mode not in p['features']:continue
                    k=p['group']==g
                    if mode!='hazard':k &=p['known']
                    if not k.any():continue
                    xx.append((p['basis'] if mode=='hazard' else p['features'][mode])[k]);yy.append((p['hazard_target'] if mode=='hazard' else p['economic_targets'][mode])[k])
                if xx:
                    x=np.concatenate(xx);y=np.concatenate(yy);yield dict(recipient=key,peer=peer,mode=mode,group=g,x=ro(x),y=ro(y),enabled=len(y)>=80,ridge_diagonal=max(10,len(y)*.004))

def connect_h06r4r_native(race_source,race_receiver):
    src=EconomicSource(race_source);native=NativeEconomics(src,race_receiver)
    return src,native,dict(lanes={str(k):len(v) for k,v in native.histories.items()},native_paths=len(native.cache),trace_available=sum(p['trace'] is not None for p in native.cache.values()),projection_checks=native.projection_checks,fit_called=False,authority_changed=False)
