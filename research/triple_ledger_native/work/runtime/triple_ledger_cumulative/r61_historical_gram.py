"""Immutable original R61 priors and guarded calibration input readiness.
No residual invocation, new model fit, or calibration execution.
"""
import inspect,json
from functools import lru_cache
from dataclasses import dataclass
import numpy as np
from r99_gram_connection import ROOT,digest
from v12_book_inputs import ro
from v9_source import load
from r61_mode5_connection import calibration_arguments

@dataclass(frozen=True)
class R61Prior:
    mode:int;month:int;role:str;side:int;training_end_ms:int;weights:np.ndarray;inverse:np.ndarray

class R61HistoricalGram:
    def __init__(self,root=ROOT):
        self.root=root;d=json.loads((root/'r61_historical_gram_receipt.json').read_text())
        if d['status']!='PASS_ORIGINAL_R61_HISTORICAL_GRAM' or d['qualified']!=64 or any(d[k] for k in ('fit_executed','update_executed','authority_changed')):raise ValueError('unqualified historical bank')
        for p,key in [('v12_original_source_windows_receipt.json','source_receipt_sha256'),('v12_original_sample_identities.npz','sample_identities_sha256')]:
            if digest(root/p)!=d[key]:raise ValueError('source/sample identity mismatch')
        self.records={(r['mode'],r['month']):r for r in d['reports']}
        self.signature=inspect.signature(load(root/'original_r99/run.py',{'residual'})['residual'])
        self.calibration_signature=inspect.signature(load(root/'original_r99/loss_mode5.py',{'calibrate_prior_loss'})['calibrate_prior_loss'])
    @lru_cache(maxsize=16)
    def bank(self,mode,month):
        if (mode,month) not in self.records:raise ValueError('no original prior for month/schedule')
        r=self.records[mode,month];p=self.root/'original_v12'/f'heads_{mode}_{month}.npz';g=self.root/'original_r99/r61_historical_gram'/f'geometry_r61_{mode}_{month}.npz'
        if not r['qualified'] or max(r['coefficient_residual'].values())>=2e-4 or digest(p)!=r['head_sha256'] or digest(g)!=r['geometry_sha256']:raise ValueError('historical bank hash/qualification')
        out={}
        with np.load(p,allow_pickle=False) as w,np.load(g,allow_pickle=False) as z:
            for s in (0,1):
                for role in ('actual','virtual'):
                    k=f'{s}_{role}';A=w[k];G=z[k]
                    if A.shape!=((161,3) if role=='actual' else (161,)) or G.shape!=(161,161) or not np.isfinite(A).all() or not np.isfinite(G).all() or not np.allclose(G,G.T,rtol=0,atol=1e-8):raise ValueError('original R61 matrix shape')
                    np.linalg.cholesky(G);out[s,role]=R61Prior(mode,month,role,s,r['training_end_ms'],ro(A),ro(G))
        return out
    def prior(self,mode,month,role,side,decision_ms):
        if role not in ('actual','virtual') or side not in (0,1):raise ValueError('no inherited prior for loss or unknown role')
        a=self.bank(mode,month)[side,role]
        if np.datetime64(int(decision_ms),'ms').astype('datetime64[M]')!=np.datetime64(f'2026-{month:02d}','M') or a.training_end_ms>=decision_ms:raise ValueError('prior clock violation')
        return a
    def bind(self,prior,X,x,Y):
        if X.ndim!=2 or X.shape[1]!=161 or x.shape!=(161,) or Y.shape!=((len(X),3) if prior.role=='actual' else (len(X),)) or not all(np.isfinite(a).all() for a in (X,x,Y)):raise ValueError('R61 original residual shape')
        return self.signature.bind(ro(X),prior.weights,ro(x),ro(np.arange(len(X))),ro(Y),prior.inverse)
    def historical_mode5(self,decision_ms):
        # July held-out prediction bank is a separate historical witness;
        # it must not be made available to an earlier month.
        args=calibration_arguments(self.root)
        if int(decision_ms)<int(args[-1]):raise ValueError('July prior unavailable at this decision clock')
        return self.calibration_signature.bind(*map(ro,args))

class R61NativeConsumer:
    """R61's original competing heads, receiving the same authenticated native
    monthly histories as V12. Reference probes, settlements, virtual extremes
    and incoming teachers are different domains. No model fit or route change.
    """
    SIDES=tuple((b,s) for b in range(3) for s in range(2))
    def __init__(self,history):
        self.history=history
        self.original=history.math.r
        self.grade=load(ROOT/'original_r99/original_r61_research.py',{'stats'})['stats']
        self.priors=R61HistoricalGram()
        self.residual=load(ROOT/'original_r99/run.py',{'residual'})['residual']
        self.loss_calibration=load(ROOT/'original_r99/loss_mode5.py',{'calibrate_prior_loss'},dict(_env={'calc':self.original['calc']}))['calibrate_prior_loss']
    def prepare(self,month,query_ms,recipient,*,diagnostic=False):
        if recipient not in self.SIDES:raise ValueError('R61 recipient')
        result={}
        for teacher in [recipient,*[t for t in self.SIDES if t[0]!=recipient[0]]]:
            jobs=self.history.fit_jobs(month,query_ms,*teacher,None if teacher==recipient else recipient,diagnostic)
            # Original R61 heads only; R63/R64 remain in the existing V12 consumer.
            result[teacher]={k:v for k,v in jobs.items() if k=='actual_settlement' or k in ('strict_global','strict_unique') or k.startswith('strict_local_')}
        return dict(recipient=recipient,month=month,query_ms=query_ms,own=result[recipient],incoming={k:v for k,v in result.items() if k!=recipient},score=self.original['scorepack'],calibration=self.original['calc'],loss_calibration=self.loss_calibration,apply=self.original['apply'],grade=self.grade,adaptive=self.original['adaptive'],residual=self.residual,fit=self.history.fit,fit_called=False,diagnostic=diagnostic)
    def reference_jobs(self,connection,month,query_ms,mode,teacher):
        # The original sampled reference population is not replaced by the
        # native selected trades. Preserve source-specific sample selection.
        b,s=teacher
        jobs=connection.source_jobs(month,query_ms,mode,b,s)
        return {k:v for k,v in jobs.items() if k not in ('path','exclusive')}
    def residual_arguments(self,mode,month,recipient,teacher,decision_ms,x,*,diagnostic=False):
        """Bind exact inherited 120s causal residual with native receiver rows.
        No inherited Profit prior may be used for a Loss recipient or teacher.
        A new independent Loss bank requires separate fitting authorization.
        """
        if recipient not in self.SIDES or teacher not in self.SIDES or (recipient[0]==teacher[0] and recipient!=teacher):raise ValueError('R61 recipient/teacher')
        if recipient[0]==2 or teacher[0]==2:raise ValueError('independent Loss residual prior not fitted')
        meta,d=self.history.months[month]
        if not diagnostic and not meta['complete_month']:raise ValueError('prefix diagnostic only')
        if decision_ms>meta['frontier_ms']:raise ValueError('R61 query beyond observed frontier')
        b,s=recipient;key=f'own_{b}_{s}';e=d[key+'_evidence'];ctx=d[key+'_context'];rd=d[key+'_ready_ms']
        X=d[key+'_basis'];Y=d[key+'_target'];
        if not len(e):return None
        take=(ctx[:,3]>decision_ms-120000)&(ctx[:,3]<decision_ms)&(rd<decision_ms)
        if teacher!=recipient:
            p=f'pair_{b}_{s}_{teacher[0]}_{teacher[1]}';ready=dict(zip(d[p].tolist(),d[p+'_ready_ms'].tolist()));take&=np.array([int(i) in ready and ready[int(i)]<decision_ms for i in e[:,0]])
        if b==1:
            cash=d[key+'_paired_cash'];take&=(cash.max(1)>0)&(cash[:,0]!=cash[:,1]);Y=(cash.argmax(1)==s).astype('f4')
        if not take.any():return None
        prior=self.priors.prior(mode,month,'actual' if b==0 else 'virtual',s,decision_ms)
        return self.priors.bind(prior,X[take],np.asarray(x,'f4'),Y[take])
    def calibration_arguments(self,history,forecasts,registry,cutoff_ms):
        """Original competing calibration from independent, earlier book
        predictions, never frozen diagnostic forecasts or invented Actual pairs.
        """
        if history['book'] not in (1,2):raise ValueError('Actual opposite side unobserved')
        ids=history['ids'];n=len(ids);sc=np.empty((n,4),'f4');ends=np.empty(n,'i8')
        for side in (0,1):
            k=history['S']==side
            if not k.any():continue
            f=forecasts[side];model=registry[f['model_sha256']]
            identity=(history['book'],side,history['mode'],tuple(history['recipient']))
            if f['domain']!='book_out_of_fit' or model['domain']!=f['domain'] or tuple(f['identity'])!=identity or tuple(model['identity'])!=identity or model['fit_through_ms']!=f['fit_through_ms']:raise ValueError('R61 independent forecast provenance')
            if not np.array_equal(f['ids'],ids[k]) or not np.array_equal(f['decision_ms'],history['decision_ms'][k]) or f['fit_through_ms']>=history['decision_ms'][k].min() or f['contrasts'].shape!=(int(k.sum()),4) or not np.isfinite(f['contrasts']).all():raise ValueError('R61 forecast identity/clock')
            sc[k]=f['contrasts'];ends[k]=f['fit_through_ms']
        if np.any(history['ready']>=cutoff_ms) or np.any(history['decision_ms']+32000>=cutoff_ms):raise ValueError('R61 calibration clock')
        if history['book']==2:return inspect.signature(self.loss_calibration).bind(history['Y'],history['V'],history['G'],history['S'],sc,history['decision_ms'],history['ready'],ends,cutoff_ms)
        return inspect.signature(self.original['calc']).bind((history['Y'],history['V'],history['G'],history['S'],sc),(0,1),(0,1,2,3))
    def receipt(self,month,query_ms):
        rows=[]
        for r in self.SIDES:
            a=self.prepare(month,query_ms,r,diagnostic=True)
            for t,j in [(r,a['own']),*a['incoming'].items()]:
                rows.append(dict(recipient=r,teacher=t,heads={k:len(v.arguments['z']) for k,v in j.items()}))
        return dict(recipient_connections=rows,independent_recipients=len(self.SIDES),native_job_bindings=sum(len(r['heads']) for r in rows),original_gram_heads=64,fit_called=False,authority_changed=False)
