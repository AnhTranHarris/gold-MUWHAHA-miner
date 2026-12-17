"""Additive HFT07 persistence -> HFT08 guard and chronological memory.
Frozen research policies only; no training or live authority. Exact parent
policy from guard08.newparent, with native book observation endpoints.
"""
from hft08_connection import *
B7=D/'HFT07'
L7=lib(B7/'temporal.so',{'surface':[P,I,P,P,I]+[P]*14,'play':[P,I]+[P]*21+[I]+[P]*9})
L7NEXT=lib(B7/'temporal_next.so',{'play':[P,I]+[P]*21+[I]+[P]*9})
H7=SimpleNamespace(**original_defs(B7/'run07.py',('prefix','prepare','basis','design','predict','apply','replay'),('K','H','A','T','HZ','LAT','tar','hz','cush'),dict(np=np,ptr=ptr,P=A6[False],V=V[False],L=L7)))
# persistence replay's source switches A.L; source-exact replay cloned with explicit DLL
S7=namespace(B7/'persistence07.py',('labels','predict','apply'),(),A=H7)
E7=namespace(B7/'run07.py',('replay',),(),L=L7NEXT)
# Original eligibility from guard08, separately bound to exact progression scanner.
ELIG=namespace(B8/'guard08.py',('elig',),(),U=U8[False,'progression']).elig

def concat(rows):
    return {k:ro(np.concatenate([r[k] for r in rows])) for k in rows[0]}

class HFT8ParentMemoryReceiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.month=parent.parent.month
        self.bank=parent.bank;self.a=pin_bank(B7,f'model_{self.month}.npz');self.p=pin_bank(B7,f'persist_model_{self.month}.npz');self.packets={};self.lanes={}
    def packet(self,j):
        if j in self.packets:return self.packets[j]
        p=self.parent.packet(j);q=self.q[:p['end']];f=p['f'];s=p['s'];strict=p['strict'];pre=tuple(x[:len(q)] for x in self.parent.pre)
        # Preserve the source r contract, not a retrospective virtual extremum.
        r=self.parent.parent.packet(j)['signed']['r'];parent=strict.copy();action=np.full(len(f),-1,'i4')
        if len(q)>int(f[0])+1:
            z=H7.prepare(q,f,s,r,np.arange(len(f),dtype='i4'),pre)
            if len(z['x']):
                a=self.a;pp,rp=H7.predict(z,a['teacher'],a['2_co'],a['2_ref'],2);pp=H7.apply(z,pp,a['2_tab']);pp[:,:,1]=S7.apply(z,S7.predict(z,a['teacher'],self.p['co']),self.p['tab'])@np.array([.45,.35,.20],'f4')
                # Original guard08.newparent uses fixed-profit persistence mode 4.
                z['hit7']=S7.labels(z);o=E7.replay(q,z,np.ascontiguousarray(pp),rp,[1e6,1.1,.30,.35],4);parent=o['req'];action=o['act']
        # Source eligibility uses signed parent request and strict baseline.
        u,z=ELIG(q,pre,f,s,parent,strict)
        gg=G8[False];signed=gg.ylabels(q,gaps(q),z,strict[u]);obj=z;labels=signed
        if p['book']==2:
            # Same genuine parent event, separate destructive objective; no
            # claim that frozen signed-profit model is a trained loss policy.
            gu=U8[True,'progression'];obj=gu.scan(q,pre,z['f'],z['s'],z['j']);base=U8[False,'progression']
            def fill(q,g,f,s,r):
                v,k,e,age,cov=base.fill(q,g,f,s,r);return -v,k,e,age,cov
            uu=SimpleNamespace(**vars(gu));uu.fill=fill
            labels=clone(G8[True].ylabels,U=uu)(q,gaps(q),obj,strict[u])
        out=dict(p=p,parent=parent,action=action,eligible=u,signed=z,objective=obj,signed_labels=signed,objective_labels=labels,strict=strict[u]);self.packets[j]=out;return out
    def connect(self):
        stats=Counter();books=Counter();unique=set()
        for l in self.parent.parent.lane_map:
            key=ast.literal_eval(l['key']);ps=[self.packet(j) for j in l['paths']];b,s=l['teacher'];assert all((v['p']['book'],v['p']['side'])==(b,s) for v in ps)
            if not ps:continue
            stats.update(paths=len(ps),origins=1,selected_parent=int(sum(np.count_nonzero(v['action']>0) for v in ps)),eligible=sum(len(v['eligible']) for v in ps))
            h=U8[False,'hierarchy'];hz=concat([v['p']['hierarchy']['signed'] for v in ps]);a=self.bank.h;hp=h.predict(hz,a['teacher'],a['co1'],1)
            # Original source memory spans paths in chronological event order.
            # Scan values and known masks were already clipped per native endpoint.
            hres={};gres={};z=concat([v['signed'] for v in ps]);strict=np.concatenate([v['strict'] for v in ps]);labels=tuple(np.concatenate([v['signed_labels'][i] for v in ps]) for i in range(5));a=self.bank.g;g=G8[False]
            for mode in (2,3):
                rr=h.replay(self.q,hz,hp,.05,.20,mode,2,.15);hres[mode]=rr;stats.update(hierarchy_promotions=int(rr[3][:2].sum()),hierarchy_adjustments=int(rr[3][2:4].sum()))
            # Avoid recalculating endpoint labels on an unrestricted quote tape.
            # Use original guard replay with its exact bounded labels.
            if len(z['f']):
                gp=g.predict(z,a['teacher'],a['co1'],1);replay=clone(g.replay,ylabels=lambda *args:labels)
                for mode in (0,1,2):
                    rr=replay(self.q[:max(v['p']['end'] for v in ps)],gaps(self.q[:max(v['p']['end'] for v in ps)]),z,strict,gp,.05,.10,mode);gres[mode]=rr;stats.update(guard_requests=len(rr[0]),guard_promotions=int(rr[3][:2].sum()),guard_adjustments=int(rr[3][2:4].sum()))
                stats['eligible_origins']+=1;books[b]+=len(z['f']);unique.update(tuple(v['p']['meta']['identity']) for v in ps if len(v['eligible']))
            self.lanes[key]=dict(paths=ps,teacher=(b,s),hierarchy=hres,guard=gres)
        return dict(stats,recipient_lanes=len({k[0] for k in self.lanes}),eligible_by_book=dict(books),unique_eligible_paths=len(unique),fit_called=False,authority_changed=False)
    def fit_arguments(self,key,frontier_ms,prior=None):
        lane=self.lanes[key];b,s=lane['teacher'];ps=[v for v in lane['paths'] if self.q['t'][v['p']['ready']]<frontier_ms and len(v['eligible'])];out={}
        if not ps:return out
        z=concat([v['objective'] for v in ps]);y,k,*_=tuple(np.concatenate([v['objective_labels'][i] for v in ps]) for i in range(5));a=self.bank.g if prior is None else prior;role='frozen-reference-signature-only' if prior is None else 'caller-supplied-book-prior'
        for kind in (0,1):out[f'guard_parent_{kind}']=DeferredCall.bind(guard_fit,z,y,k,a['teacher'],kind,U8[b==2,'progression'],V[b==2],prior_role=role)
        return out
    def fit(self,*args,**kw):raise PermissionError('Training disabled')
