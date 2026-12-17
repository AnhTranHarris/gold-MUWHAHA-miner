"""RANGE05 native book target, independent teacher and hierarchy memory receiver.
Original RANGE05 feature/label/solve arithmetic, bounded native opportunity history.
No fitting or order authority. Historical reference predictions remain separate.
"""
from collections import Counter
import numpy as np
from range05_source import Source,ptr,ROOT
from range05_positive_teacher_connection import TARGET
from range03_04_connection import M
from hft02_03_connection import DeferredCall
from h04_pretraining import original_defs
R=ROOT/'original_range05/HFT_RANGE05'
KINDS=('current','phase','bilateral')
HIER=('current','bilateral','memory')

class Range05Independent:
    def __init__(self,range03_04):
        self.previous=range03_04;self.q=range03_04.q;self.month=range03_04.month;self.source=Source();self.lanes={}
        self.seq=range03_04.seq;self.ref={b:np.array(sorted({int(p['record']['fill']) for lane in self.seq.lanes.values() for p in lane['paths'] if int(p['record']['book'])==b}),'i4') for b in range(3)}
    def geometry(self,a,b,teacher=False):
        f=np.ascontiguousarray(a['f'],'i4');d=f-1;pop=np.full(len(f),2,'i4')
        if not teacher:
            # Preserve source R64 population only when exact historical anchors
            # match; native-only anchors keep scanner-derived formation.
            for i,v in enumerate(f):pop[i]=self.previous.g_override.get(int(v),2)
            # Some source population flags describe an earlier source clock; the
            # original kernel requires the actual formation to be present.
            # Scanner disagreement is tracked, never forced to a false formation.
            _,_,g=self.source.scan(self.q,d);pop[(pop==1)&(g==0)]=2
        return self.source.geometry(self.q,d,pop,a['s'],self.ref[b],self.month)
    def memory(self,a):
        t=np.ascontiguousarray(a['ts'],'i8');mat=np.ascontiguousarray(a['maturity_ms'],'i8');g=np.ascontiguousarray(a['g']*2+a['s'],'i4');k=np.ascontiguousarray(a['k'].all((1,2,3))&a['rk'].all(1),'u1');y=np.ascontiguousarray(a['y'][:,:,0,:].min(2),'i4');best=np.ascontiguousarray(a['y'].min(3).max(2),'i4');x=np.zeros((len(t),40),'f4');assert (np.diff(t)>=0).all() and (np.diff(mat)>=0).all()
        self.source.geom.books(*map(ptr,(t,mat,g,k,y,best)),len(t),ptr(x));return x,k.astype(bool)
    def prepare(self):
        stats=Counter();bybook={};cut=int(self.q['t'][-1])+1
        for key,lane in self.previous.lanes.items():
            b,s=self.seq.lanes[key]['teacher'];a=dict(lane['objective']);signed=dict(lane['signed']);geom=self.geometry(a,b);a.update(geom);signed.update(geom);a['books'],known=self.memory(a);signed['books'],_=self.memory(signed)
            # Unique per-lane observed positive or destructive comparator. Original
            # teacher features are measured before fill; not post-extremum data.
            paths=sorted(self.seq.lanes[key]['paths'],key=lambda p:(p['record']['fill'],p['record']['identity']));ix=[];sv=[];maturity=[]
            for i,p in enumerate(paths):
                r=p['record'];v=int(r['cash'])*(-1 if b==2 else 1);f,e,ready=(int(r[k]) for k in ('fill','exit','ready'))
                if p['valid'] and f+1<e<ready and self.q['t'][e]-self.q['t'][f]<30000 and v>0:ix.append(i);sv.append(v);maturity.append(max(int(self.q['t'][ready]),int(self.q['t'][f])+32000))
            ix=np.array(ix,'i4');tv=np.asarray(sv,'i4');mt=np.asarray(maturity,'i8');teach={}
            if len(ix):
                t0=self.geometry(dict(f=a['f'][ix],s=a['s'][ix]),b,True);teach={k:t0[v] for k,v in [('sz','z'),('sfast','fast'),('slead','lead'),('spath','path'),('sco','co')]};teach.update(ss=a['s'][ix],sv=tv,st=a['ts'][ix],teacher_maturity=mt)
            a.update(teach);good=known&(a['maturity_ms']<cut);calls=self.arguments(a,s,good,cut);frozen=self.source.predictions_batch(signed,self.month);assert not np.isnan(frozen).any()
            self.lanes[key]=dict(signed=signed,objective=a,teacher=(b,s),complete_menu=good,fit_arguments=calls,frozen_reference=frozen)
            n=len(a['f']);stats.update(paths=n,complete_menus=int(good.sum()),teacher_rows=len(ix),learner_bindings=len(calls),memory_support=int((a['books'][:,::10]>0).sum()),frozen_reference_requests=n*frozen.shape[1]);bybook.setdefault(b,Counter()).update(paths=n,complete_menus=int(good.sum()),teacher_rows=len(ix),learner_bindings=len(calls))
        return dict(stats,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),by_book={str(k):dict(v) for k,v in bybook.items()},fit_called=False,authority_changed=False,diagnostic_boundaries=True)
    def arguments(self,a,s,good,cut):
        """Original normal-equation inputs on matured native rows. The bounded
        witness is not the original complete prior-month split. Later training
        must use chronological full histories and original sampling."""
        calls={}
        if good.any():
            y=self.source.r['labels'](a,s)[good].reshape(good.sum(),150)
            for kind in KINDS:calls['relative_'+kind]=DeferredCall.bind(M['solve'],self.source.r['feat'](a,s,kind)[good],y,.045)
            h=self.source.h['label'](a,s)[good]
            for kind in HIER:calls['hierarchy_'+kind]=DeferredCall.bind(M['solve'],self.source.h['pack'](a,s,kind)[good],h,.055)
        # Teacher heads are attached by DirectionalTeachers using both
        # observed directions from the same source book, not all-one labels.
        return calls

    def proposal_packet(self,key,bank,*,diagnostic=False):
        """Original action-conditioned proposal features, with prior bank identity
        and maturity checks. Diagnostic historical references are not eligible
        for independent learner fitting. Earlier independent bank authentication
        is an external requirement, not inferred from metadata alone."""
        import ast,types
        from range05_source import SUB
        lane=self.lanes[key];a=lane['signed'] if diagnostic else lane['objective'];start=int(a['ts'].min())
        if not diagnostic and (bank['lane']!=key or bank['domain']!='independent_book_target' or bank['fit_through_ms']>=start):raise ValueError('matching prior independent target bank required')
        c=bank['heads'];src=next(n for n in ast.parse((R/'proposals.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='prepare')
        # The original prepare() contains file IO and a day split which needs
        # a complete multi-day population. Keep feature/label expressions only.
        body=ast.parse('def packet(a,m,c):\n pass').body[0];body.body=src.body[4:13]+src.body[14:15]+ast.parse("return dict(f=a['f'],s=a['s'],g=a['g'],ts=a['ts'],ac=ac,x=np.stack(x,1),xx=np.stack(xx,1),y=np.stack(yy,1),valid=k & (a['maturity_ms'] < CUTOFF))").body
        env=dict(np=np,H=types.SimpleNamespace(target_values=self.source.h['target_values']),R=types.SimpleNamespace(P=types.SimpleNamespace(SUB=SUB)),CUTOFF=int(self.q['t'][-1])+1);exec(compile(ast.fix_missing_locations(ast.Module(body=[body],type_ignores=[])),str(R/'proposals.py')+':native-packet','exec'),env);p=env['packet'](a,self.month,c);p['reference_only']=bool(diagnostic)
        return p
    def proposal_fit_arguments(self,key,hist,kind):
        """Bind the original prior-month proposal learner only to independent
        mature history with explicit original train split. No fitting."""
        import types
        from lightgbm import LGBMRegressor
        if kind not in ('current','temporal','nonlinear') or not hist or any(h['reference_only'] or h['lane']!=key or 'tr' not in h for h in hist):raise ValueError('independent complete proposal histories required')
        if any(a['month']>=b['month'] for a,b in zip(hist,hist[1:])) or hist[-1]['month']>=self.month:raise ValueError('prior-month histories required')
        f=original_defs(R/'proposals.py',('fit',),(),dict(np=np,R=types.SimpleNamespace(solve=M['solve']),LGBMRegressor=LGBMRegressor))['fit']
        return DeferredCall.bind(f,hist,kind,prior_role='independent-book-proposal-history')
