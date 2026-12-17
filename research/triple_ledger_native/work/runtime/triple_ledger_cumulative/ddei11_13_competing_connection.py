"""Source-native DDEI11/12/13 pretraining connection, without fitting or authority.
Original signed source coordinates retained; Loss objective separately oriented.
"""
from ddei07_08_morphology_connection import *
import io, zipfile
import lightgbm as lgb
from scipy.optimize import minimize_scalar
ROOT11=W/'original_ddei11_13'; B11=ROOT11/'DDEI11'; B12=ROOT11/'DDEI12'; B13=ROOT11/'DDEI13'
PINS11={n:h for h,n in (line.split(maxsplit=1) for line in (ROOT11/'SHA256SUMS').read_text().splitlines() if line.strip())}
for name in ('DDEI11/run.py','DDEI11/engine.cpp','DDEI11/engine.so','DDEI12/run.py','DDEI12/atlas.cpp','DDEI12/atlas.so','DDEI13/run.py'):
    if sha(ROOT11/name)!=PINS11[name]:raise ValueError('Original DDEI source mismatch: '+name)
L11=lib(B11/'engine.so',{'extract':[P,I,P,P,I]+[P]*7})
L12=lib(B12/'atlas.so',{'atlas':[P,I,P,P,P,P,I,P,P]})
D11=namespace(B11/'run.py',('trace','scan','rawfeat','targets','fit_fore','forepred','basis','fit','predict','action','score','calibrate','qa'),('K','DIMS','H','LL','YD','AGES','LEVEL','FAMS','FD'),A=D7,R=D6,L=L11,LAT=[0,250,1000],io=io)
# Original K,DIMS,H,LL,YD are separate assignments; original_definitions retains them.
D12=namespace(B12/'run.py',('prov','calc','check'),('AGE','BAR','H','SH','NAMES','EN'),L=L12,A=D11)
D13=namespace(B13/'run.py',('rows','features','ids','empirical','temperature','fit','pred'),('AGES','H','L','BS','FAMS','EPS','G'),A=D11,lgb=lgb,minimize_scalar=minimize_scalar)
FIELDS11=('f','s','r','ix','x','o','v','k','y','yk','rel','trace','base','bk','time','identity','matched','end','ready_ms','signed_v','signed_y','signed_base')

class TraceFiles:
    """Supply existing original extracted archive bytes to unchanged trace()."""
    def __init__(self,m):
        self.month=m;self.p=W/'original_h06r_cycle4p/H06R4P';self.t=W/'original_h06r_cycle4t/H06R4T'
        self.files={}
        for d,prefix in ((self.p,'H06R4P'),(self.t,'H06R4T')):
            name=f'trace_{m}.npz';p=d/name;receipt=json.loads((d/f'complete_{m}.json').read_text())
            expected=receipt.get('trace_sha') or receipt.get('files',{}).get(name) or receipt.get(name)
            if expected!=sha(p):raise ValueError('Original entry trace identity mismatch: '+str(p))
            self.files[prefix+'/'+name]=p
        with np.load(self.files[f'H06R4P/trace_{m}.npz'],allow_pickle=False) as a:
            self.f=a['f'];self.s=a['side'];self.fallback=bool(a['fallback'][0])
    def glob(self,pattern):return iter([pattern])
    def ZipFile(self,pattern):
        files=self.files
        class View:
            def __enter__(self):return self
            def __exit__(self,*a):return False
            def read(self,name):return files[name].read_bytes()
        return View()
    def matched_trace(self,f,s,matched):
        ix=np.searchsorted(self.f,f);valid=matched&(ix<len(self.f));j=np.flatnonzero(valid);valid[j]&=(self.f[ix[j]]==f[j])&(self.s[ix[j]]==s[j]);j=np.flatnonzero(valid)
        out=np.zeros((len(f),19),'f4') # Original trace() unknown marker, not a prediction.
        if len(j):out[j]=clone(D11.trace,B=self,zipfile=self)(self.month,'R99 broad',f[j],s[j])
        return out

def landmark_inputs(q,g,z,trace,loss=False):
    rows=[]
    for j,e in enumerate(z['end']):
        f=z['f'][j:j+1];s=z['s'][j:j+1];r=z['r'][j:j+1];end=int(e)
        x,o,v,k,y,yk,rel=D11.scan(q[:end],f,s)
        base,bk=zip(*(D6.grade(q[:end],g[:end],f,s,r,lat) for lat in D6.LAT))
        base=np.stack(base,1);bk=np.stack(bk,1);sv=v.copy();sy=y.copy();sb=base.copy()
        if loss:
            v=-v;base=-base;y=y.copy();y[...,:2]=sy[...,[1,0]];y[...,2:10]=-sy[...,2:10]
        rows.append(dict(x=x,o=o,v=v,k=k,y=y,yk=yk,rel=rel,base=base,bk=bk,signed_v=sv,signed_y=sy,signed_base=sb))
    result={k:np.concatenate([a[k] for a in rows]) for k in rows[0]} if rows else {}
    result.update({k:z[k] for k in ('f','s','r','ix','identity','matched','end','ready_ms')});result.update(trace=trace,time=q['t'][z['f']]);return result

def atlas_lane(q,z):
    # Original atlas is aggregated in signed cents, not fabricated Actual cash.
    a=np.zeros(D12.SH,'i8');e=np.zeros((6,2,9),'i8');t=z['trace'];p=np.zeros(len(t),'i1');p[t[:,1]>0]=1;k=(t[:,0]>0)&(t[:,1]==0);p[k]=2+np.argmax(t[k,13:17],axis=1)
    for j,end in enumerate(z['end']):
        i=slice(j,j+1);x,y=D12.calc(q[:int(end)],z['f'][i],z['s'][i],z['r'][i],p[i]);a+=x;e+=y
    return a,e

def frozen11(month):
    if month==1:return None
    for n in (f'models_{month}.npz',f'gates_{month}.json'):
        if sha(B11/n)!=PINS11['DDEI11/'+n]:raise ValueError('DDEI11 bank mismatch')
    with np.load(B11/f'models_{month}.npz',allow_pickle=False) as a:
        heads={(f,k,s):a[f'head_{f}_{k}_{s}'] for f in D11.FAMS[1:] for k in range(8) for s in (0,1)};teachers={(k,s):a[f'teacher_{k}_{s}'] for k in range(8) for s in (0,1)};mods={(f,k,s):tuple(a[f'model_{f}_{k}_{s}_{j}'] for j in range(2)) for f in D11.FAMS for k in range(7) for s in (0,1)}
    return heads,teachers,mods,json.loads((B11/f'gates_{month}.json').read_text())

def frozen13(month):
    if month==1:return None
    for n in (f'models_{month}.json',f'priors_{month}.npz'):
        if sha(B13/n)!=PINS11['DDEI13/'+n]:raise ValueError('DDEI13 bank mismatch')
    v=json.loads((B13/f'models_{month}.json').read_text());mods={(f,s):lgb.Booster(model_str=v['models'][f'{f}_{s}']) for f in D13.FAMS for s in (0,1)};temps={(f,s):v['temps'][f'{f}_{s}'] for f in D13.FAMS for s in (0,1)}
    with np.load(B13/f'priors_{month}.npz',allow_pickle=False) as a:return a['pri'],mods,temps

def predictions13(rows,bank):
    # Same original per-side forecast and temperature; absent side is not called.
    pri,mods,temps=bank;p={'empirical':pri[D13.ids(rows)]}
    for fam in D13.FAMS:
        out=np.empty((len(rows['y']),3),'f8')
        for s in (0,1):
            ix=np.flatnonzero(rows['side']==s)
            if len(ix):out[ix]=D13.temperature(mods[fam,s].predict(D13.features(rows,fam,ix),num_threads=2),temps[fam,s])
        p[fam]=out
    return p

def policies11(z,bank):
    heads,teachers,mods,gates=bank;pol={}
    for fam in D11.FAMS:
        v,c,_=D11.predict(z,fam,heads,teachers,mods);a,b=gates[fam];x,y=gates[fam+'_preserve']
        for name,th,overlay in [('profit',[1e6,b],True),('loss',[a,1e6],True),('combined',[a,b],True),('standalone',[0,0],False),('preserve_profit',[1e6,y],True),('preserve_loss',[x,1e6],True),('preserve_combined',[x,y],True)]:
            r=D11.action(z,v,c,th,overlay);r[~z['matched']]=-1;pol[fam,name]=r
    return pol

class DDEI111213Receiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.g=parent.g;self.month=parent.month;self.complete=parent.complete;self.traces=TraceFiles(self.month);self.b11=frozen11(self.month);self.b13=frozen13(self.month);self.lanes={}
    def connect(self):
        counts=Counter();books={}
        for key,lane in self.parent.lanes.items():
            b,s=lane['teacher_role'];base=lane['reference'];tr=self.traces.matched_trace(base['f'],base['s'],base['matched']);a=landmark_inputs(self.q,self.g,lane['direct'],tr,b==2);t=landmark_inputs(self.q,self.g,lane['teacher'],tr,b==2);r=landmark_inputs(self.q,self.g,base,tr)
            atlas={nm:atlas_lane(self.q,z) for nm,z in [('direct',a),('teacher',t),('reference',r)]};rows={nm:D13.rows(z,np.ones(len(z['f']),bool),nm=='teacher') for nm,z in [('direct',a),('teacher',t),('reference',r)]};pol=policies11(r,self.b11) if self.b11 else {};fore=predictions13(rows['reference'],self.b13) if self.b13 else {}
            self.lanes[key]=dict(teacher_role=(b,s),direct=a,teacher=t,reference=r,atlas=atlas,rows=rows,policies=pol,forecasts=fore)
            n=dict(paths=len(a['f']),landmarks=int((t['o']>0).sum()),reserve_labels=int(t['yk'].sum()),atlas_strict=int(atlas['teacher'][1][...,1].sum()),atlas_observations=int(atlas['teacher'][0][...,0].sum()),race_labels=len(rows['teacher']['y']),direct_race_labels=len(rows['direct']['y']),reference_trace_known=int((tr[:,0]>0).sum()),policy_variants=len(pol),forecast_variants=len(fore));counts.update(n,origins=1);books.setdefault(b,Counter()).update(n)
        return dict(counts,recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in books.items()},fit_called=False,authority_changed=False,complete_native_month=self.complete)
    def independent_direct(self,key,prior,trace=None):
        z=self.parent.independent_direct(key,prior);t=self.lanes[key]['direct']['trace'] if trace is None else trace
        if trace is not None:
            if prior.get('trace_domain')!='independent_earlier_entry_trace' or np.asarray(trace).shape!=(len(z['f']),19):raise ValueError('Original independent earlier trace required')
        else:t=np.zeros_like(t) # historical frozen trace not independent live feature
        return landmark_inputs(self.q,self.g,z,t,self.lanes[key]['teacher_role'][0]==2)
    def fit_arguments(self,key,history,direct=None):
        m=history['meta'];a=history['direct'] if direct is None else direct;t=history['teacher']
        if not m['complete_history'] or m['month']!=self.month-1 or ast.literal_eval(history['lane']['key'])!=key or not np.array_equal(a['identity'],t['identity']):raise ValueError('Complete identity-matched preceding native month required')
        days=np.unique(a['time']//86400000)
        if len(days)<4:raise ValueError('Original 35/35/30 chronology unavailable')
        c1=days[max(1,int(len(days)*.35))]*86400000;c2=days[max(2,int(len(days)*.70))]*86400000
        # Exclude unmatured examples at the exact original partition cuts.
        def censored(z,cut):
            keep=z['ready_ms']<cut;out=dict(z);out['o']=np.where(keep[:,None],z['o'],-1);out['k']=z['k']&keep[:,None,None];out['yk']=z['yk']&keep[:,None,None,None];return out
        a=censored(a,c2);early=(a['time']<c1-32000)&(a['ready_ms']>=c1);a['o'][early]=-1;a['k'][early]=False;a['yk'][early]=False;t=censored(t,c1)
        if not np.any(a['yk']):raise ValueError('No matured DDEI11 targets')
        return DeferredCall.bind(D11.fit,a,t,prior_role='independent-ddei11-prior-month')
    def calibration_arguments(self,key,history,prior_q,bank,cut):
        m=history['meta'];a=history['direct'];b=history['lane']['teacher_role'][0]
        if not m['complete_history'] or m['month']!=self.month-1 or ast.literal_eval(history['lane']['key'])!=key or bank['lane']!=key or bank['domain']!='independent_ddei11' or bank['fit_through_ms']>=cut:raise ValueError('Independent prior calibration required')
        q=prior_q[:m['quote_count']]
        if hashlib.sha256(memoryview(q)).hexdigest()!=m['quote_sha256']:raise ValueError('Quote identity mismatch')
        score=clone(D11.score,R=SimpleNamespace(score=clone(D6.score,grade=grade_provider(a,b==2))))
        return DeferredCall.bind(clone(D11.calibrate,score=score),q,gaps(q),a,bank['heads'],bank['teachers'],bank['models'],cut,prior_role='independent-ddei11-calibration')
    def policy_lane(self,key,bank,direct=None):
        if bank['lane']!=key or bank['domain']!='independent_ddei11' or bank['fit_through_ms']>=int(self.q['t'][0]):raise ValueError('Independent earlier bank required')
        a=self.lanes[key]['direct'] if direct is None else direct
        return policies11(a,(bank['heads'],bank['teachers'],bank['models'],bank['gates']))
    def fit13_arguments(self,history_buy,history_sell):
        # Original fit loops both sides; preserve separate side heads. Do not
        # borrow another recipient's samples to fill an absent directional lane.
        m=history_buy['meta'];n=history_sell['meta'];k1=ast.literal_eval(history_buy['lane']['key']);k2=ast.literal_eval(history_sell['lane']['key'])
        if not m['complete_history'] or not n['complete_history'] or m['month']!=self.month-1 or n['month']!=m['month'] or m['quote_sha256']!=n['quote_sha256']:raise ValueError('Complete prior-month pair required')
        if history_buy['lane']['teacher_role'][1]!=0 or history_sell['lane']['teacher_role'][1]!=1 or history_buy['lane']['teacher_role'][0]!=history_sell['lane']['teacher_role'][0]:raise ValueError('Independent matching book pair required')
        a1,a2=k1[0],k2[0]
        if k1[1]!=k2[1] or a1[::2]!=a2[::2] or a1[1]==a2[1] or (a1[2]!=-1 and a1[3]==a2[3]):raise ValueError('Only mirrored recipient/teacher pathways may form an original two-side bank')
        def combine(kind):return {f:np.concatenate([history_buy[kind][f],history_sell[kind][f]]) for f in FIELDS11}
        a=combine('direct');t=combine('teacher');days=np.unique(a['time']//86400000)
        if len(days)<3:raise ValueError('Original 65/35 split unavailable')
        cut=int(days[max(1,int(len(days)*.65))])*86400000
        for z in (a,t):
            bad=(z['time']<cut-32000)&(z['ready_ms']>=cut);z['yk'][bad]=False
        fit=D13.rows(a,a['time']<cut-32000);cal=D13.rows(a,a['time']>=cut)
        for s in (0,1):
            if len(np.unique(fit['y'][fit['side']==s]))<3 or not np.any(cal['side']==s):raise ValueError('Original three-class fit/calibration support absent')
        return DeferredCall.bind(D13.fit,a,t,prior_role='independent-ddei13-prior-month-paired-side-heads')
    def forecast_lane(self,key,bank,direct=None):
        if bank['lane']!=key or bank['domain']!='independent_ddei13' or bank['fit_through_ms']>=int(self.q['t'][0]):raise ValueError('Independent earlier race bank required')
        a=self.lanes[key]['direct'] if direct is None else direct;rows=D13.rows(a,np.ones(len(a['f']),bool));return predictions13(rows,(bank['prior'],bank['models'],bank['temperatures']))
    def interfaces(self,key):
        return dict(scan=D11.scan,targets=D11.targets,rawfeat=D11.rawfeat,basis=D11.basis,fit_fore=D11.fit_fore,forepred=D11.forepred,fit=partial(self.fit_arguments,key),calibration=partial(self.calibration_arguments,key),policy=partial(self.policy_lane,key),atlas=D12.calc,atlas_check=D12.check,race_rows=D13.rows,race_features=D13.features,race_fit=self.fit13_arguments,race_prior=D13.empirical,race_temperature=D13.temperature,race_forecast=partial(self.forecast_lane,key),independent_parent=partial(self.independent_direct,key))
    def publish(self,path):
        meta=dict(month=self.month,complete_history=self.complete,quote_count=len(self.q),quote_sha256=hashlib.sha256(memoryview(self.q)).hexdigest(),lanes=[],fit_called=False,authority_changed=False,trace_provenance='original frozen reference; not independent learned book trace');out={}
        for i,(key,lane) in enumerate(self.lanes.items()):
            meta['lanes'].append(dict(key=repr(key),teacher_role=list(lane['teacher_role'])))
            for kind in ('direct','teacher','reference'):
                for k,v in lane[kind].items():out[f'{i}_{kind}_{k}']=v
                out[f'{i}_{kind}_atlas'],out[f'{i}_{kind}_entry']=lane['atlas'][kind]
        out['meta']=np.asarray(json.dumps(meta));np.savez(path,**out);return dict(history_lanes=len(self.lanes),complete_month=self.complete)
    def fit(self,*a,**kw):raise PermissionError('Training disabled')

def load_history11(path,key):
    with np.load(path,allow_pickle=False) as a:
        m=json.loads(str(a['meta']));i=next(i for i,v in enumerate(m['lanes']) if ast.literal_eval(v['key'])==key)
        return {kind:{k:a[f'{i}_{kind}_{k}'] for k in FIELDS11} for kind in ('direct','teacher','reference')}|dict(meta=m,lane=m['lanes'][i],atlas={kind:(a[f'{i}_{kind}_atlas'],a[f'{i}_{kind}_entry']) for kind in ('direct','teacher','reference')})
