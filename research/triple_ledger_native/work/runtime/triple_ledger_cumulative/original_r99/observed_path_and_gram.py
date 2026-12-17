"""Connect original V21 observed-side path learners and R99 historical-Gram
interfaces without fitting or activating authority. Unknown data stay unknown.
"""
from pathlib import Path
import argparse, inspect, json
import numpy as np
from scipy.linalg import solve
from native_training import NativeTraining, BOOKS, EDGES
from training_contract import original, sha
from augment_original_bank import Q
from ln_source_contracts import extract
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'route_connection/source'

def v21_env():
    from sklearn.cluster import MiniBatchKMeans
    from sklearn.ensemble import ExtraTreesRegressor
    return original(21,['payload','fit_mix','fit_forest','mix_pred','forest_pred'],extra={'MiniBatchKMeans':MiniBatchKMeans,'ExtraTreesRegressor':ExtraTreesRegressor})

def observed_payload(raw,side):
    # Only the observed side's original payload coordinates. The six-horizon
    # terminal coordinate denotes max observed THROUGH SETTLEMENT, never a 30s
    # counterfactual. The paired classes and superiority labels are omitted.
    y=np.full((len(raw),24),np.nan,'f4');y[:,12*side:12*side+12]=raw
    cols=np.r_[6*side:6*side+6,12+2*side:14+2*side,16+side,24+side,26+side,28+side,30+side]
    v=v21_env()['payload'](y)[:,cols];return np.ascontiguousarray(v),cols

def fit_actual_forest(X,raw,payload,side,seed):
    # Original forest accesses only the selected side of the 24 path columns.
    # No fabricated opposite-side label is ever supplied to its targets or
    # leaf tables. Both the original split and empirical leaf shrinkage stay.
    y=np.full((len(raw),24),np.nan,'f4');y[:,12*side:12*side+12]=raw
    return v21_env()['fit_forest'](X,y,payload,side,seed)

def fit_actual_mixture(X,payload,seed,n):return v21_env()['fit_mix'](X,payload,seed,n)

def actual_paths(c,q,contract_dir,cutoff):
    with np.load(Path(contract_dir)/'native_morphology_evidence.npz') as evidence: m=evidence['signed_extrema_cents']
    h=np.array([1000,3000,5000,10000,20000]);hidx=np.array([0,1,2,3,5]);t=q['t'];e=c.outcomes
    records=[];checks=0
    for i,f in enumerate(c.fill):
        s=int(c.side[i]);a=e[i,0,s,0];exit_=int(a[10]);mt=int(a[8]);duration=t[exit_]-t[f]
        if not a[7] or mt>=cutoff or duration<20000 or np.diff(t[f:exit_+1]).max(initial=0)>2000:continue
        ord_=np.arange(f+1,exit_+1);p=(q['b'][ord_].astype('i8')-int(q['a'][f])-2) if s==0 else (int(q['b'][f])-q['a'][ord_].astype('i8')-2);times=t[ord_]-t[f];assert p[-1]==a[9]
        maxima=[]
        for k,horizon in zip(hidx,h):
            use=times<=horizon
            if not use.any():break
            maximum=p[use].max();assert maximum==m[i,0,s,k,0];maxima.append(maximum);checks+=1
        if len(maxima)!=5:continue
        kmax=int(p.argmax());first=lambda lev:float(times[np.flatnonzero(p>lev)[0]]) if np.any(p>lev) else 31000.
        # Retain exact original arithmetic on the observed path; terminal max
        # is explicitly through settlement and duration is a separate field.
        raw=np.r_[maxima,p.max(),first(0)/31000.,first(20)/31000.,times[kmax]/30000.,min(0,p[:kmax+1].min()),(p>0).mean(),min(0,p.min())]
        records.append((i,int(c.rows[i]),int(f)-1,mt,s,duration,int(a[9]),raw))
    return records,checks

def actual_v21(c,q,contract_dir,cutoff,out):
    import joblib
    ev=v21_env();records,checks=actual_paths(c,q,contract_dir,cutoff);bank=ROOT/'advanced_sources/advisers/original/AOVL30_v21/model7.joblib';old=joblib.load(bank);out=Path(out);out.mkdir(parents=True,exist_ok=True);report={};paired=[0]*6
    for s,tag in enumerate(('buy','sell')):
        rr=[r for r in records if r[4]==s];idx=np.array([r[0] for r in rr]);rows=np.array([r[1] for r in rr]);clock=np.array([r[2] for r in rr]);mt=np.array([r[3] for r in rr]);dur=np.array([r[5] for r in rr]);cash=np.array([r[6] for r in rr]);raw=np.array([r[7] for r in rr],'f4');assert len(rows)>180 and np.all(clock<mt) and np.all(mt<cutoff)
        payload,cols=observed_payload(raw,s);assert np.isfinite(payload).all() and np.isfinite(raw).all()
        # Invariance proof: altering the unseen side of a fixture cannot alter
        # the selected-side payload. Only the known side is used by fit_forest.
        z=np.zeros((len(raw),24),'f4');z[:,12*s:12*s+12]=raw;assert np.array_equal(ev['payload'](z)[:,cols],payload)
        bindings=[];preds=0
        for k,name,seed,n in [(0,'duration',21107,64),(1,'joint',21207,96),(2+s,tag,21307+100*s,None)]:
            X=np.load(Path(contract_dir)/('v21_'+name+'.npy'),mmap_mode='r')[rows];assert np.isfinite(X).all()
            if n is not None:
                # Original model predictions are only a frozen arithmetic
                # witness; do not use the 30s model as the new observed model.
                inspect.signature(fit_actual_mixture).bind(X,payload,seed,n);p=ev['mix_pred'](X,old[k])
            else:inspect.signature(fit_actual_forest).bind(X,raw,payload,s,seed);p=ev['forest_pred'](X,old[k])
            assert p.shape==(len(rows),32) and np.isfinite(p).all();preds+=len(p)*len(cols);bindings.append(dict(name=name,features=X.shape[1],targets=len(cols),source='original V21 mixture/forest; actual observed selected-side payload'))
        for k,(teacher,recipient) in enumerate(EDGES):
            if teacher!=0 and recipient!=0:continue
            other=recipient if teacher==0 else teacher;e=c.outcomes[idx,other,:,2];ok=(e[...,7]>0)&(e[...,8]<cutoff);paired[k]+=int(ok.sum())
        np.savez_compressed(out/f'actual_v21_{tag}.npz',rows=rows,clock=clock,maturity=mt,duration_ms=dur,realized_cents=cash,observed_original_side_coordinates=raw,payload=payload,payload_indices=cols)
        report[tag]=dict(rows=len(rows),bindings=bindings,frozen_coordinate_checks=preds,actual_30s_targets=0,observed_duration_range=[int(dur.min()),int(dur.max())]);print('V21',tag,len(rows),flush=True)
    return dict(books=report,observed_path_coordinate_checks=checks,actual_peer_evidence=paired,bindings=6,source_bank_sha256=sha(bank),label_domain='observed path through actual settlement; fixed 30s and paired opposite-side targets not fabricated; realized cash separately retained',fit_executed=False)

def original_gram():
    return extract(SRC/'run.py',('residual',),{'np':np})['residual']
def restore_prior(X,Y,W,reg):
    """Original historical normal-equation witness; requires original sampled
    prior history and its exact frozen coefficients. No surrogate matrix."""
    return extract(SRC/'training_geometry.py',('normal',),{'np':np,'solve':solve})['normal'](X,Y,reg,W)

def gram_forecast(B,W,x,records,targets,prior_inverse,prior_training_end_ms,decision_ms):
    if prior_training_end_ms>=decision_ms:raise ValueError('prior uses current/future observations')
    if prior_inverse is None:raise ValueError('source-qualified historical Gram is missing')
    G=np.asarray(prior_inverse,'f8');W=np.asarray(W)
    if G.shape!=(B.shape[1],B.shape[1]) or W.shape[0]!=B.shape[1] or not np.isfinite(G).all() or not np.allclose(G,G.T,atol=1e-8):raise ValueError('invalid historical prior')
    return original_gram()(B,W,x,records,targets,G)

class NativeGramBook:
    """Exact original matured 120s inputs, independently retained per book.
    The immutable frozen prior and its recovered inverse are supplied only
    during authorized learning; this class cannot modify the trading router.
    """
    def __init__(self,B,fills,quote_time,rows,maturity,targets,cutoff):
        self.B=B;self.fills=fills;self.t=quote_time;self.rows=rows;self.maturity=maturity;self.targets=targets;self.cutoff=cutoff
        assert len(B)==len(fills) and len(rows)==len(maturity)==len(targets) and np.all(np.diff(rows)>0) and np.all(maturity<cutoff)
    def window(self,j):
        d=int(self.fills[j])-1
        if not 0<=d<self.cutoff:raise ValueError('decision outside observed frontier')
        now=self.t[d];use=(self.maturity<d)&(self.t[self.fills[self.rows]]>now-120000)&(self.rows<j)
        return self.rows[use],self.targets[use]
    def forecast(self,j,W,prior_inverse,prior_training_end_ms):
        rows,targets=self.window(j);return gram_forecast(self.B,W,self.B[j],rows,targets,prior_inverse,prior_training_end_ms,int(self.t[self.fills[j]-1]))

def gram_inputs(c,q,contracts,union,cutoff,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);u=np.load(union);assert np.array_equal(u['f'][:c.n],c.fills);assert np.array_equal(u['x'][:c.n],c.field('v16_nonlinear_policy_source'))
    rng=np.random.default_rng(1624);env=extract(SRC/'original_r99_research.py',('basis','fit','statefeat'),dict(np=np,solve=solve,A=rng.normal(0,.15,(158,48)).astype('f4'),phase=rng.uniform(-np.pi,np.pi,48).astype('f4')));a={'x':u['x'][:c.n],'mask':u['mask'][:c.n]};e=c.outcomes;t=q['t'];records=[]
    for s in (0,1):
        B=env['basis'](a,s);assert B.shape==(c.n,239);assert np.array_equal(B,np.load(Path(contracts)/f'v16_side{s}.npy'))
        # Three independent books, with exactly original realized/unique
        # virtual membership targets. All samples refer to the same anchors.
        for b in (0,1,2):
            if b==0:
                z=e[:,0,s,0];ix=np.flatnonzero((c.side==s)&(z[:,7]>0)&(z[:,8]<cutoff));mt=z[ix,8];cash=z[ix,9];Y=np.column_stack([cash/100.,cash>0]).astype('f4')
            else:
                z=e[:,b,:,2];cash=z[:,:,9];value=cash if b==1 else -cash;valid=(z[:,:,7]>0).all(1)&(z[:,:,8]<cutoff).all(1)&(value.max(1)>0)&(value[:,0]!=value[:,1]);ix=np.flatnonzero(valid);mt=z[ix,:,8].max(1);Y=(value[ix].argmax(1)==s).astype('f4')[:,None]
                assert np.array_equal(Y[:,0],z[ix,s,13]),(b,s)
            rows=c.rows[ix];clock=c.fill[ix]-1;assert np.all(clock<mt) and np.all(mt<cutoff);X=B[rows];assert np.isfinite(X).all();inspect.signature(env['fit']).bind(X,Y,220)
            # Enumerate original 120s maturity windows on actual source quotes.
            # The current frontier never reads any not-yet-observed outcome.
            book=NativeGramBook(B,c.fills,t,rows,mt,Y,cutoff);windows=0;maxwindow=0;eligible=0
            for j in np.arange(0,np.searchsorted(c.fills,cutoff),17):
                d=int(c.fills[j]-1);now=t[d];valid=(mt<d)&(t[c.fill[ix]]>now-120000)&(rows<j);cnt=int(valid.sum());rr,yy=book.window(j);assert np.array_equal(rr,rows[valid]) and np.array_equal(yy,Y[valid]);windows+=1;eligible+=cnt;maxwindow=max(cnt,maxwindow)
                assert np.all(mt[valid]<d)
            np.savez_compressed(out/f'r99_{BOOKS[b]}_{s}.npz',rows=rows,clock=clock,maturity=mt,targets=Y)
            records.append(dict(book=BOOKS[b],side=s,rows=len(rows),features=239,target_width=Y.shape[1],tested_windows=windows,eligible_records=eligible,max_window=maxwindow))
        print('R99 basis',s,'exact',flush=True)
    # The matrix assets themselves are not in the current source archive. The
    # exact historical normal-equation and Woodbury functions are wired, but
    # no replacement identity/rolling prior is installed. Do not authorize
    # the original authority callback with an invented historical Gram.
    return dict(bindings=records,exact_basis_comparison=True,history_prior_available=False,source_normal_equations=str((SRC/'training_geometry.py').relative_to(ROOT)),source_update=str((SRC/'run.py').relative_to(ROOT)),update_executed=False,fit_executed=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('bank');p.add_argument('native');p.add_argument('quotes');p.add_argument('contracts');p.add_argument('union');p.add_argument('output');p.add_argument('--cutoff',type=int);a=p.parse_args();c=NativeTraining(a.bank,a.native);q=np.memmap(a.quotes,Q,'r');cut=a.cutoff or c.cutoff;assert 0<cut<=c.cutoff;out=Path(a.output);out.mkdir(parents=True,exist_ok=True);r=dict(cutoff=cut,v21=actual_v21(c,q,a.contracts,cut,out),r99=gram_inputs(c,q,a.contracts,a.union,cut,out));(out/'receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
