"""Opt-in exact acceleration at the existing January native adviser boundary.

Apply narrow source patches to the pinned restored-entry class; assert the
expected original statements. Unchanged authority, sources, clocks, target
maturity, and per-state/per-side/per-book results.
"""
import inspect,textwrap,os
import numpy as np
from prior_cache import PriorCache
from adviser_exact import residual_surface
from book_counter import install as counter_install

def install():
    from restore_entry import RestoredEntryBank
    def cache(self):
        if not hasattr(self,'_tl_prior_cache'):self._tl_prior_cache=PriorCache()
        return self._tl_prior_cache
    def stat(self,key):
        guard=getattr(self,'_tl_stats_lock',None)
        if guard is None:self.stats[key]+=1
        else:
            with guard:self.stats[key]+=1
    def update(method,replacements):
        old=getattr(RestoredEntryBank,method);s=textwrap.dedent(inspect.getsource(old))
        for a,b in replacements:
            if s.count(a)!=1:raise RuntimeError(f'pinned method changed: {method}: {a}')
            s=s.replace(a,b)
        scope=dict(old.__globals__,tl_cache=cache,tl_surface=residual_surface,tl_stat=stat)
        exec(compile(s,f'<exact acceleration {method}>','exec'),scope)
        setattr(RestoredEntryBank,method,scope[method])
    update('_predict',[
        ("W=c.math.r['fit'](X[prior],Y[prior],reg)\n    G=(X[prior].T@X[prior]).astype('f8');G.flat[::len(G)+1]+=reg;G[0,0]-=reg-1",
         "W,inv=tl_cache(self).fit(('r99',origin,role),c.math.r['fit'],X[prior],Y[prior],reg,inverse=bool(recent.any()))"),
        ("inv=solve(G,np.eye(len(G)),assume_a='pos')\n        z=X[recent]","z=X[recent]"),
        ("np.stack([c.math.residual(z,W,xx,np.arange(len(z)),Y[recent],inv) for xx in x])","tl_surface(z,W,x,np.arange(len(z)),Y[recent],inv)"),
        ("self.stats['r99_residual_calls']+=1","tl_stat(self,'r99_residual_calls')"),
        ("self.stats[f'r99_{b}_{s}_{role}']+=1","tl_stat(self,f'r99_{b}_{s}_{role}')")
    ])
    update('_source_direct',[
        ("prior=~recent;W=c.math.r['fit'](X[prior],Y[prior],180)","prior=~recent;W,inv=tl_cache(self).fit(('r99-source',s),c.math.r['fit'],X[prior],Y[prior],180,inverse=bool(recent.any()))"),
        ("G=(X[prior].T@X[prior]).astype('f8');G.flat[::len(G)+1]+=180;G[0,0]-=179\n            inv=solve(G,np.eye(len(G)),assume_a='pos');z=X[recent]","z=X[recent]"),
        ("np.stack([c.math.residual(z,W,tgt,np.arange(len(z)),Y[recent],inv) for tgt in x])","tl_surface(z,W,x,np.arange(len(z)),Y[recent],inv)")
    ])
    update('_v12',[
        ("w=self.f12['fit'](probe_B,self.f12['targ'](probe_Y,s))","w,_=tl_cache(self).fit(('r61-probe',s),self.f12['fit'],probe_B,self.f12['targ'](probe_Y,s),100)"),
        ("local=self.f12['fit'](probe_B[sub],self.f12['targ'](probe_Y[sub],s),reg=180.)","local,_=tl_cache(self).fit(('r61-local',s,g),self.f12['fit'],probe_B[sub],self.f12['targ'](probe_Y[sub],s),180.)"),
        ("self.f12['fit'](B[act],a,reg=200.)","tl_cache(self).fit(('r61-actual',s),self.f12['fit'],B[act],a,200.)[0]"),
        ("self.f12['fit'](B[pos],(y[pos].argmax(1)==s).astype('f4'),reg=200.)","tl_cache(self).fit(('r61-virtual',s),self.f12['fit'],B[pos],(y[pos].argmax(1)==s).astype('f4'),200.)[0]")
    ])
    counter_install()
    print('Exact R99/R61 matured-prior cache, seven-state solve reuse and native closed-branch cache installed',flush=True)
