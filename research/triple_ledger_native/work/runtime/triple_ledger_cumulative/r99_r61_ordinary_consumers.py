"""Ordinary native pretraining consumers for the original R99 and R61.
Original policy reference, settled Actual cash, Profit and Loss targets retain
separate domains. No model fit, residual execution, or calibration is invoked.
"""
import inspect,json
import numpy as np
from r99_gram_connection import HistoricalGram,NativeRecipient,ROOT
from r61_historical_gram import R61HistoricalGram
from v12_book_inputs import api,ptr,ro,P,I,L,BookInputs
from v9_source import load
SIDES=tuple((b,s) for b in range(3) for s in range(2))
LANES=tuple((b,s,t,ts) for b,s in SIDES for t,ts in [(-1,0),*[(a,z) for a,z in SIDES if a!=b]])

def fit_job(sig,X,Y,reg):
    if X.ndim!=2 or Y.shape[0]!=len(X) or not len(X) or not np.isfinite(X).all() or not np.isfinite(Y).all():raise ValueError('invalid fit inputs')
    return sig.bind(ro(X),ro(Y),reg)

class OrdinaryConsumers:
    def __init__(self,lib,h,q,month,v16,v12,trade_ids):
        if hasattr(lib,'hg_aovl_v6_enable_source_state_replay'):raise ValueError('ordinary engine required')
        self.h,self.q,self.month,self.v16,self.v12=h,q,month,v16,v12
        self.history=HistoricalGram();self.r99=NativeRecipient(lib,self.history)
        self.v16_count=api(lib,'hg_aovl_v16_count',[P,I,I,I,I]);self.v16_read=api(lib,'hg_aovl_v16_read',[P,I,I,I,I,I,L,P,P,P,P,P,P])
        self.r61_read=api(lib,'hg_aovl_r61_evidence',[P,I,I,I,I,I,L,P,P,P]);self.count=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);self.book=BookInputs(lib,h,q,v12,trade_ids)
        self.fit99=inspect.signature(load(ROOT/'original_v16/research.py',{'fit'})['fit'])
        self.fit61=inspect.signature(load(ROOT/'original_r99/original_r61_research.py',{'fit'})['fit'])
        self.history61=R61HistoricalGram();self.cal61=self.history61.calibration_signature
        self.mode5_boundary=int(json.loads((ROOT/'r61_source_recovery_receipt.json').read_text())['original_boundary_ms'])
    def source_records(self,cutoff):
        h=self.h;m=np.empty(8,'i8');x=np.empty(790,'f8');o=np.empty(32,'i4');y=np.empty(5,'i4');p=np.empty(2,'i4');tg=np.empty(22,'f8');source={};lanes={};early=0
        for key in LANES:
            ids=set()
            for k in range(self.v16_count(h,*key)):
                args=(h,*key,k)
                if not self.v16_read(*args,cutoff,*map(ptr,(m,x,o,y,p,tg))):continue
                d=int(m[0]);assert 0<=d<m[1]<m[2]<=m[3]<cutoff and m[6]==self.month
                row=tuple(map(ro,(m,x,o,y,p,tg)));assert d not in ids;ids.add(d)
                if d in source:assert all(np.array_equal(a,b,equal_nan=True) for a,b in zip(source[d],row))
                else:source[d]=row
                assert not self.v16_read(*args,int(m[3]),*map(ptr,(m,x,o,y,p,tg)));early+=1
            lanes[key]=ids
        assert source and all(x==set(source) for x in lanes.values())
        return source,lanes,early
    def capture(self,cutoff):
        if not 0<cutoff<len(self.q):raise ValueError('frontier')
        q=self.q;h=self.h;source,source_lanes,early=self.source_records(cutoff)
        direct={};direct_jobs=[];prior_bindings=0
        # Exact original record formula; these four columns are reference
        # opportunity outcomes, not realized cash or destructive labels.
        for mode in (0,1):
            for s in (0,1):
                keys=[];features=[];targets=[]
                for d,(m,x,o,y,p,tg) in sorted(source.items()):
                    st=int(tg[11*mode+9]);co=tg[11*mode+5:11*mode+9].astype('f4');valid=y[0]>0
                    if st<0 or q['t'][m[1]]-q['t'][d]>2000:continue
                    basis=x[140+239*s:140+239*(s+1)].astype('f4')[None,:];X=self.v16.r['statefeat'](basis,np.array([st]))[0]
                    cash=np.float32(y[1+s])/np.float32(100) if valid else np.float32(0);Y=np.array([cash-co[0]/np.float32(100),np.float32(valid and y[1+s]>0)-co[1],1-co[2],np.float32(not valid)-co[3]],'f4')
                    assert X.shape==(318,) and np.isfinite(Y).all();keys.append(d);features.append(X);targets.append(Y)
                if not keys:continue
                X=np.stack(features);Y=np.stack(targets);job=fit_job(self.fit99,X,Y,180);direct[mode,s]=(ro(np.asarray(keys,'i8')),job)
                # Frozen direct-head prior with exact seven state features;
                # source forecast input is observed, not a retrospective label.
                query=self.v16.rows[-1];assert query['d']<cutoff
                B=query['x'][140+239*s:140+239*(s+1)].astype('f4')[None,:]
                if self.month>1:
                    prior=self.history.prior(mode,self.month,'direct',s,int(q['t'][cutoff]))
                    for state in range(7):
                        xx=self.v16.r['statefeat'](B,np.array([state]))[0];pred=xx@prior.weights;assert pred.shape==(4,) and np.isfinite(pred).all();prior_bindings+=1
                direct_jobs.append(dict(mode=mode,side=s,rows=len(X),width=318,targets=4,domain='original_reference_policy_counter'))
        book99={};book61={};pairs61={};r99_reads={};r61_reads={};prior_updates=0;mode5_packets={};loss_basis_checks=0;r61_residual={}
        mm=np.empty(13,'i8');xx=np.empty(161,'f4');yy=np.empty(2,'i4')
        # Choose a genuinely received source query after each native book's
        # maturity, not a latest-quote read followed by an earlier query.
        query_ord=np.array([r['d'] for r in self.v16.rows if r['d']<cutoff],'i8')
        assert len(query_ord)>0
        lane_read=self.book.lane
        lm=np.empty(14,'i8');lh=np.empty(300,'f8');lp0=np.empty(24,'f8');lr=np.empty(134,'f4')
        # R99 residual uses exact 120s received frontier and original frozen
        # basis. Do not substitute the corrected nine-source feature domain.
        for key in LANES:
            b,s,t,ts=key
            probes={int(query_ord[-1])}
            for k in range(self.count(h,*key)):
                if not lane_read(h,*key,k,cutoff,ptr(lm),ptr(lh),ptr(lp0),ptr(lr)):continue
                earliest=max(int(lm[5]),int(lm[10]),int(lm[1]))
                j=int(np.searchsorted(query_ord,earliest,side='right'))
                if j<len(query_ord):probes.add(int(query_ord[j]))
            for mode in (0,1):
                prior,rows=None,[];query=int(query_ord[-1])
                for query in sorted(probes,reverse=True):
                    prior,rows=self.r99.lane(h,q,mode,self.month,*key,query)
                    if rows:break
                r99_reads[mode,*key]=len(rows)
                if not rows:continue
                X=np.stack([r[1] for r in rows]);Y=np.stack([r[2] for r in rows]);book99[mode,*key]=(fit_job(self.fit99,X,Y,220),tuple(ro(r[3]) for r in rows))
                if prior is not None:
                    xq=self.v16.rows[self.v16.ids[query]]['x'][140+239*s:140+239*(s+1)].astype('f4');a=self.history.bind_update_arguments(prior,X,xq,Y);assert a.arguments['W'] is prior.weights;prior_updates+=1
            recv=[];teach=[];loss=[]
            for k in range(self.count(h,*key)):
                packet=self.book.read(*key,k,cutoff)
                if packet is None:continue
                r,peer=packet;recv.append(r)
                if peer is not None:teach.append(peer)
                if b==2 or t==2:
                    args=(h,*key,k);ok=self.r61_read(*args,cutoff,ptr(mm),ptr(xx),ptr(yy))
                    if ok:
                        meta=ro(mm);basis=ro(xx);worst=ro(yy);assert tuple(meta[6:10])==key and meta[3]<cutoff and meta[2]<meta[1]
                        np.testing.assert_array_equal(basis,r.basis);lp=r if b==2 else peer;assert lp is not None and int(lp.evidence[4])==2
                        np.testing.assert_array_equal(worst,lp.paired_cash);loss_basis_checks+=161
                        assert not self.r61_read(*args,int(meta[3]),ptr(mm),ptr(xx),ptr(yy));early+=1;loss.append((meta,basis,worst))
            r61_reads[key]=len(recv)
            if recv:
                X=np.stack([r.basis for r in recv]);Y=np.stack([r.target for r in recv]);jobs={'actual' if b==0 else 'probe':fit_job(self.fit61,X,Y,200 if b==0 else 100.)}
                if b!=0:
                    groups=np.array([r.context[1] for r in recv])
                    for g in range(4):
                        j=groups==g
                        if j.sum()>500:jobs[f'local{g}']=fit_job(self.fit61,X[j],Y[j],180.)
                    pair=np.stack([r.paired_cash for r in recv]);value=pair if b==1 else -pair;good=(value.max(1)>0)&(value[:,0]!=value[:,1])
                    if good.any():jobs['virtual']=fit_job(self.fit61,X[good],(value[good].argmax(1)==s).astype('f4'),200.)
                book61[key]=jobs
                if b in (0,1) and self.month>1:
                    # Separate matched Actual and positive-unique rows, with
                    # the original 120s recipient window at a real source query.
                    ready=np.array([max(int(r.evidence[8]),int(r.context[5]),int(teach[j].evidence[8]) if teach else -1) for j,r in enumerate(recv)])
                    fill=np.array([int(r.evidence[1]) for r in recv]);value=np.stack([r.paired_cash for r in recv]) if b==1 else None
                    good=np.ones(len(recv),bool) if b==0 else ((value.max(1)>0)&(value[:,0]!=value[:,1]))
                    queries=np.array(sorted(d for d in self.v12.rows if d<cutoff),'i8');probes=set()
                    for rdy in ready[good]:
                        j=int(np.searchsorted(queries,rdy,side='right'))
                        if j<len(queries):probes.add(int(queries[j]))
                    for d in sorted(probes,reverse=True):
                        now=int(q['t'][d]);use=good&(ready<d)&(q['t'][fill]>now-120000)&(fill<d)
                        if not use.any():continue
                        xq=self.v12.rows[d]['x'][220+161*s:220+161*(s+1)].astype('f4');T=Y[use] if b==0 else (value[use].argmax(1)==s).astype('f4')
                        for mode in (0,1):
                            prior=self.history61.prior(mode,self.month,'actual' if b==0 else 'virtual',s,now)
                            r61_residual[mode,*key]=(d,self.history61.bind(prior,X[use],xq,T))
                        break
                if teach:pairs61[key]=tuple(zip(recv,teach))
                if loss:mode5_packets[key]=tuple(loss)
        result=dict(month=self.month,source_records=len(source),source_lanes=len(source_lanes),direct_jobs=direct_jobs,direct_prior_state_forecasts=prior_bindings,r99_window_reads={str(k):v for k,v in r99_reads.items()},r99_prior_update_bindings=prior_updates,r61_book_jobs=sum(map(len,book61.values())),r61_book_reads={str(k):v for k,v in r61_reads.items()},r61_reciprocal_batches=len(pairs61),r61_mode5_native_lanes=len(mode5_packets),r61_mode5_native_rows=sum(map(len,mode5_packets.values())),r61_mode5_basis_checks=loss_basis_checks,r61_prior_update_bindings=len(r61_residual),original_mode5_prior_available_at_frontier=int(q['t'][cutoff])>=self.mode5_boundary,premature_reads_rejected=early,fit_called=False,calibration_called=False,residual_called=False)
        self.direct=direct;self.book99=book99;self.book61=book61;self.pairs61=pairs61;self.mode5_packets=mode5_packets;self.source_lanes=source_lanes;self.r61_residual=r61_residual
        # Source-reference job retains its original shared semantics in every
        # recipient, with independent book jobs held separately.
        self.direct_recipient_jobs={key:{mode:direct[mode,key[1]] for mode in (0,1) if (mode,key[1]) in direct} for key in LANES}
        self.historical_mode5_binding=self.history61.historical_mode5(int(q['t'][cutoff])) if result['original_mode5_prior_available_at_frontier'] else None
        result['direct_recipient_lanes']=len(self.direct_recipient_jobs)
        return result
