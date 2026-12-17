"""Remaining original DDEI01A–05 and DDEI14–15, additive native pretraining.
DDEI06–13 remain unchanged. Original signed economic coordinates, independent
book observations, retrospective extrema and historical reference policies are
separate. No fit, calibration selection or trading authority is exercised.
"""
from ddei11_13_competing_connection import *
from h06r_cycles123_connection import R as H06R
from types import SimpleNamespace
import pandas as pd

B0=W/'original_ddei01_03'; B4=W/'original_ddei04_05'; B14=W/'original_ddei14_15'; N=W/'ddei_family_native'
PINS_FAMILY={}
for root,manifest in ((B0,B0/'SHA256SUMS'),(B0,B0/'DDEI01B/SHA256SUMS'),(B4/'DDEI04',B4/'DDEI04/SHA256SUMS'),(B14,B14/'SHA256SUMS')):
    for h,n in (line.split(maxsplit=1) for line in manifest.read_text().splitlines() if line.strip()):
        p=root/n
        if not p.exists():
            p=root.parent/n
        if p.is_file(): PINS_FAMILY[p]=h
        else: raise FileNotFoundError(str(p))
# DDEI05 original monthly pins, preserved separately from DDEI04.
for m in range(2,10):
    for n,h in json.loads((B4/'DDEI05'/f'complete_{m}.json').read_text()).items():PINS_FAMILY[B4/'DDEI05'/n]=h
for p,h in PINS_FAMILY.items():
    if p.name.endswith(('.py','.cpp','.so')) and sha(p)!=h:raise ValueError(f'Original DDEI source changed: {p}')
H=SimpleNamespace(grade=H06R['grade']); LAT=[0,250,1000]; NA=-1000000000
L1=lib(B0/'DDEI01B/lifecycle.so',{'scan':[P,I,P,P,I,P,P,P,P,I]})
PAIR01=lib(W/'h06r4j_original_paired.so',{'scan':[P,I,P,I,P]})
D1=namespace(B0/'DDEI01B/run.py',('scan','atlas'),(),L=L1,S=7,F=22,Y=8,AGES=[1,3,5,10,15,20,25],NA=NA)
D2=namespace(B0/'DDEI02/model.py',('basis','ridge','auxfit','auxpred','features','fit','pred','decide','score'),(),a=D1,h=H,NA=NA,LAT=LAT,MODES=['economic','path','direction','ledger_trace'])
D3=namespace(B0/'DDEI03/replay.py',('predict',),(),m2=D2)
G4=lib(N/'geometry.so',{'geom':[P,I,P,P,P,I,I,P,P,P,P]})
T4=lib(W/'h06r4t_original_trace.so',{'scan':[P,I,P,I,P,P,P]})
U4=lib(N/'original99.so',{'scan99':[P,I,P,I,P]})
D4=namespace(B4/'DDEI04/research.py',('rawfeatures','geometry','features','fit','pred','labels','aux','xf','cashfit','values','decide','score'),('MODES',),G=G4,R=T4,U=U4,S=7,NA=NA,LAT=LAT,h=H)
L14=lib(N/'phase.so',{'phase':[P,I,P,P,P,I,P]})
J=namespace(B14/'DDEI14/run.py',('phase','prov','rows','feat','flatten','temp','fit','predict','action_features','action_fit','action_pred','choose','score','gates','metrics'),(),L=L14,A=D11,R=D6,FAMS=['base','phase','formation','ledger'],POL=['direct','joint','independent','ledger'],AGES=[2,4],LAT=LAT,EPS=1e-9,lgb=lgb,minimize_scalar=minimize_scalar)
L15=lib(N/'engine_fast.so',{'extract_fast':[P,I,P,P,I]+[P]*7})
K15=namespace(B14/'DDEI15/run.py',('fast',),('NAMES',),L=L15)
D5=namespace(B4/'DDEI05/widen.py',(),('POLS',))

# Original read-only DDEI01A attribution function and original DDEI05 cohort
# loop extracted verbatim; no historical reference data is supplied as a live prior.
def nested_function(path,parent,name):
    tree=ast.parse(path.read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==parent)
    return next(n for n in fn.body if isinstance(n,ast.FunctionDef) and n.name==name)
AUDIT_ADD=nested_function(B0/'audit.py','run','add')
# Extract original DDEI05 morphology atlas loop, not original sampling/fitting.
_wide_tree=ast.parse((B4/'DDEI05/widen.py').read_text());_main=next(n for n in _wide_tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
_pop=next(n for n in _main.body if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple) and [x.id for x in n.target.elts]==['ci','z'])
_atlas_loop=next(n for n in _pop.body if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='age')
ATLAS5=compile(ast.Module(body=[_atlas_loop],type_ignores=[]),str(B4/'DDEI05/widen.py'),'exec')

class TraceRoot:
    def __init__(self,t):self.t=t
    def __truediv__(self,key):return {'H06R4P':self.t.p,'H06R4T':self.t.t}[key]

class OriginalTrace:
    def __init__(self,month):
        self.month=month;self.t=TraceFiles(month);self.f=self.t.f;self.s=self.t.s
        self.trace=namespace(W/'original_h06r_cycle4u_4x/H06R4U/run.py',('trace',),(),B=TraceRoot(self.t)).trace
        with np.load(self.t.files[f'H06R4P/trace_{month}.npz'],allow_pickle=False) as z:
            self.a={k:z[k] for k in ('f','side','fallback','parent','margin') if k in z}
        with np.load(self.t.files[f'H06R4T/trace_{month}.npz'],allow_pickle=False) as z:
            self.b={k:z[k] for k in ('f','side','base','formation','score') if k in z}
        self.fallback=self.t.fallback
        if self.fallback:
            assert np.array_equal(self.b['f'],self.f) and np.array_equal(self.b['side'],self.s)
            self.parent=self.b['base'];self.margin=self.b['score'][:,3]*(2*self.s-1);self.formation=self.b['formation']
        else:
            self.parent=self.a['parent'];j=np.arange(len(self.f));self.margin=self.a['margin'][j,self.s]-self.a['margin'][j,1-self.s];self.formation=None
        self.rank=np.full(len(self.f),-1,'i1')
        for side in (0,1):
            k=np.flatnonzero((self.s==side)&np.isfinite(self.margin));k=k[np.argsort(self.margin[k],kind='stable')]
            for j,ii in enumerate(np.array_split(k,4),1):self.rank[ii]=j
        # The audit used 4C, not later 4X control.
        path=W/'original_h06r_cycle4c'/f'decisions_{month}.npz';assert sha(path)==DEP['working_decisions'][f'H06R4C/decisions_{month}.npz']
        with np.load(path,allow_pickle=False) as z:self.audit_r=z['R99 broad'].astype('i4')
    def match(self,f,s):
        ix=np.searchsorted(self.f,f);ok=ix<len(self.f);j=np.flatnonzero(ok);ok[j]&=(self.f[ix[j]]==f[j])&(self.s[ix[j]]==s[j]);return ix,ok
    def get(self,f,s):
        ix,ok=self.match(f,s);out=np.zeros((len(f),12),'f4');j=np.flatnonzero(ok)
        if len(j):out[j]=self.trace(self.month,'R99 broad',ix[j],f[j],s[j])
        return out,ix,ok
    def audit(self,q,g,z,reference=False):
        f,s,r=z['f'],z['s'],z['r'];n=len(f);i=np.arange(n);ix,matched=self.match(f,s)
        p=np.empty((n,5),'i4')
        for j,e in enumerate(z['end']):PAIR01.scan(ptr(q[:e]),int(e),ptr(f[j:j+1]),1,ptr(p[j:j+1]))
        np.testing.assert_array_equal(p,z.get('signed_p',z['p']))
        # Independent native observations use their actual/retrospective comparator.
        # Historical original attribution uses exactly the 4C request only.
        if reference:
            r=np.full(n,-1,'i4');r[matched]=self.audit_r[ix[matched]]
        cash=[];known=[]
        for j,e in enumerate(z['end']):
            v,k,_=H.grade(q[:e],g[:e],f[j:j+1],s[j:j+1],r[j:j+1]);cash.append(v[0]);known.append(k[0])
        cash=np.asarray(cash);known=np.asarray(known);common=(p[:,0]>0)&known;sel=p[i,1+s];opp=p[i,2-s];equal=sel==opp;superior=sel>=opp;age=q['t'][np.maximum(p[i,3+s],0)]-q['t'][f]
        # Retrospective cash is not account cash; original attribution retained.
        rows=[];env=dict(np=np,m=self.month,common=common,rows=rows,equal=equal,superior=superior,sel=sel,opp=opp,cash=cash,age=age)
        exec(compile(ast.Module(body=[AUDIT_ADD],type_ignores=[]),str(B0/'audit.py'),'exec'),env);add=env['add'];add('native_coverage','all',np.ones(n,bool));add('authority','R61_fallback' if self.fallback else 'R99_unified',matched)
        j=np.flatnonzero(matched);base=np.full(n,-2,'i1');base[j]=self.parent[ix[j]];rank=np.full(n,-1,'i1');rank[j]=self.rank[ix[j]]
        if self.fallback:
            add('fallback_parent','retained',matched&(base==s));add('fallback_parent','switched',matched&(base!=s));form=np.full(n,-1,'i1');form[j]=self.formation[ix[j]]
            for k,name in enumerate(['native','extreme','recovery','both']):add('fallback_formation',name,matched&(form==k))
        else:
            add('unified_parent','retained',matched&(base==s));add('unified_parent','switched',matched&(base>=0)&(base!=s));add('unified_parent','added',matched&(base<0))
        for side in (0,1):
            for k in range(1,5):add('R61_dual_advisor' if self.fallback else 'R99_margin_advantage',f'Q{k}',matched&(s==side)&(rank==k))
        return rows

def early_one(q,g,z,j):
    f=z['f'][j:j+1];s=z['s'][j:j+1];r=z['r'][j:j+1];end=int(z['end'][j]);qq=q[:end];gg=g[:end];x,o,y,p=D1.scan(qq,f,s)
    eligible=(o>0)&((r[:,None]<=0)|(o<r[:,None]));role=(x[:,:,0]>0).astype('i1');group=s[:,None]*2+role
    dt=qq['t'][np.clip(f[:,None]+o,0,end-1)];later=np.maximum(f[:,None]+o+1,np.searchsorted(qq['t'],np.minimum(dt+3000,qq['t'][f][:,None]+28000)))-f[:,None];later=np.where((o>0)&(later>o)&(f[:,None]+later<end),later,-1).astype('i4');req=np.stack([o,later],axis=2)
    v=np.zeros((1,7,2,3),'i4');k=np.zeros_like(v,bool);base=[];bk=[]
    for l,lat in enumerate(LAT):
        b,b0,_=H.grade(qq,gg,f,s,r,lat);base.append(b);bk.append(b0)
        for u in range(7):
            for a in range(2):v[:,u,a,l],k[:,u,a,l],_=H.grade(qq,gg,f,s,req[:,u,a],lat)
    # Original signed labels are preserved; destructive-path evidence is the
    # independently observed trough, adverse-first, and native Loss endpoint,
    # not a synthetic opposite Actual trade or sign-inverted profit forecast.
    return dict(f=f,s=s,r=r,x=x,o=o,y=y,p=p,eligible=eligible,role=role,group=group,req=req,v=v,k=k,base=np.stack(base,1),bk=np.stack(bk,1),day=qq['t'][f]//86400000,rel=np.sign(p[np.arange(1),1+s]-p[np.arange(1),2-s]),end=z['end'][j:j+1],identity=z['identity'][j:j+1],ready_ms=z['ready_ms'][j:j+1],matched=z['matched'][j:j+1])

def build_early(q,g,z,tr,trace_matched,cache):
    parts=[]
    for j in range(len(z['f'])):
        key=(tuple(z['identity'][j]),int(z['r'][j]),int(z['end'][j]),bool(z['matched'][j]),int(z['ready_ms'][j]))
        if key not in cache:cache[key]=early_one(q,g,z,j)
        parts.append(cache[key])
    out={k:np.concatenate([a[k] for a in parts]) for k in parts[0]};out['trace12']=tr;out['trace_matched']=trace_matched.copy();out['trace']=np.repeat(tr[:,None,:],7,axis=1);out['ix']=np.arange(len(parts),dtype='i4');return out

def objective_early(q,z,book):
    if book!=2:return z
    a=dict(z)
    for k in ('v','base','y','p','rel'):a['signed_'+k]=z[k]
    a['v']=-z['v'];a['base']=-z['base'];a['y']=z['y'].copy();a['p']=z['p'].copy();a['rel']=z['rel'].copy()
    for i,(f,end,side) in enumerate(zip(z['f'],z['end'],z['s'])):
        f=int(f);end=int(end);side=int(side)
        if not z['p'][i,0]:continue
        e=int(np.searchsorted(q['t'][:end],q['t'][f]+30000,side='right'))
        buy=q['b'][f+2:e]-q['a'][f]-2;sell=q['b'][f]-q['a'][f+2:e]-2
        a['p'][i,1:3]=[-buy.min(),-sell.min()];a['p'][i,3:5]=[f+2+buy.argmin(),f+2+sell.argmin()]
        a['rel'][i]=np.sign(a['p'][i,1+side]-a['p'][i,2-side])
        for k,o in enumerate(z['o'][i]):
            if z['y'][i,k,0]==NA:continue
            j=f+int(o);own=q['b'][j+1:e]-q['a'][f]-2 if side==0 else q['b'][f]-q['a'][j+1:e]-2
            fb=q['b'][j+3:e]-q['a'][j+1]-2;fs=q['b'][j+1]-q['a'][j+3:e]-2
            y=z['y'][i,k];a['y'][i,k]=[-y[1],-y[0],-fb.min(),-fs.min(),-y[4],-y[5],q['t'][j+1+own.argmin()]-q['t'][f],-y[7]]
    return a

def signed_early(z):
    return {**z,**{k:z['signed_'+k] for k in ('v','base','y','p','rel') if 'signed_'+k in z}}

def loss_labels4(z,i,j):
    # Invoke exact source label arithmetic with the independently observed
    # loss-oriented mark. The feature scanner remains signed and unchanged.
    x=z['x'].copy();x[...,0]*=-1
    return D4.labels(dict(z,x=x),i,j)

AUX4_LOSS=clone(D4.aux,labels=loss_labels4)

def attach_geometry(q,z,raw_at,raw_x,raw_g):
    a=dict(z);f,s,o=z['f'],z['s'],z['o'];ok=(o>0)&((z['r'][:,None]<=0)|(o<z['r'][:,None]))&(f[:,None]+o<z['end'][:,None]-1);o=np.where(ok,o,-1).astype('i4');a['o']=o;a['eligible']=ok
    a.update(zip(('quant','fb','eq','em'),D4.geometry(q,f,s,o)));at=np.where(ok,f[:,None]+o,f[:,None]-1);a['orig']=raw_x[np.searchsorted(raw_at,at)];a['entry']=raw_x[np.searchsorted(raw_at,f-1)];a['formation']=raw_g[np.searchsorted(raw_at,at)];a['entryform']=raw_g[np.searchsorted(raw_at,f-1)];a['trace']=z['trace12'];return a

def widen_atlas(z,month,config):
    i,j=np.where((z['o']>0)&(z['y'][:,:,0]!=NA)&(z['p'][:,0,None]>0));atlas=[];env=dict(np=np,z=z,m=month,c=config,S=7,s=z['s'],i=i,j=j,atlas=atlas,p=SimpleNamespace(a=D1));exec(ATLAS5,env);return atlas

def pin_month(root,m,*names):
    pins=json.loads((root/f'complete_{m}.json').read_text());out=[]
    for n in names:
        path=root/n
        if sha(path)!=pins[n]:raise ValueError(f'Frozen model pin mismatch: {path}')
        out.append(json.loads(path.read_text()) if n.endswith('.json') else dict(np.load(path,allow_pickle=False)))
    return out

def early_banks(month):
    if month==1:return None,None
    m,g=pin_month(B0/'DDEI02',month,f'model_{month}.npz',f'gates_{month}.json');b2=({mode:{(g0,k):(m[f'{mode}_{g0}_{k}_cash'],m[f'{mode}_{g0}_{k}_known']) for g0 in range(4) for k in range(2)} for mode in D2.MODES},g,{g0:m[f'actual_{g0}'] for g0 in range(4)},{g0:m[f'teacher_{g0}'] for g0 in range(4)})
    m,g=pin_month(B4/'DDEI04',month,f'model_{month}.npz',f'gates_{month}.json');b4=({mode:{(g0,k):tuple(tuple(m[f'{mode}_{g0}_{k}_{a}_{j}'] for j in range(3)) for a in range(2)) for g0 in range(4) for k in range(2)} for mode in D4.MODES},g,{g0:tuple(m[f'teacher_{g0}_{j}'] for j in range(3)) for g0 in range(4)},{mode:{g0:tuple(m[f'{mode}_aux_{g0}_{j}'] for j in range(3)) for g0 in range(4)} for mode in D4.MODES})
    return b2,b4

def early_policies(z,z4,b2,b4,reference=True):
    out2={};out4={};fore={}
    if b2 is not None:
        out2=D3.predict(z,*b2)
    else:out2={mode+'_'+role:z['r'].copy() for mode in D2.MODES for role in ('profit','loss','combined')}
    if b4 is not None:
        models,gates,teacher,aux=b4
        for mode in D4.MODES:
            v=D4.values(z4,mode,models[mode],teacher)
            for variant in (0,1):
                for role,nm in [(-1,'combined'),(0,'loss'),(1,'profit')]:out4[f'{mode}_{variant}_{nm}']=D4.decide(z4,v,gates[mode][variant],variant,role)
            i,j=np.where((z4['o']>0)&(z4['y'][:,:,0]!=NA)&(z4['p'][:,0,None]>0));p=np.empty((len(i),6),'f4')
            for g0 in range(4):
                k=z4['group'][i,j]==g0
                if k.any():p[k]=D4.pred(D4.features(z4,i[k],j[k],mode),aux[mode][g0])
            p[:,:4]=np.clip(p[:,:4],0,1);fore[mode]=p
    else:out4={f'{mode}_{variant}_{role}':z4['r'].copy() for mode in D4.MODES for variant in (0,1) for role in ('profit','loss','combined')}
    if reference:
        for a in (*out2.values(),*out4.values()):a[~z['matched']]=-1
    return out2,out4,fore

def frozen14(month):
    if month==1:return None
    b=B14/'DDEI14';m,a=pin_month(b,month,f'models_{month}.json',f'action_{month}.npz');models={f:lgb.Booster(model_str=m['models'][f]) for f in J.FAMS};co={(f,r,s):tuple(a[f'{f}_{r}_{s}_{j}'] for j in range(2)) for f in J.POL for r in (0,1) for s in (0,1)};return models,m['temperatures'],co,{ast.literal_eval(k):v for k,v in m['gates'].items()}

def signed_landmark(z):
    return {**z,'v':z['signed_v'],'y':z['signed_y'],'base':z['signed_base']}

def fast15(q,z,book=0):
    rows=[]
    for j,e in enumerate(z['end']):rows.append(K15.fast(q[:e],z['f'][j:j+1],z['s'][j:j+1]))
    out=dict(z);out.update(zip(('x','o','v','k','y','yk','rel'),[np.concatenate([a[k] for a in rows]) for k in range(7)]))
    if book==2:
        out['signed_v']=out['v'].copy();out['signed_y']=out['y'].copy();out['v']=-out['v'];out['y']=out['y'].copy();out['y'][...,:2]=out['signed_y'][...,[1,0]];out['y'][...,2:10]=-out['signed_y'][...,2:10];out['rel']=z['rel'].copy()
    return out

def policies14(z,rows,bank,reference=True):
    out={};p={}
    if bank is not None and len(rows['i']):
        mods,T,co,gt=bank;p=J.predict(rows,mods,T);v=J.action_pred(rows,p,co)
        for name,vs in v.items():
            for pr in (0,1):
                for role in ('profit','loss','combined'):
                    h=gt[name,pr].copy()
                    if role=='profit':h[0]=1e9
                    if role=='loss':h[1]=1e9
                    out[f'{name}_{pr}_{role}']=J.choose(z,rows,vs,h)
    else:out={f'{name}_{pr}_{role}':z['r'].copy() for name in J.POL for pr in (0,1) for role in ('profit','loss','combined')}
    if reference:
        for a in out.values():a[~z['matched']]=-1
    return p,out

def policies15(q,z,bank,reference=True):
    # Exact original DDEI15 selected profit-role equations and thresholds.
    a=J.rows(q,z);out={name:z['r'].copy() for name in K15.NAMES}
    if bank is not None and len(a['i']):
        mods,T,co,gt=bank;active=[n for n in K15.NAMES if gt[n.split('_')[0],int(n.split('_')[1])][1]<1e8];p={}
        if any(n.startswith('ledger') for n in active):p['ledger']=np.stack([J.temp(mods['ledger'].predict(J.feat(a,'ledger',l),num_threads=2),T['ledger']) for l in (0,1)],1)
        for name in active:
            fam,pr,_=name.split('_');X=J.action_features(a,p,fam);val=np.full(len(X),-1e9);cov=np.zeros(len(X))
            for side in (0,1):
                k=(a['role']==1)&(a['side']==side);b,cc=co[fam,1,side];d=X[k]@b;val[k]=d[:,:3].min(1)+.5*np.minimum(0,d[:,3:].min(1));cov[k]=(X[k]@cc).ravel()
            val=np.where((cov>=.90)&a['pre'],val,-1e9);out[name]=J.choose(z,a,val,[1e9,gt[fam,int(pr)][1]])
    if reference:
        for v in out.values():v[~z['matched']]=-1
    return out

def endpoint_grade(z,book):
    ends={(int(f),int(s)):int(e) for f,s,e in zip(z['f'],z['s'],z['end'])}
    if len(ends)!=len(z['f']):raise ValueError('Duplicate original path identity')
    def grade(q,g,f,s,r,lat=0):
        values=[];known=[];exits=[]
        for i,(ff,ss) in enumerate(zip(f,s)):
            end=ends[int(ff),int(ss)];v,k,e=H.grade(q[:end],g[:end],f[i:i+1],s[i:i+1],r[i:i+1],lat)
            values.append((-v if book==2 else v)[0]);known.append(k[0]);exits.append(e[0])
        return np.asarray(values,'i8'),np.asarray(known,bool),np.asarray(exits,'i4')
    return grade

def calibrate2(q,g,z,values,cut,book):
    score=clone(D2.score,h=SimpleNamespace(grade=endpoint_grade(z,book)));gates={};rows=[];valid=(z['day']>=cut//86400000)
    for mode,v in values.items():
        gates[mode]={}
        for role in (0,1):
            best=0;th=None
            for t in [0,10,25,50,100]:
                rr=D2.decide(z,v,t,role);ss=[score(q,g,z,rr,valid,l) for l in LAT];gain=min(x['delta'] for x in ss);rows.append(dict(mode=mode,role=role,threshold=t,changes=ss[0]['changes'],min_delta=gain,lost=max(x['lost'] for x in ss)))
                if ss[0]['changes']>=20 and max(x['lost'] for x in ss)==0 and gain>best:best=gain;th=t
            gates[mode][str(role)]=th
    return gates,rows

def calibrate4(q,g,z,values,cut,book):
    score=clone(D4.score,h=SimpleNamespace(grade=endpoint_grade(z,book)));gates={};rows=[];valid=z['day']>=cut//86400000
    for mode,v in values.items():
        gates[mode]=[]
        for variant in (0,1):
            ts=[]
            for role in (0,1):
                best=0;tbest=1e10
                for t in [0,10,25,50,100]:
                    rr=D4.decide(z,v,[t,t],variant,role);ss=[score(q,g,z,rr,valid,l) for l in LAT];gain=min(x['delta'] for x in ss);rows.append(dict(mode=mode,variant=variant,role=role,threshold=t,changes=ss[0]['changes'],min_delta=gain,lost=max(x['lost'] for x in ss)))
                    if ss[0]['changes']>=20 and max(x['lost'] for x in ss)==0 and gain>best:best=gain;tbest=t
                ts.append(tbest)
            gates[mode].append(ts)
    return gates,rows

class DDEIFamilyReceiver:
    def __init__(self,parent,late):
        self.parent=parent;self.late=late;self.q=parent.q;self.g=parent.g;self.month=parent.month;self.complete=parent.complete;self.trace=OriginalTrace(self.month);self.b2,self.b4=early_banks(self.month);self.b14=frozen14(self.month);self.lanes={}
    def connect(self):
        cache={};early={};allat=[];stat=Counter();by={}
        # Original feature preparation uses a union of sorted observed quote anchors.
        for key,lane in self.parent.lanes.items():
            tr,_,tm=self.trace.get(lane['reference']['f'],lane['reference']['s']);early[key]={kind:build_early(self.q,self.g,lane[kind],tr,tm,cache) for kind in ('direct','teacher','reference')}
            for a in early[key].values():
                f,o=a['f'],a['o'];ok=(o>0)&((a['r'][:,None]<=0)|(o<a['r'][:,None]))&(f[:,None]+o<a['end'][:,None]-1);allat.extend([f-1,np.where(ok,f[:,None]+o,f[:,None]-1).ravel()])
        raw_at=np.unique(np.concatenate(allat));raw_x,raw_g=D4.rawfeatures(self.q,raw_at)
        for key,stages in early.items():
            b,s=self.parent.lanes[key]['teacher_role'];stages={k:objective_early(self.q,z,b if k!='reference' else 0) for k,z in stages.items()};early4={k:attach_geometry(self.q,z,raw_at,raw_x,raw_g) for k,z in stages.items()};a2,a4,fore4=early_policies(stages['reference'],early4['reference'],self.b2,self.b4)
            late={k:signed_landmark(self.late.lanes[key][k]) if k=='reference' else dict(self.late.lanes[key][k]) for k in stages}
            if b==2:
                for k in ('direct','teacher'):
                    late[k]['rel']=np.where(stages[k]['p'][:,0]>0,stages[k]['rel'],9).astype('i1')
            rows={k:J.rows(self.q,z,k=='teacher') for k,z in late.items()};p14,pol14=policies14(late['reference'],rows['reference'],self.b14);fast={k:fast15(self.q,z,b if k!='reference' else 0) for k,z in late.items()};pol15=policies15(self.q,fast['reference'],self.b14)
            audits={k:self.trace.audit(self.q,self.g,z,k=='reference') for k,z in stages.items()};atlases={k:D1.atlas(self.q,z['f'],z['s'],z['r'],None,k,self.month,(z['x'],z['o'],signed_early(z)['y'],signed_early(z)['p'])) for k,z in stages.items()};widen={k:widen_atlas(signed_early(z),self.month,k) for k,z in early4.items()}
            self.lanes[key]=dict(teacher_role=(b,s),early=stages,geometry=early4,joint=late,joint_rows=rows,fast=fast,audit01=audits,atlas01=atlases,atlas05=widen,reference2=a2,reference4=a4,reference5={nm:a4[nm] for nm in D5.POLS},forecast4=fore4,forecast14=p14,reference14=pol14,reference15=pol15)
            a=stages['teacher'];n=dict(paths=len(a['f']),lifecycle_landmarks=int((a['o']>0).sum()),strict_lifecycle_labels=int((a['y'][...,0]!=NA).sum()),economic_labels=int(a['k'].sum()),geometry_landmarks=int((early4['teacher']['o']>0).sum()),joint_rows=len(rows['teacher']['i']),joint_labels=int(rows['teacher']['valid'].sum()),fast_landmarks=int((fast['teacher']['o'][:,J.AGES]>0).sum()),reference_matched=int(stages['reference']['trace_matched'].sum()),policy_interfaces=len(a2)+len(a4)+len(D5.POLS)+len(pol14)+len(pol15));stat.update(n,origins=1);by.setdefault(b,Counter()).update(n)
        return dict(stat,recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in by.items()},source_coordinates=360,formation_group_coordinates=1,fit_called=False,authority_changed=False,complete_native_month=self.complete)
    def interfaces(self,key):
        # Named exact source functions; fitting is only returned as a deferred
        # binding by the chronological methods below, never invoked in connect.
        return dict(lifecycle=D1.scan,atlas=D1.atlas,audit=self.trace.audit,geometry=D4.geometry,rawfeatures=D4.rawfeatures,features2=D2.features,auxfit2=D2.auxfit,cashfit2=D2.fit,predict2=D2.pred,decide2=D2.decide,score2=D2.score,replay3=D3.predict,features4=D4.features,labels4=D4.labels,auxfit4=D4.aux,cashfit4=D4.cashfit,predict4=D4.values,decide4=D4.decide,score4=D4.score,widen5=widen_atlas,joint_rows=J.rows,joint_phase=J.phase,joint_fit=J.fit,joint_predict=J.predict,joint_action_fit=J.action_fit,joint_action_pred=J.action_pred,joint_calibrate=J.gates,joint_metrics=J.metrics,fast15=K15.fast,policy15=policies15,independent_parent=partial(self.independent_direct,key),policy_lane=partial(self.policy_lane,key),calibration_arguments=partial(self.calibration_arguments,key),prior_fold=partial(self.prior_fold,key),fit_arguments=partial(self.fit_arguments,key))
    def independent_direct(self,key,prior):
        # Earlier independent request vector must carry the same identity and
        # original trace dimensions. No historical-bank substitution.
        if prior.get('trace_domain')!='independent_earlier_entry_trace':raise ValueError('Independent prior trace required')
        a=self.parent.independent_direct(key,prior);tr12=np.asarray(prior['trace12'],'f4');tr19=np.asarray(prior['trace19'],'f4');n=len(a['f']);b=self.lanes[key]['teacher_role'][0]
        if tr12.shape!=(n,12) or tr19.shape!=(n,19):raise ValueError('Original trace dimensions required')
        e=objective_early(self.q,build_early(self.q,self.g,a,tr12,a['matched'],{}),b);f,o=e['f'],e['o'];ok=(o>0)&((e['r'][:,None]<=0)|(o<e['r'][:,None]))&(f[:,None]+o<e['end'][:,None]-1);at=np.unique(np.r_[f-1,np.where(ok,f[:,None]+o,f[:,None]-1).ravel()]);xx,gg=D4.rawfeatures(self.q,at);geometry=attach_geometry(self.q,e,at,xx,gg);j=landmark_inputs(self.q,self.g,a,tr19,b==2)
        if b==2:j['rel']=np.where(e['p'][:,0]>0,e['rel'],9).astype('i1')
        return dict(early=e,geometry=geometry,joint=j,fast=fast15(self.q,j,b),lane=key,domain='independent_ddei_parent')
    def policy_lane(self,key,bank,prior):
        if bank.get('lane')!=key or bank.get('domain')!='independent_ddei_family' or bank.get('fit_through_ms',int(self.q['t'][0]))>=int(self.q['t'][0]):raise ValueError('Independent earlier book/side bank required')
        z=self.independent_direct(key,prior);a2,a4,_=early_policies(z['early'],z['geometry'],bank['bank2'],bank['bank4'],False);p14,r14=policies14(z['joint'],J.rows(self.q,z['joint']),bank['bank14'],False);r15=policies15(self.q,z['fast'],bank['bank14'],False)
        return dict(ddei02=a2,ddei03=a2,ddei04=a4,ddei05={n:a4[n] for n in D5.POLS},ddei14=r14,ddei15=r15,forecasts14=p14,research_only=True,authority_changed=False)
    def calibration_arguments(self,key,history,stage,prior_q,bank):
        a,t,c1,c2=self.prior_fold(key,history,stage)
        if bank.get('lane')!=key or bank.get('domain')!='independent_ddei_family' or bank.get('fit_through_ms',c2)>=c2:raise ValueError('Independent earlier fit required')
        q=prior_q[:history['meta']['quote_count']]
        if hashlib.sha256(memoryview(q)).hexdigest()!=history['meta']['quote_sha256']:raise ValueError('Previous quote identity mismatch')
        if bank.get('direct_domain')!='independent_ddei_parent':raise ValueError('Independent native request history required')
        a=bank['direct'];b=history['lane']['teacher_role'][0]
        if not np.array_equal(a['identity'],t['identity']):raise ValueError('Independent native identity mismatch')
        if stage in (2,4):return DeferredCall.bind(calibrate2 if stage==2 else calibrate4,q,gaps(q),a,bank['values'],c2,b)
        if stage!=14:raise ValueError('Unknown calibration stage')
        grade=endpoint_grade(a,b);sc=clone(D6.score,grade=lambda q,g,f,s,r,lat:grade(q,g,f,s,r,lat)[:2]);score=clone(J.score,R=SimpleNamespace(score=sc));return DeferredCall.bind(clone(J.gates,score=score),q,gaps(q),a,J.rows(q,a),bank['values'],c2)
    def prior_fold(self,key,history,stage):
        meta=history['meta'];lane=history['lane']
        if not meta['complete_history'] or meta['month']!=self.month-1 or ast.literal_eval(lane['key'])!=key:raise ValueError('Complete preceding native lane required')
        a=history['early' if stage==2 else 'geometry' if stage==4 else 'joint']['direct'];t=history['early' if stage==2 else 'geometry' if stage==4 else 'joint']['teacher']
        if not np.array_equal(a['identity'],t['identity']):raise ValueError('Independent paired lane identity mismatch')
        time=a['day']*86400000 if stage in (2,4) else a['time'];days=np.unique(time//86400000)
        if len(days)<4:raise ValueError('Original chronological partitions unavailable')
        c1=int(days[max(1,int(len(days)*(.35 if stage in (2,4) else .50)))])*86400000;c2=int(days[max(2,int(len(days)*(.65 if stage in (2,4) else .75)))])*86400000
        return a,t,c1,c2
    def fit_arguments(self,key,history,stage,prior_q=None,earlier=None):
        a,t,c1,c2=self.prior_fold(key,history,stage)
        if earlier is None or earlier.get('direct_domain')!='independent_ddei_parent':raise ValueError('Independent native prior request history required')
        a=earlier['direct']
        if not np.array_equal(a['identity'],t['identity']):raise ValueError('Independent native request identity mismatch')
        if prior_q is None:raise ValueError('Pinned original previous quote prefix required')
        q=prior_q[:history['meta']['quote_count']]
        if hashlib.sha256(memoryview(q)).hexdigest()!=history['meta']['quote_sha256']:raise ValueError('Previous quote identity mismatch')
        if stage in (2,4):
            # Frozen historical trace is not an independent native forecast. The
            # appropriate earlier book forecast/trace must be supplied before fitting.
            if earlier is None or earlier.get('lane')!=key or earlier.get('domain')!='independent_ddei_earlier' or earlier.get('fit_through_ms',c1)>=c1:raise ValueError('Independent earlier book/side trace and auxiliary prior required')
            for name,z in [('direct',a),('teacher',t)]:
                tr=np.asarray(earlier[name+'_trace']);expected=(len(z['f']),12)
                if tr.shape!=expected:raise ValueError('Original independent trace width mismatch')
                z=dict(z,trace=np.repeat(tr[:,None,:],7,axis=1) if stage==2 else tr)
                if name=='direct':a=z
                else:t=z
            first=(q['t'][a['f']]<c1-32000)&(a['ready_ms']<c1);teacher=(q['t'][t['f']]<c1-32000)&(t['ready_ms']<c1);second=(q['t'][a['f']]>=c1)&(q['t'][a['f']]<c2-32000)&(a['ready_ms']<c2)
            if stage==2:return dict(actual=DeferredCall.bind(D2.auxfit,a,first),teacher=DeferredCall.bind(D2.auxfit,t,teacher),policies={m:DeferredCall.bind(D2.fit,a,second,m,earlier['actual'],earlier['teacher']) for m in D2.MODES})
            aux=AUX4_LOSS if history['lane']['teacher_role'][0]==2 else D4.aux
            return dict(teacher=DeferredCall.bind(aux,t,teacher,'fib'),aux={m:DeferredCall.bind(aux,a,first,m) for m in D4.MODES},policies={m:DeferredCall.bind(D4.cashfit,a,second,m,earlier['teacher']) for m in D4.MODES})
        if stage!=14:raise ValueError('Unknown DDEI family stage')
        if earlier is None or earlier.get('lane')!=key or earlier.get('domain')!='independent_ddei_earlier' or earlier.get('fit_through_ms',c1)>=c1:raise ValueError('Independent earlier joint-direction trace required')
        for name,z in [('direct',a),('teacher',t)]:
            tr=np.asarray(earlier[name+'_trace']);
            if tr.shape!=(len(z['f']),19):raise ValueError('Original independent 19-coordinate trace required')
            z=dict(z,trace=tr,yk=z['yk'].copy());z['yk'][(z['time']<c1)&(z['ready_ms']>=c1)]=False;z['yk'][(z['time']<c2)&(z['ready_ms']>=c2)]=False
            if name=='direct':a=z
            else:t=z
        ar=J.rows(q,a);tr=J.rows(q,t,True)
        return dict(forecast=DeferredCall.bind(J.fit,ar,tr,c1,c2),action=DeferredCall.bind(J.action_fit,ar,earlier['out_of_fit_forecasts'],c1,c2),calibration=self.calibration_arguments(key,history,14,prior_q,dict(earlier,domain='independent_ddei_family',values=earlier['calibration_values'])))
    def publish(self,path):
        meta=dict(month=self.month,complete_history=self.complete,quote_count=len(self.q),quote_sha256=hashlib.sha256(memoryview(self.q)).hexdigest(),lanes=[],fit_called=False,authority_changed=False,reference_policy_domain='frozen historical reference only');out={}
        for i,(key,lane) in enumerate(self.lanes.items()):
            meta['lanes'].append(dict(key=repr(key),teacher_role=list(lane['teacher_role'])))
            for family in ('early','geometry','joint','fast'):
                for kind,z in lane[family].items():
                    for k,v in z.items():out[f'{i}_{family}_{kind}_{k}']=v
            for family in ('reference2','reference4','reference5','reference14','reference15','forecast4','forecast14'):
                for k,v in lane[family].items():out[f'{i}_{family}_{k}']=v
            for family in ('audit01','atlas01','atlas05'):
                out[f'{i}_{family}']=np.asarray(json.dumps(lane[family]))
        out['meta']=np.asarray(json.dumps(meta));np.savez(path,**out);return dict(history_lanes=len(self.lanes),complete_month=self.complete)
    def fit(self,*a,**kw):raise PermissionError('Training disabled')

def load_family_history(path,key):
    with np.load(path,allow_pickle=False) as a:
        m=json.loads(str(a['meta']));i=next(i for i,v in enumerate(m['lanes']) if ast.literal_eval(v['key'])==key);out=dict(meta=m,lane=m['lanes'][i]);
        for f in ('early','geometry','joint','fast'):
            out[f]={}
            for kind in ('direct','teacher','reference'):
                pre=f'{i}_{f}_{kind}_';out[f][kind]={k[len(pre):]:a[k] for k in a.files if k.startswith(pre)}
        for f in ('reference2','reference4','reference5','reference14','reference15','forecast4','forecast14'):
            pre=f'{i}_{f}_';out[f]={k[len(pre):]:a[k] for k in a.files if k.startswith(pre)}
        for f in ('audit01','atlas01','atlas05'):out[f]=json.loads(str(a[f'{i}_{f}']))
        return out
