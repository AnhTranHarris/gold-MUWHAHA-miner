"""Reconnect original R99/R61 advisers to original native persistence specialist.
Only January cold-start lacks pinned priors. Fit original source model roles
on the native matured book evidence, with original penalties and 120s residual.
No new predictor, opportunity schedule, retrospective orders or loss veto.
"""
import ctypes as C
from collections import Counter
import numpy as np
from scipy.linalg import solve
from inherited_dual_entry.forward_entry import ForwardEntryBank, FRAME
from r99_book_connection import ORIGINS
from v9_source import load
from v16_source import ROOT,RATE

class RestoredEntryBank(ForwardEntryBank):
    def __init__(self,*args,port,mode=13,weight=4.,source_complete=False,source_separate=False,**kw):
        self.port=port;self.entry_mode=mode;self.weight=weight;self.source_complete=source_complete;self.source_separate=source_separate;self.stats=Counter();self.decisions=[]
        # Substitute only the mode argument at the existing initialization.
        # Bind peers after the original specialist has its correct mode.
        import inherited_dual_entry.forward_entry as mod
        original_bind=mod.bind
        def bind(lib,name,types,*a,**kw):
            fn=original_bind(lib,name,types,*a,**kw)
            if name=='sp43_init':return lambda h,ignored,*ptrs:fn(h,mode,*ptrs)
            return fn
        try:
            mod.bind=bind
            super().__init__(*args,**kw)
        finally:mod.bind=original_bind
        self.f12=load(ROOT/'original_v12/research.py',{'basis','fit','targ','quality','adv','scorepack'},dict(solve=solve))
        self.v12geom={}
        self.last=np.full(2,-1,'i8')
    def _predict(self,c,origin,role,state,now):
        b,s=c.lane_identity(origin)
        lane=c.lane(1,origin,now);ix,X,Y=lane['rows'][role]
        if len(ix)<4:return None
        ready=c.ready[b,ix,s]
        if role=='direct':
            _,_,_,_,branch,*_=c.source_book(1,b,now)
            ready=np.maximum(ready,branch[ix])
        assert np.all(ready<now) and np.all(ix<len(c.d)-1)
        # Exactly original own/peer target, original nonlinear basis, original
        # regularization and residual solver. Separate earlier prior from the
        # current 120s window, avoiding duplicate observations.
        recent=ready>now-120000 if role=='direct' else c.t[ix]>now-120000
        prior=~recent
        if prior.sum()<4:return None
        x=c.native_basis[s][-1]
        if role=='direct':x=c.math.r['statefeat'](np.repeat(x[None,:],7,axis=0),np.arange(7))
        reg=180 if role=='direct' else 220
        W=c.math.r['fit'](X[prior],Y[prior],reg)
        G=(X[prior].T@X[prior]).astype('f8');G.flat[::len(G)+1]+=reg;G[0,0]-=reg-1
        # When new matured evidence exists, use the inherited exact Woodbury
        # update against its matching prior Gram; otherwise ordinary forecast.
        if recent.any():
            inv=solve(G,np.eye(len(G)),assume_a='pos')
            z=X[recent]
            v=np.stack([c.math.residual(z,W,xx,np.arange(len(z)),Y[recent],inv) for xx in x]) if role=='direct' else c.math.residual(z,W,x,np.arange(len(z)),Y[recent],inv)
            self.stats['r99_residual_calls']+=1
        else:v=x@W
        self.stats[f'r99_{b}_{s}_{role}']+=1
        return np.asarray(v,'f8')
    def _source_direct(self,c,now):
        """Original V16 policy_research.record direct-target contract uses
        all native offers, not only actual fills. Its existing source teacher
        has already matured paired path outcomes for those offers.
        """
        rows=self.v16.rows;a,Z=self.v16.arrays()
        mature=np.array([r['mature'] for r in rows],bool)
        end=np.searchsorted(c.dt,c.dt+90000,side='right')
        bad=np.r_[0,np.cumsum(~mature)]
        ok=(c.dt+125000<now)&(bad[end]==bad[np.arange(len(rows))])&(c.t-c.dt<=2000)
        if ok.sum()<4:return None
        # Original compiled fixed/branch counter and same four policy targets.
        # No current/unreceived market outcomes enter eligible branches.
        branch=self.v16.branch(1,a,Z,1);co=branch[:,5:9];st=branch[:,9].astype('i4')
        ix=np.flatnonzero(ok&(st>=0));self.stats['original_direct_training_max']=max(self.stats['original_direct_training_max'],len(ix))
        if len(ix)<4:return None
        v=a['y'][:,0]>0;y=a['y'][:,1:3].astype('f4');known=np.where(v[:,None],y,0)/100.;wins=v[:,None]&(y>0)
        recent=c.dt[ix]+125000>now-120000
        if (~recent).sum()<4:return None
        result=[]
        for s in (0,1):
            X=c.math.r['statefeat'](c.native_basis[s][ix],st[ix]);Y=np.column_stack([known[ix,s]-co[ix,0]/100,wins[ix,s].astype('f4')-co[ix,1],1-co[ix,2],(~v[ix]).astype('f4')-co[ix,3]]).astype('f4')
            x=c.math.r['statefeat'](np.repeat(c.native_basis[s][-1:],7,axis=0),np.arange(7))
            prior=~recent;W=c.math.r['fit'](X[prior],Y[prior],180)
            if recent.any():
                G=(X[prior].T@X[prior]).astype('f8');G.flat[::len(G)+1]+=180;G[0,0]-=179
                inv=solve(G,np.eye(len(G)),assume_a='pos');z=X[recent]
                pred=np.stack([c.math.residual(z,W,tgt,np.arange(len(z)),Y[recent],inv) for tgt in x])
            else:pred=x@W
            result.append(pred)
        self.stats['original_all_offer_direct_surfaces']+=1
        return result
    def _v12(self,c,d):
        row=self.v12.rows.get(d)
        if row is None:return None
        g=int(row['g']);assert int(row['decision'])==d
        if not 0<=g<4:return None
        x=np.asarray(row['x'],'f4')
        basis=[self.f12['basis'](x[:160].reshape(1,2,80),x[160:220][None,:],np.array([g]),s)[0] for s in (0,1)]
        self.v12geom[d]=(g,basis)
        ix=np.array([i for i,dd in enumerate(c.d[:-1]) if int(dd) in self.v12geom],dtype='i8')
        if len(ix)<4:return None
        pair=(c.known[1,ix,:]>0).all(1)
        if pair.sum()<4:return None
        frames=[self.v12geom[int(c.d[i])] for i in ix];groups=np.array([v[0] for v in frames]);y=c.cash[1,ix]
        pos=pair&(y.max(1)>0)&(y[:,0]!=y[:,1])
        if pos.sum()<4:return None
        pred=[]
        for s in (0,1):
            B=np.stack([v[1][s] for v in frames]);act=c.known[0,ix,s]>0
            if act.sum()<4:return None
            probe_B=B[pair];probe_Y=y[pair];probe_G=groups[pair]
            if self.source_complete:
                labels=[(int(dd),self.v12.rows[int(dd)]) for dd in c.d[:-1] if int(dd) in self.v12geom and self.v12.rows[int(dd)]['label'] is not None and int(self.v12.rows[int(dd)]['teacher'])<d and self.v12.rows[int(dd)]['label'][0]>0]
                if len(labels)>=4:
                    probe_B=np.stack([self.v12geom[dd][1][s] for dd,_ in labels]);probe_Y=np.stack([r['label'][1:3] for _,r in labels]);probe_G=np.array([r['g'] for _,r in labels]);self.stats['original_r61_source_max']=max(self.stats['original_r61_source_max'],len(labels))
            w=self.f12['fit'](probe_B,self.f12['targ'](probe_Y,s));p=basis[s]@w
            local=w
            sub=probe_G==g
            if sub.sum()>500:local=self.f12['fit'](probe_B[sub],self.f12['targ'](probe_Y[sub],s),reg=180.)
            lp=.45*p+.55*(basis[s]@local)
            v=c.cash[0,ix,s][act];a=np.column_stack([v>0,np.arcsinh(v/100.),v>20]).astype('f4')
            ap=basis[s]@self.f12['fit'](B[act],a,reg=200.)
            vp=np.clip(basis[s]@self.f12['fit'](B[pos],(y[pos].argmax(1)==s).astype('f4'),reg=200.),0,1)
            pred.append((p[None,:],lp[None,:],ap[None,:],np.array([vp])))
        self.stats['r61_adviser_packets']+=1
        return self.f12['scorepack'](pred)[0][0],pred
    def receive(self,k,j,d,t,state,p):
        try:
            ok=super().receive(k,j,d,t,state,p)
            if not ok:return 0
            # Do not override qualified frozen families. Work on the actual
            # missing connection in this January fold only.
            if self.month!=1:return 1
            c,_,_=self.port.current_connection()
            assert c.d[-1]==d and c.dt[-1]==t
            # Preserve original three-slot state clock used by R99/R61 source
            # advisers even though the separate QC account has one slot.
            free=np.flatnonzero(self.slots<t);n=len(free);remain=min((int(x-t) for x in self.slots if x>=t),default=2**63-1)
            st=-1 if n==0 else 6 if n==3 else (n-1)*3+(0 if remain<5000 else 1 if remain<15000 else 2)
            if n and int(self.v16.rows[-1]['original_policy_out'][28])>=0:self.slots[free[0]]=int(self.v16.rows[-1]['t'])+30000
            # Build current actual, Profit, Loss heads in independent book
            # domains. Loss values are retained but never receive entry authority.
            frame=self.frames[k];vals=frame['value'];valid=frame['valid']
            pred={}
            for b in (0,1,2):
                for s in (0,1):
                    origin=((b,s,-1,0),'own')
                    for role in ('economic','orientation') if b!=0 else ('economic',):
                        v=self._predict(c,origin,role,6,t);pred[b,s,role]=v
                        if v is not None:
                            col=0 if role=='economic' else 2
                            vals[b,s,col:col+len(v)]=np.clip(v,0,1) if role=='orientation' else v
                            valid[b,s,col:col+len(v)]=1
                    v=self._predict(c,origin,'direct',None,t)
                    if v is not None:vals[b,s,3:31]=v.ravel();valid[b,s,3:31]=1
            original=None
            if self.source_complete:
                original=self._source_direct(c,t)
                if original is not None and not self.source_separate:
                    for s,v in enumerate(original):
                        # Original shared direct-source forecast is separate
                        # from independently retained native book predictions.
                        for b in (0,1):vals[b,s,3:31]=v.ravel();valid[b,s,3:31]=1
            # Publish original source adviser arithmetic to native specialist.
            # Actual and profit remain separate; if direct head support is
            # missing, preserve individual available specialist channels.
            a=self.advice[k];a[:,3]=2*int(self.v16.rows[-1]['p'][1])-1 if self.v16.rows[-1]['p'][1]>=0 else 0
            if valid[0,:,:2].all():
                ac=vals[0,:,:2];a[:,1]=.65*(np.clip(ac[1,1],0,1)-np.clip(ac[0,1],0,1))+.35*np.tanh(ac[1,0]-ac[0,0])
            if valid[1,:,2].all():a[:,2]=vals[1,1,2]-vals[1,0,2]
            for z in range(7):
                if valid[0,:,3+4*z:7+4*z].all():
                    dr=vals[0,:,3+4*z:7+4*z];quality=dr[:,0]+4*(dr[:,1]-RATE[1]*dr[:,2])-.15*dr[:,3];a[z,0]=np.tanh(quality[1]-quality[0])
                    if valid[0,:,:2].all() and valid[1,:,2].all():
                        ac=vals[0,:,:2];vp=vals[1,:,2]
                        score=quality+.25*(np.clip(ac[:,1],0,1)-RATE[1])+.10*np.clip(ac[:,0],-2,8)+.20*(vp-.5)
                        vals[0,:,31+z]=score;valid[0,:,31+z]=1
                        # explicit existing research weight, not substituted source
                        weighted=score+(self.weight-.20)*(vp-.5)
                        a[z,4]=np.tanh(weighted[1]-weighted[0])
            if original is not None and self.source_separate:
                # Native per-book direct fields and weighted R99 adviser 4
                # stay available; original full-offer direct source is the
                # exact original advisor 0, never a replacement book label.
                for z in range(7):
                    dr=np.stack([v[z] for v in original]);quality=dr[:,0]+4*(dr[:,1]-RATE[1]*dr[:,2])-.15*dr[:,3]
                    a[z,0]=np.tanh(quality[1]-quality[0])
                self.stats['separate_original_and_book_direct']+=1
            r61=self._v12(c,d)
            vrow=self.v12.rows.get(d)
            if vrow is not None:self.groups[k]=int(vrow['g'])
            if r61 is not None:
                contrast,heads=r61;a[:,5:]=contrast
                for s,(probe,local,actual,virtual) in enumerate(heads):
                    for b in (0,1):
                        for col,v in [(38,probe.ravel()),(43,local.ravel()),(52,contrast)]:
                            vals[b,s,col:col+len(v)]=v;valid[b,s,col:col+len(v)]=1
                    vals[0,s,48:51]=actual.ravel();valid[0,s,48:51]=1
                    vals[1,s,51]=virtual[0];valid[1,s,51]=1
            # Native specialist must run on every valid source row; NaN masks
            # retain unsupported adviser roles without inferring zero.
            self.states[k]=st
            self.stats['native_specialist_packets']+=1
            self.stats['any_predictive_adviser']+=int(np.isfinite(a[:,[0,1,2,4,5,6,7,8]]).any())
            self.stats['full_r99_surface']+=int(valid[0,:,31:38].all() and valid[1,:,2].all())
            C.memmove(p,self.frames[k:k+1].ctypes.data,FRAME.itemsize)
            return 1
        except Exception as e:
            import traceback;traceback.print_exc();self.error=repr(e);return 0
    def receipt(self,lib,h):
        r=super().receipt(lib,h);r.update(restored_mode=self.entry_mode,original_native_adviser_stats=dict(self.stats),native_specialist_authority=True,loss_entry_authority=0,online_original_fit=True,original_all_offer_source=self.source_complete,original_source_separate=self.source_separate)
        return r
