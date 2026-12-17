"""Connect LN26's original 39 learner heads without fitting or authority changes.
Reference role metadata is mandatory for rank labels. Native incomplete books
cannot establish unmatched negatives or an original synthetic leg identity.
"""
import numpy as np,pandas as pd
from ln26_29_connection import func,js,D
from ln17_25_connection import LN1725Receiver
from ln27_28_competing_learning import side_hit,packet
CUT=1778889600000
BASE=('pooled','timing','direction',*(f'expert{i}' for i in range(6)),'wait')
RANK=tuple(f'rank{k}_{i}' for k in range(2) for i in (-1,*range(6)))
HEADS=tuple(('base',n) for n in BASE)+tuple(('rank',n) for n in RANK)+tuple(('full',n) for n in ('pooled',*RANK))

def near_hit(f,ref):
    if not len(ref):return np.zeros(len(f),bool),np.full(len(f),-1,'i8')
    t=ref[:,2];j=np.searchsorted(t,f-1000);k=np.minimum(j,len(t)-1)
    return (j<len(t))&(t[k]<=f+1000),k

class LN26AuthorityLearningReceiver:
    def __init__(self,parent,journal=None):
        self.journal=journal;self.heads=HEADS
        if journal is not None and not np.array_equal(journal.q,parent.q):raise ValueError("LN26 journal quote domain mismatch")
        self.parent=parent;self.c=parent.ln26_authority_learning_inputs;self.books={};self.routes={}
    def labels(self,ref,leg,*,complete,frontier):
        r=self.c['r'];t=r['t'];f=r['fill'];side=r['side'];x=self.c['x'];full=self.c['full']
        ref=np.asarray(ref,dtype='i8');assert ref.ndim==2 and ref.shape[1]>=5 and np.all(np.diff(ref[:,2])>=0)
        if complete and leg is None:raise ValueError('genuine original role metadata required')
        if leg is not None:leg=np.asarray(leg,'i4');assert len(leg)==len(ref)
        ready=ref[:,5] if ref.shape[1]>=7 else ref[:,3]
        def mat(ix,base):return np.maximum(base,np.where(ix>=0,ready[np.maximum(ix,0)],-1)) if len(ref) else base.copy()
        y=np.zeros(len(t),bool);rid=np.full(len(t),-1,'i8')
        for s in (-1,1):
            k=side==s;y[k],rid[k]=side_hit(f[k],ref,s)
        timing,ti=near_hit(f,ref);ym=mat(rid,f+1000);tm=mat(ti,f+1000)
        ky=(y|complete)&(ym<=frontier);kt=(timing|complete)&(tm<=frontier)
        if not complete and len(ref):
            ky&=(rid>=0)&(t<ref[np.maximum(rid,0),3])&(f<=ref[np.maximum(rid,0),3]);kt&=(ti>=0)&(t<ref[np.maximum(ti,0),3])&(f<=ref[np.maximum(ti,0),3])
        near=func('LN_COOP','forensics.py','near');original_wait=func('LN26','research.py','future_label',jit=True)
        if complete:
            for s in (-1,1):assert np.array_equal(y[side==s],near(f[side==s],ref[ref[:,4]==s,2]))
            assert np.array_equal(timing,near(f,ref[:,2]))
        # Future eligible candidate label is offline only. For native sparse
        # observations, only a genuinely observed positive witness suffices.
        known_pos=y&ky;wy=original_wait(t,y.astype('i1') if complete else known_pos.astype('i1')).astype(bool)
        p=np.flatnonzero(y if complete else known_pos);j=np.searchsorted(t[p],t,'right');wm=t+1500
        if len(p):
            v=p[np.minimum(j,len(p)-1)];wm=np.maximum(wm,np.where(wy,ym[v],-1))
        wk=(wy|complete)&(wm<=frontier)
        out={('base','pooled'):packet(x,t,f,y,ky,ym),('base','timing'):packet(x,t,f,timing,kt,tm),('base','direction'):packet(x,t,f,y,ky&kt&timing,np.maximum(ym,tm)),('base','wait'):packet(x,t,f,wy,wk,wm),('full','pooled'):packet(full,t,f,y,ky,ym)}
        for i in range(6):out['base',f'expert{i}']=packet(x,t,f,y,ky&(r['X'][:,i]>0),ym)
        if complete:
            meta=pd.DataFrame({'leg':leg});rank=func('LN26','rank_router.py','rank_labels',dict(near=near))(r,ref,meta);weighted=func('LN26','full_authority.py','labels_weights',dict(CUT=CUT))(r,ref,meta)
        else:rank=[np.zeros(len(t),'i1')]*2;weighted=[(np.zeros(len(t),'i1'),np.ones(len(t),'f4'))]*2
        for k in range(2):
            # No native role labels inferred from arbitrary ordering.
            if complete:
                pick=leg==1 if k==0 else leg>1;sr=ref[pick];rr=np.full(len(t),-1,'i8');hit=np.zeros(len(t),bool)
                for s in (-1,1):
                    z=side==s;hh,ii=side_hit(f[z],sr,s);hit[z]=hh;rr[z]=np.where(ii>=0,np.flatnonzero(pick)[np.maximum(ii,0)],-1) if len(sr) else -1
                assert np.array_equal(hit,rank[k]) and np.array_equal(hit,weighted[k][0]);mm=mat(rr,f+1000);kk=mm<=frontier
            else:mm=f+1000;kk=np.zeros(len(t),bool)
            for i in (-1,*range(6)):
                m=kk if i<0 else kk&(r['X'][:,i]>0);n=f'rank{k}_{i}'
                out['rank',n]=packet(x,t,f,rank[k],m,mm)
                out['full',n]=packet(full,t,f,weighted[k][0],m,mm);out['full',n]['weight']=weighted[k][1]
        return out
    def connect(self):
        src=LN1725Receiver(self.parent.front);cut=int(self.parent.q['t'][-1]);counts={}
        for b in range(3):
            if self.journal is None:self.books[b]=self.labels(src.references(b),None,complete=False,frontier=cut)
            else:
                from ln26_28_native_population import ln26
                self.books[b]=ln26(self,b)
            counts[str(b)]={f'{k[0]}:{k[1]}':int(v['known'].sum()) for k,v in self.books[b].items()}
        self.routes={k:v['source'] for k,v in self.parent.lanes.items()}
        return dict(recipient_origins=len(self.routes),recipient_lanes=len({k[0] for k in self.routes}),heads=len(HEADS),book_labels=counts,native_role_labels_available=False,direct_journal_connected=self.journal is not None,fit_called=False,authority_changed=False)
    def read(self,key,head,cutoff):
        b,s=self.routes[key];p=self.books[b][head];mask=p['known']&(p['maturity_ms']<cutoff)&(self.c['r']['side']==(1 if s==0 else -1));return {**{k:v[mask] for k,v in p.items()},'fit_ready':False,'book':b,'side':s}
    def original_sampling(self,ref,leg,month,*,complete_population,frontier,diagnostic=False):
        if (not complete_population or month!=5) and not diagnostic:raise ValueError('LN26 original complete May fit population required')
        p=self.labels(ref,leg,complete=True,frontier=frontier)
        return self._sample(p,month,complete_population=complete_population,frontier=frontier,diagnostic=diagnostic)
    def prepare_native_fold(self,book,month,*,frontier,diagnostic=False):
        if self.journal is None:raise ValueError('direct native journal required')
        if month!=5 and not diagnostic:return {}
        return self._sample(self.books[book],month,complete_population=False,frontier=frontier,diagnostic=True)
    def _sample(self,p,month,*,complete_population,frontier,diagnostic):
        r=self.c['r'];train=(r['t']<CUT-5000)&(r['fill']<CUT);cfg=js(D('LN26')/'fit.json');params=cfg['params'];out={}
        for k in HEADS:
            group,n=k;v=p[k];m=train&v['known']&(v['maturity_ms']<=frontier);w=v.get('weight',np.ones(len(m),'f4'))
            if group=='base':pr=params.copy();rounds=70 if n=='wait' or n.startswith('expert') else 90;features=cfg['features']
            elif group=='rank':pr=dict(params,num_leaves=15,min_data_in_leaf=85,lambda_l2=8);rounds=75 if n.endswith('_-1') else 55;features=cfg['features']
            else:pr=dict(params,num_leaves=23,max_depth=5,min_data_in_leaf=100,lambda_l2=6);rounds=110 if n=='pooled' else 100 if n.endswith('_-1') else 70;features=js(D('LN26')/'full/fit.json')['features']
            out[k]=dict(X=v['X'][m],y=v['y'][m],weight=w[m],params=pr,feature_name=features,num_boost_round=rounds,fit_ready=bool(complete_population and month==5 and not diagnostic))
        return out
