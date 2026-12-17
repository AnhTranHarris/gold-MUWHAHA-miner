"""LN31 marked renewal and cycle transition: all original frozen variants.
Separate reference proposal policy outputs from book-owned matured transition
observations. No prior estimation, fit, recalibration or execution authority.
"""
from pathlib import Path
import ast
import numpy as np
import pandas as pd
from ln26_29_connection import W,R,D,func,js
from ln17_25_connection import LN1725Receiver

def _deferred_original_prior(source, names, args, outputs):
    """Extract exact original assignments; bind now, execute only on authorization."""
    import inspect
    path=R/'LN31'/source
    tree=ast.parse(path.read_text())
    chosen=[]
    for node in tree.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in node.targets):chosen.append(node)
    assert len(chosen)==len(names)
    # cycle audit original expression uses stats.same.values and stats.n.values.
    # Build the exact original expression into a callable without running it.
    code=ast.FunctionDef(name='original',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=k) for k in args],kwonlyargs=[],kw_defaults=[],defaults=[]),body=chosen+[ast.Return(value=ast.Tuple(elts=[ast.Name(id=k,ctx=ast.Load()) for k in outputs],ctx=ast.Load()))],decorator_list=[])
    env={'np':np};exec(compile(ast.fix_missing_locations(ast.Module(body=[code],type_ignores=[])),str(path),'exec'),env)
    fn=env['original'];return fn,inspect.signature(fn)

def original_update_interfaces(event_count,exposure,same_count,cycle_count,cycle_same):
    from types import SimpleNamespace
    renewal,rsig=_deferred_original_prior('renewal.py',('h','rel','ps'),('n','exposure','same'),('h','rel','ps'))
    cycle,csig=_deferred_original_prior('cycle_audit.py',('prior',),('stats',),('prior',))
    rargs=dict(n=np.asarray(event_count,dtype='f8'),exposure=np.asarray(exposure,dtype='f8'),same=np.asarray(same_count,dtype='f8'))
    cargs=dict(stats=SimpleNamespace(n=SimpleNamespace(values=np.asarray(cycle_count,dtype='f8')),same=SimpleNamespace(values=np.asarray(cycle_same,dtype='f8'))))
    rsig.bind(**rargs);csig.bind(**cargs)
    return {'renewal':(renewal,rargs),'cycle':(cycle,cargs)}

class LN31RenewalCycleReceiver:
    def __init__(self,parent,journal=None):
        self.parent=parent;self.journal=journal
        self.policies={};self.variants={};self.books={};self.routes={}
    def connect(self):
        a,p=self.parent.parent_expert;t=a['t'];f=a['f'];d=D('LN31')
        prior=js(d/'renewal_prior.json');cp=js(d/'cycle_decoder_selected.json')
        self.bins=np.asarray(prior['bins'],'i8');self.cycle_bins=np.asarray(cp['bins'],'i8')
        rel=np.asarray(prior['relative_hazard'],'f8');same=np.asarray(prior['same_side'],'f8');cs=np.asarray(cp['p_same'],'f8')
        run=func('LN31','renewal.py','run',jit=True);dec=func('LN31','cycle_audit.py','dec',jit=True);admit=func('LN30','research.py','admit',jit=True)
        # All 18 historical variants, using the archived threshold for each;
        # no optimization or choosing new parameters. Preserve selected identity.
        grid=pd.read_csv(d/'renewal_ablation.csv',float_precision='round_trip');sel=js(d/'renewal_selected.json')
        cols=['arrival_weight','direction_weight','soft','cooldown']
        for key,g in grid.groupby(cols,sort=False):
            aw,dw,soft,cd=key;assert g.threshold.nunique()==1;th=float(g.threshold.iloc[0]);ix,side,score=run(t,p,th,int(cd),float(aw),float(dw),int(soft),rel,same,self.bins)
            name=f'renewal:{aw:g}:{dw:g}:{soft:g}:{cd:g}'
            self.policies[name]=dict(ix=ix,t=t[ix],f=f[ix],side=side,score=score)
            self.variants[name]=dict(arrival_weight=float(aw),direction_weight=float(dw),soft=int(soft),cooldown=int(cd),threshold=th,selected=all(sel[k]==v for k,v in zip(cols,key)))
        # The original cycle audit fixes proposal locations with this exact
        # archived threshold and cooldown, then compares seven alpha variants.
        ix=admit(t,p.max(1),.0884649157524108,1500)
        for alpha in pd.read_csv(d/'cycle_decoder.csv').alpha.unique():
            side=dec(t[ix],p[ix],0.,float(alpha),cs,self.cycle_bins);name=f'cycle:{alpha:g}'
            self.policies[name]=dict(ix=ix,t=t[ix],f=f[ix],side=side,score=p[ix,np.where(side==1,0,1)])
            self.variants[name]=dict(alpha=float(alpha),threshold=.0884649157524108,cooldown=1500,selected=float(alpha)==cp['alpha'])
        assert len(self.policies)==25 and sum(v['selected'] for v in self.variants.values())==2
        # Each book owns its actual observed transition sequence. Don't connect
        # across a missing/censored anchor: native origin identity is retained.
        src=LN1725Receiver(self.parent.front)
        for book in range(3):
            if self.journal is not None:
                self.books[book]=self.journal.transitions(book);continue
            refs=src.references(book);known={int(r[0]):r for r in refs}
            # Complete observed anchor universe, including rejected/tied/unknown
            # book outcomes, so an unknown intermediate anchor breaks the pair.
            all_anchors={}
            for r in self.parent.front.records:
                if r['book']==book:
                    identity=int(r['identity'][0]);fill=int(r['fill']);all_anchors[identity]=min(fill,all_anchors.get(identity,fill))
            ordered=sorted(all_anchors,key=lambda k:(all_anchors[k],k));pairs=[]
            for prev,cur in zip(ordered,ordered[1:]):
                if prev not in known or cur not in known:continue
                x,y=known[prev],known[cur];gap=int(y[2]-x[2]);
                if gap<0:raise ValueError('unsorted book origins')
                pairs.append((prev,cur,int(x[4]),int(y[4]),gap,int(max(x[5],y[5])),int(x[6]),int(y[6])))
            self.books[book]=np.asarray(pairs,dtype='i8').reshape(-1,8)
        # Capture exact prior reference predictions/admissions at each native
        # path's pre-fill decision; no retrospective cash used in prediction.
        for key,lane in self.parent.lanes.items():
            book,side=lane['source'];paths=[];sign=1 if side==0 else -1
            for path in lane['paths']:
                cutoff=int(path['snapshots']['LN27']['candidate_fill_ms']);j=int(np.searchsorted(t,cutoff,'left'))-1
                if j<0 or f[j]>cutoff:continue
                variants={}
                for name,v in self.policies.items():
                    k=int(np.searchsorted(v['t'],cutoff,'left'))-1
                    if k<0 or v['f'][k]>cutoff:continue
                    variants[name]=dict(decision_ms=int(v['t'][k]),fill_ms=int(v['f'][k]),side=int(v['side'][k]),reference_score=float(v['score'][k]),score_semantics='decoded_renewal_utility' if name.startswith('renewal:') else 'upstream_probability_of_decoded_side',same_recipient_side=bool(v['side'][k]==sign),admitted_at_candidate=bool(v['ix'][k]==j))
                paths.append(dict(identity=path['identity'],maturity_ms=path['ready_ms'],signed_cash=path['signed_cash'],objective_cash=path['objective_cash'],candidate_decision_ms=int(t[j]),candidate_fill_ms=int(f[j]),original_buy_score=float(p[j,0]),original_sell_score=float(p[j,1]),variants=variants))
            self.routes[key]=dict(source=(book,side),paths=paths)
        return dict(variants={k:{**self.variants[k],'proposals':len(v['t'])} for k,v in self.policies.items()},native_transition_pairs={str(k):len(v) for k,v in self.books.items()},recipient_origins=len(self.routes),recipient_lanes=len({k[0] for k in self.routes}),recipient_deliveries=sum(sum(len(p['variants']) for p in r['paths']) for r in self.routes.values()),fit_called=False,authority_changed=False,reference_only=True)
    def read(self,key,cutoff_ms):
        """Native observed pairs and exact original bin sufficient statistics.
        No smoothing or new prior fit. Gaps across censored origins excluded.
        Source-specific book cohorts are not the original all-opportunity ledger.
        """
        b,s=self.routes[key]['source'];pairs=self.books[b];pairs=pairs[(pairs[:,5]<cutoff_ms)&(pairs[:,3]==(1 if s==0 else -1))];g=pairs[:,4];same=pairs[:,2]==pairs[:,3]
        exposure=np.array([np.clip(g-l,0,r-l).sum()/1000. for l,r in zip(self.bins[:-1],self.bins[1:])]);hits=np.array([((g>=l)&(g<r)).sum() for l,r in zip(self.bins[:-1],self.bins[1:])]);eq=np.array([((g>=l)&(g<r)&same).sum() for l,r in zip(self.bins[:-1],self.bins[1:])]);cycle=np.array([((g>=l)&(g<r)).sum() for l,r in zip(self.cycle_bins[:-1],self.cycle_bins[1:])]);cycle_eq=np.array([((g>=l)&(g<r)&same).sum() for l,r in zip(self.cycle_bins[:-1],self.cycle_bins[1:])]);return dict(book=b,side=s,pairs=pairs,exposure_seconds=exposure,event_count=hits,same_count=eq,cycle_count=cycle,cycle_same=cycle_eq,paths=tuple(p for p in self.routes[key]['paths'] if p['maturity_ms']<cutoff_ms),reference_policy_only=True,fit_called=False,original_deferred_prior_updates=original_update_interfaces(hits,exposure,eq,cycle,cycle_eq))
