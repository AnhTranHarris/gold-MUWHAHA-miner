"""LN27 original clock/context and LN28 competing-risk learning receivers.
Original reference targets and sparse native book evidence are separate domains.
Never fit or modify frozen models. Complete fit sampling requires a full source
candidate population and genuine leg metadata. Unknown native negatives remain unknown.
"""
from pathlib import Path
from types import SimpleNamespace
import numpy as np,pandas as pd,zipfile,hashlib
from ln26_29_connection import W,D,func,js,model
from ln17_25_connection import LN1725Receiver
DAY=86400000
HEAD27=('direct','arrival','direction','role','parent_reliability','context_joint','context_novel','context_parent')
HEAD28=('correct','novel','wait','first','subsequent','imminent')

def source_functions():
    cal=func('LN27','fit.py','cal',dict(DAY=DAY))
    return (func('LN27','fit.py','nearest',jit=True),func('LN27','fit.py','match',jit=True),func('LN27','fit.py','fitmask',dict(DAY=DAY,cal=cal)))

def source_reference(archive,month):
    """Original LN27 fit.target columns and original leg; archived outcome-conditioned reference, never actual book."""
    archive=Path(archive)
    expected={1:'4681779bd3be25256c7331090ab366cae56e444e693defbe3cd7655b070f665b'} if month==1 else {month:'335717b740c1ab8684f7d4f73e638f4cd5ca8485587e7107336ec9d462683837'}
    h=hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()
    if h!=expected[month]:raise ValueError('original reference archive hash mismatch')
    with zipfile.ZipFile(archive) as z:
        name=next(n for n in z.namelist() if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (month==1 or f'2026-{month:02}/' in n))
        d=pd.read_csv(z.open(name)).sort_values(['entry_time_msc','entry_quote_ordinal','original_row'])
    # This is the original target identity/entry/exit/side layout. Only these
    # source fields are used by LN27/LN28; native quote ordinal is not substituted.
    d['side']=d.side.map({'BUY':1,'SELL':-1});ref=d[['original_row','entry_quote_ordinal','entry_time_msc','exit_time_msc','side']].to_numpy('i8')
    return ref,d.leg.to_numpy('i4'),h

def nearest_labels(fill,ref,leg):
    nearest,_,_=source_functions()
    if not len(ref):return np.zeros(len(fill),'i1'),np.zeros(len(fill),'i1'),np.full(len(fill),-1,'i4')
    # Without genuine role metadata use sentinel only to locate references;
    # role is explicitly unknown and never emitted as a training label.
    y,role,ix=nearest(fill,ref,np.zeros(len(ref),'i4') if leg is None else leg)
    if leg is None:role[:]=-1
    return y,role,ix

def side_hit(f,ref,side):
    rr=np.flatnonzero(ref[:,4]==side)
    if not len(rr):return np.zeros(len(f),bool),np.full(len(f),-1,'i8')
    t=ref[rr,2];j=np.searchsorted(t,f);l=np.maximum(0,j-1);r=np.minimum(len(t)-1,j)
    j=np.where(abs(t[l]-f)<=abs(t[r]-f),l,r)
    return abs(t[j]-f)<=1000,rr[j]

def occurrence(t,ref,lo,hi):
    if not len(ref):return np.zeros(len(t),bool),np.full(len(t),-1,'i8')
    j=np.searchsorted(ref[:,2],lo);k=np.minimum(j,len(ref)-1)
    return (j<len(ref))&(ref[k,2]<=hi),k

def packet(x,t,f,y,known,maturity):
    assert len(x)==len(t)==len(f)==len(y)==len(known)==len(maturity)
    return dict(X=x,decision_ms=t,fill_ms=f,y=np.where(known,y,-1).astype('i1'),known=known,maturity_ms=np.where(known,maturity,-1))

class LN2728LearningReceiver:
    def __init__(self,parent,journal=None):
        self.journal=journal
        if journal is not None and not np.array_equal(journal.q,parent.q):raise ValueError("LN27–28 journal quote domain mismatch")
        self.parent=parent;self.c=parent.ln27_28_learning_inputs;self.books={};self.routes={}
    def labels(self,ref,leg,*,complete,frontier):
        """Original label arithmetic; sparse native books may only establish observed positives.
        Full reference labels are allowed only for a declared complete target universe.
        """
        ref=np.asarray(ref,dtype='i8');assert ref.ndim==2 and ref.shape[1]>=5 and np.all(np.diff(ref[:,2])>=0)
        if complete and leg is None:raise ValueError('original role metadata required')
        if leg is not None:leg=np.asarray(leg,dtype='i4');assert len(leg)==len(ref)
        c=self.c;f=c['clock'];b=c['scores'];a=c['compete'];t=f['t'];ft=f['fill'];pt,pf,ps,auth=c['parent'];j=c['parent_indices'];xt=c['context_x'];pctx=c['context_indices'];_,match,_=source_functions()
        # Source reference rows mature at exit; native records carry explicit maturity.
        ready=ref[:,5] if ref.shape[1]>=7 else ref[:,3]
        def maturity(idx,base):
            return np.maximum(base,np.where(idx>=0,ready[np.maximum(idx,0)],-1)) if len(ref) else base.copy()
        y,role,idx=nearest_labels(ft,ref,leg);pos=y>0;mt=maturity(idx,ft+1000);kn=(pos|complete)&(mt<=frontier)
        if not complete and len(ref):kn&=(idx>=0)&(t<ref[np.maximum(idx,0),3])&(ft<=ref[np.maximum(idx,0),3])
        h=np.zeros(len(ref),bool)
        if len(ref):h,_=match(pf,ps,ref)
        novel=np.where((idx>=0)&~h[np.maximum(idx,0)],y,0) if len(ref) else np.zeros(len(y),'i1')
        # A sparse reference cannot establish absence from the parent union;
        # novelty=0 is known only when the observed target was in the union.
        nvkn=kn&(complete|((idx>=0)&h[np.maximum(idx,0)] if len(ref) else False))
        result={
          'direct':packet(f['x'],t,ft,y,kn,mt),'arrival':packet(f['x'],t,ft,pos,kn,mt),
          'direction':packet(f['x'],t,ft,y==1,kn&pos,mt),'role':packet(f['x'],t,ft,role==2,kn&pos&(role>=0),mt),
          'context_joint':packet(xt,t[pctx],ft[pctx],y[pctx],kn[pctx],mt[pctx]),
          'context_novel':packet(xt,t[pctx],ft[pctx],novel[pctx],nvkn[pctx],mt[pctx])}
        py=np.zeros(len(pf),bool);ri=np.full(len(pf),-1,'i8')
        for side in (-1,1):
            k=ps==side;py[k],ri[k]=side_hit(pf[k],ref,side)
        pm=maturity(ri,pf+1000);pk=(py|complete)&(pm<=frontier)
        if not complete and len(ref):pk&=(ri>=0)&(pt<ref[np.maximum(ri,0),3])&(pf<=ref[np.maximum(ri,0),3])
        result['parent_reliability']=packet(c['parent_x'],pt,pf,py,pk,pm)
        result['context_parent']=packet(c['parent_context_x'],pt,pf,py,pk,pm)
        # Original LN28 union: only the first four incumbent policies, not factor.
        hits=[]
        if len(ref):
            for tp,fp,sp in c['incumbents'][:4]:hits.append(match(fp,sp,ref)[0])
        union=np.any(hits,axis=0) if hits else np.zeros(len(ref),bool)
        tt=a['t'];ff=a['f'];wait,wi=occurrence(tt,ref,tt+2000,tt+8000);im,ii=occurrence(tt,ref,np.maximum(tt+1000,ff+1001),tt+3500)
        wm=maturity(wi,tt+8000);imr=maturity(ii,tt+3500)
        packs={}
        for si,side in enumerate((1,-1)):
            x=c['compete_x'][si];hit,ids=side_hit(ff,ref,side);hm=maturity(ids,ff+1000);kk=(hit|complete)&(hm<=frontier)
            if not complete and len(ref):kk&=(ids>=0)&(tt<ref[np.maximum(ids,0),3])&(ff<=ref[np.maximum(ids,0),3])
            nov=hit&~union[np.maximum(ids,0)] if len(ref) else np.zeros(len(tt),bool)
            if complete and len(ref) and np.any(ref[:,4]==side):
                source=SimpleNamespace(t=tt,f=ff,ref=ref,union=union)
                sy,sn,sw,sid=func('LN28','research.py','labels',cls='Month')(source,np.arange(len(tt)),side)
                assert np.array_equal(hit,sy) and np.array_equal(nov,sn) and np.array_equal(wait,sw) and np.array_equal(ids,sid)
                hit,nov,ids=sy.astype(bool),sn.astype(bool),sid
            nk=kk&(complete|(hit&union[np.maximum(ids,0)] if len(ref) else False))
            first=hit&(leg[np.maximum(ids,0)]==1) if leg is not None and len(ref) else np.zeros(len(tt),bool)
            sub=hit&(leg[np.maximum(ids,0)]>1) if leg is not None and len(ref) else np.zeros(len(tt),bool)
            rk=kk&(leg is not None)
            packs[side]={'correct':packet(x,tt,ff,hit,kk,hm),'novel':packet(x,tt,ff,nov,nk,hm),'wait':packet(x,tt,ff,wait,(wait|complete)&(wm<=frontier),wm),'first':packet(x,tt,ff,first,rk,hm),'subsequent':packet(x,tt,ff,sub,rk,hm),'imminent':packet(x,tt,ff,im,(im|complete)&(imr<=frontier),imr)}
        return result,packs
    def connect(self):
        src=LN1725Receiver(self.parent.front);cut=int(self.parent.q['t'][-1]);counts={}
        for book in range(3):
            if self.journal is None:self.books[book]=self.labels(src.references(book),None,complete=False,frontier=cut)
            else:
                from ln26_28_native_population import ln2728
                self.books[book]=ln2728(self,book)
            a,b=self.books[book];counts[str(book)]={'LN27':{n:int(p['known'].sum()) for n,p in a.items()},'LN28':{str(s):{n:int(p['known'].sum()) for n,p in d.items()} for s,d in b.items()}}
        self.routes={k:v['source'] for k,v in self.parent.lanes.items()}
        return dict(book_labels=counts,recipient_origins=len(self.routes),recipient_lanes=len({k[0] for k in self.routes}),original_heads=HEAD27+HEAD28,fit_called=False,complete_native_negative_population=False,direct_journal_connected=self.journal is not None,native_leg_metadata_available=False,authority_changed=False)
    def read(self,key,head,cutoff):
        b,s=self.routes[key];a,p=self.books[b];side=1 if s==0 else -1;v=a[head] if head in a else p[side][head];k=v['known']&(v['maturity_ms']<cutoff)
        # Direct/arrival/context and parent heads have original source-neutral features;
        # their independent teacher deliveries retain only the observed direction.
        if head in ('direct','arrival','direction','role'):k&=(a['direct']['y']==(1 if side==1 else 2))|((a['direct']['y']==0)&(head in ('direct','arrival')))
        if head in ('context_joint','context_novel'):k&=(a['context_joint']['y']==(1 if side==1 else 2))|(a['context_joint']['y']==0)
        if head in ('parent_reliability','context_parent'):k&=self.c['parent'][2]==side
        return {**{n:x[k] for n,x in v.items()},'fit_ready':False,'book':b,'side':side}
    def original_sampling(self,ref,leg,month,rng27,rng_context,rng28,rng_role,*,complete_population,frontier,diagnostic=False):
        """Original sample seeds/ordering are caller-owned and carried across months.
        No training. Full-fit caller must establish complete candidates and target population.
        Diagnostic sampling is permitted but never marked fit-ready.
        """
        if not complete_population and not diagnostic:raise ValueError('complete source fold required')
        if month not in range(5,10) and not diagnostic:raise ValueError('LN28 and LN27 context original folds May–September')
        a,b=self.labels(ref,leg,complete=True,frontier=frontier)
        return self._sample(a,b,month,rng27,rng_context,rng28,rng_role,complete_population=complete_population,frontier=frontier,diagnostic=diagnostic,reference=True)
    def prepare_native_fold(self,book,month,rng27,rng_context,rng28,rng_role,*,frontier,diagnostic=False):
        if self.journal is None:raise ValueError('direct native journal required')
        if month not in range(1,10):raise ValueError('original January–September source domain required')
        a,b=self.books[book]
        return self._sample(a,b,month,rng27,rng_context,rng28,rng_role,complete_population=False,frontier=frontier,diagnostic=diagnostic,reference=False)
    def _sample(self,a,b,month,rng27,rng_context,rng28,rng_role,*,complete_population,frontier,diagnostic,reference):
        c=self.c;_,_,fitmask=source_functions();out={}
        # Unknown labels never determine a class-conditioned sampling probability.
        # For native partial domains consume the original random stream, but exclude
        # unknown eligibility rather than inventing positives or weights.
        native=not reference
        def take(n,p,k,weight,params,rounds):
            k=k&p['known']&(p['maturity_ms']<=frontier);w=np.asarray(weight,'f4');out[n]=dict(X=p['X'][k],y=p['y'][k],weight=w[k],params=params,num_boost_round=rounds,fit_ready=bool(complete_population and not diagnostic))
        d=a['direct'];f=c['clock'];prob=np.where(d['y']>0,.40,1/48.);z=fitmask(f['t'],f['fill'])&((f['mask']&3)>0)&(rng27.random(len(f))<prob)
        cfg=js(D('LN27')/'fit.json')['models']
        for n in HEAD27[:4]:take(n,a[n],z,1/prob,cfg[n]['params'],dict(direct=22,arrival=44,direction=38,role=30)[n])
        if native and month not in range(5,10) and not diagnostic:return out
        p=a['parent_reliability'];base=dict(objective='binary',learning_rate=.09,num_leaves=23,max_depth=5,min_data_in_leaf=100,max_bin=63,num_threads=4,verbosity=-1,seed=2702,lambda_l2=5,deterministic=True,force_col_wise=True)
        take('parent_reliability',p,fitmask(p['decision_ms'],p['fill_ms']),np.ones(len(p['y'])),base,60)
        # Context features originally exist on the full clock, not the selective LN28 pool.
        x=a['context_joint'];ix=c['context_indices'];pr=np.where(d['y']>0,.45,1/45.);zz=fitmask(f['t'],f['fill'])&((f['mask']&3)>0)&(rng_context.random(len(f))<pr)
        ctx=dict(objective='multiclass',num_class=3,learning_rate=.10,num_leaves=23,max_depth=6,min_data_in_leaf=100,max_bin=63,num_threads=4,verbosity=-1,seed=2703,feature_fraction=.9,lambda_l2=6,deterministic=True,force_col_wise=True)
        for n in ('context_joint','context_novel'):take(n,a[n],zz[ix],1/pr[ix],ctx,32)
        p=a['context_parent'];cp=dict(ctx,objective='binary');cp.pop('num_class');take('context_parent',p,fitmask(p['decision_ms'],p['fill_ms']),np.ones(len(p['y'])),cp,60)
        cfg=js(D('LN28')/'fit.json');rc=js(D('LN28')/'role_fit.json');r=c['compete'];eligible=fitmask(r['t'],r['f']);
        for side in (1,-1):
            v=b[side];support=np.any(r['flags'][:,:4]==side,axis=1);prob=np.where(support,1.,np.where(v['correct']['y']>0,.6,.12));z=eligible&(rng28.random(len(r))<prob)
            if native:z&=support|v['correct']['known']
            for n in HEAD28[:3]:take((n,side),v[n],z,1/prob,cfg['params'],cfg['heads'][n])
            prob=np.where(support,1.,np.where(v['subsequent']['y']>0,.9,np.where(v['first']['y']>0,.55,.1)));z=eligible&(r['t']%DAY<DAY-10000)&(rng_role.random(len(r))<prob)
            if native:z&=support|(v['first']['known']&v['subsequent']['known'])
            for n in HEAD28[3:]:take((n,side),v[n],z,1/prob,rc['params'],rc['trees'])
        return out
