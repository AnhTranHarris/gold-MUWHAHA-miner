"""Original paired entry/exit attribution, strict native book and peer binding.
Forensic target only: no fit, order or cash mutation; selected-side peak is not
realized Actual cash. Preserve positive-only V6 reference separately.
"""
import ctypes as C,zipfile,io,json
from collections import Counter
from types import SimpleNamespace, MappingProxyType
import numpy as np
import pandas as pd
from h06r4c_pretraining import W,D,K,CONFIGS,H,H06R4CSource,ro,Record,sha,gaps,NA,ptr,immutable_npz,original_defs,verify_oracle
from ordinary_h04_connection import H04Recipients
J=W/'original_h06r_cycle4j/H06R4J';F4=next(D.glob('*CYCLE4F*'))
L=C.CDLL(str(W/'h06r4j_original_paired.so'));P=C.c_void_p;L.scan.argtypes=[P,C.c_int,P,C.c_int,P];L.scan.restype=None
O=original_defs(J/'run.py',('scan','compare','summarize'),(),dict(np=np,L=L,ptr=ptr,h=SimpleNamespace(**H)))
S=original_defs(F4/'run.py',('ledger',),(),dict(np=np,pd=pd,zipfile=zipfile,B=W.parent/'TL_V16_MASK_REPAIR_WORK/archives'))
V6=D/'AOVL30_v6_dual_ledger_corrective_research.zip';V6_SHA='ff7b7a6a4ae9a304d681d8a88da1bbdec46e282d0b36660973dab35a68134cb5'
FAMILIES=('paired_attribution','paired_peak_paths','v6_positive_pair')

class PairedSource(H06R4CSource):
    def v6_pairs(self):
        assert sha(V6)==V6_SHA
        with zipfile.ZipFile(V6) as z:
            a=pd.read_csv(z.open(f'AOVL30_v6/actual_{self.month:02}.csv.gz'),compression='gzip');p=pd.read_csv(z.open(f'AOVL30_v6/perfect_{self.month:02}.csv.gz'),compression='gzip')
        a=a[a.strict30].merge(p,on=['month','fill_ordinal','fill_ms','decision_ms'],suffixes=('_actual','_perfect'),validate='one_to_one');assert (a.optimal_net_cents_perfect>0).all();assert (a.optimal_net_cents_perfect>=a.optimal_net_cents_actual).all()
        return a
    def full_atlas(self):
        verify_oracle(self.month);q=self.q;gap=gaps(q);f,s,e=S['ledger'](self.month,q);rows=O['summarize'](self.month,'source ledger',s,O['compare'](q,gap,f,s,None,e));checks=0
        for c in CONFIGS:
            f,s,_=self.schedule(c);r=immutable_npz(K/f'decisions_{self.month}.npz')[c].astype('i4');d=O['compare'](q,gap,f,s,r);rows.extend(O['summarize'](self.month,c,s,d))
            ix=np.flatnonzero(d['common']);ix=ix[np.linspace(0,len(ix)-1,min(200,len(ix)),dtype=int)] if len(ix) else []
            for i in ix:
                u=f[i];j=np.searchsorted(q['t'],q['t'][u]+30000,side='right');a=q['b'][u+2:j]-q['a'][u]-2;b=q['b'][u]-q['a'][u+2:j]-2;v=b if s[i] else a
                assert v.max()==d['selected'][i] and max(a.max(),b.max())==d['best'][i] and u+2+v.argmax()==d['selj'][i];checks+=3
        pd.testing.assert_frame_equal(pd.DataFrame(rows),pd.read_csv(J/f'atlas_{self.month}.csv'),check_dtype=False)
        a=self.v6_pairs();same=a.executed_side==a.optimal_side;vr=[]
        for typ,mask in [('all',np.ones(len(a),bool)),('same',same),('opposite',~same)]:
            b=a[mask];vr.append(dict(month=self.month,relation=typ,n=len(b),selected_net_cents=b.optimal_net_cents_actual.sum(),perfect_net_cents=b.optimal_net_cents_perfect.sum(),selected_age_ms_sum=(b.optimal_exit_ms_actual-b.fill_ms).sum(),perfect_age_ms_sum=(b.optimal_exit_ms_perfect-b.fill_ms).sum()))
        pd.testing.assert_frame_equal(pd.DataFrame(vr),pd.read_csv(J/f'v6_{self.month}.csv'),check_dtype=False)
        return dict(month=self.month,atlas_rows=len(rows),v6_pairs=len(a),scalar_checks=checks,source_anchors=int(rows[0]['n']),schedule_paths=sum(int(x['n']) for x in rows if x['config']!='source ledger' and x['side']==-1 and x['best_relation']=='all'))
    def replay(self,origin,cutoff,sink,anchors=None):
        if not 1<cutoff<=len(self.q):raise ValueError('invalid paired frontier')
        q=self.q[:cutoff];gap=gaps(q);stats=Counter();source=origin=='source';chosen=None if anchors is None else frozenset(map(int,anchors))
        if source:
            verify_oracle(self.month)
            f,s,ex=S['ledger'](self.month,self.q);r=None
        else:
            f,s,_=self.schedule(origin);r=immutable_npz(K/f'decisions_{self.month}.npz')[origin].astype('i4');ex=None
        ids=np.arange(len(f));take=f<cutoff-1
        if ex is not None:take&=(ex<cutoff)
        if chosen is not None:take&=np.isin(f,list(chosen))
        f,s,ids=f[take],s[take],ids[take];ex=ex[take] if ex is not None else None;r=r[take] if r is not None else None
        d=O['compare'](q,gap,f,s,r,ex);z=O['scan'](q,f);front=np.searchsorted(q['t'],q['t'][f]+30000,side='right')
        for i in np.flatnonzero(d['common']):
            u=int(f[i]);side=int(s[i]);ready=int(front[i]);assert ready<cutoff
            v=int(d['cash'][i]);sel=int(d['selected'][i]);best=int(d['best'][i]);exitgap=sel-v;directiongap=best-sel;assert exitgap>=0 and directiongap>=0 and best-v==exitgap+directiongap
            lab=np.array([v,sel,best,exitgap,directiongap,int(d['bestside'][i]),int(d['age'][i]),int(d['peak_age'][i]),int(d['best_age'][i]),int(v<=0 and sel>0),int(v<=0 and sel<=0 and best>0),int(best<=0)],'i8')
            extra=np.array([d['exit'][i],d['selj'][i],z[i,3],z[i,4]],'i8');ident=np.array([ids[i],u,side,ready],'i8')
            for family,labels,other in [('paired_attribution',lab,extra),('paired_peak_paths',z[i],extra)]:
                sink(Record(family,origin,self.month,u,side,ready,ready,ro(ident),ro(np.empty(0,'f4')),ro(labels),ro(other)));stats[family]+=1
        if source:
            a=self.v6_pairs()
            for row in a.itertuples(index=False):
                # Original V6 fill ordinal is source-pinned; do not treat its
                # selected-side hindsight optimum as realized account cash.
                u=int(row.fill_ordinal);assert 0<=u<len(self.q) and self.q['t'][u]==row.fill_ms
                if u>=cutoff:continue
                side=int(row.executed_side=='SELL');p=int(row.optimal_side=='SELL');ready=max(int(np.searchsorted(q['t'],int(row.eligible_for_memory_after_ms),side='right')),int(np.searchsorted(q['t'],int(row.fill_ms)+30000,side='right')),int(row.optimal_exit_ordinal_actual),int(row.optimal_exit_ordinal_perfect))
                if ready>=cutoff:continue
                assert row.optimal_net_cents_perfect>0 and row.optimal_net_cents_perfect>=row.optimal_net_cents_actual
                lab=np.array([row.optimal_net_cents_actual,row.optimal_net_cents_perfect,p,int(row.tie_no_directional_lesson)],'i8');extra=np.array([row.optimal_exit_ordinal_actual,row.optimal_exit_ordinal_perfect,row.decision_ms,row.eligible_for_memory_after_ms],'i8')
                sink(Record('v6_positive_pair','source',self.month,u,side,ready,ready,ro(np.array([u,side,p,ready],'i8')),ro(np.empty(0,'f4')),ro(lab),ro(extra)));stats['v6_positive_pair']+=1
        return dict(stats)

class NativePaired:
    """Native book-specific paired hindsight attribution, independent for each
    book and side; mature peer paths are not used as Actual outcomes."""
    def __init__(self,source,receiver,cutoff):
        self.cutoff=cutoff;self.histories={k:[] for k in receiver.histories};q=source.q[:cutoff];gap=gaps(q)
        fs=np.asarray(sorted(receiver.byfill),'i4');z=O['scan'](q,fs);cache={}
        for f,v in zip(fs,z):
            if not v[0]:continue
            front=int(np.searchsorted(q['t'],q['t'][f]+30000,side='right'));assert front<cutoff and gap[front]==gap[f]
            def packet(ev):
                key=(int(ev[0]),int(ev[4]),int(ev[5]));book,side=key[1:];ex=int(ev[10]);cash=int(ev[9]);ready=max(front,int(ev[8]),ex)
                if key in cache:return cache[key]
                if not int(f)+1<ex<front or gap[ex]!=gap[f]:return None
                path=q['b'][f+2:front].astype('i8')-int(q['a'][f])-2 if side==0 else int(q['b'][f])-q['a'][f+2:front].astype('i8')-2
                assert path[ex-int(f)-2]==cash
                selected=int(v[1+side]);best=int(max(v[1:3]));peak=int(v[3+side]);bestside=side if v[1]==v[2] else int(v[2]>v[1]);assert selected==path.max() and best>=selected>=cash
                if book==1:assert cash==selected
                if book==2:assert cash==path.min()
                value=dict(evidence=ev,selected_peak=selected,best_peak=best,best_side=bestside,selected_peak_ordinal=peak,both_peak_ordinals=ro(v[3:5]),signed_cash=cash,book_objective=-cash if book==2 else cash,exit_gap=selected-cash,direction_gap=best-selected,worst=int(path.min()),ready=ready)
                assert value['exit_gap']+value['direction_gap']==best-cash
                value=MappingProxyType(value);cache[key]=value;return value
            for key,i,ident,own,peer,ready in receiver.byfill[int(f)]:
                a=packet(own);b=packet(peer) if peer is not None else None
                if a is None or (peer is not None and b is None):continue
                ready=max(ready,a['ready'],b['ready'] if b else -1);assert ready<cutoff
                self.histories[key].append((ident,a,b,ready))
    def read(self,key,cutoff):
        if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('invalid paired recipient/frontier')
        return tuple(r for r in self.histories[key] if r[3]<cutoff)
    def target_inputs(self,key,cutoff):
        for ident,a,b,ready in self.read(key,cutoff):
            yield dict(recipient=key,identity=ident,own=a,peer=b,ready=ready)

def connect_h06r4j_native(lib,h,book,raw,month,cutoff,witness_limit=None,delivery_sink=None,source_sink=None):
    source=PairedSource(raw,month);receiver=H04Recipients(lib,h,book,cutoff,witness_limit,delivery_sink);receiver.source_sink=source_sink;anchors=set(receiver.byfill)
    stats={origin:source.replay(origin,cutoff,receiver.receive,anchors) for origin in CONFIGS};stats['source']=source.replay('source',cutoff,receiver.receive)
    receiver.native_paired=NativePaired(source,receiver,cutoff);result=receiver.receipt();result['source_scenarios']=stats;result['native_paired_lanes']={str(k):len(v) for k,v in receiver.native_paired.histories.items()};return source,receiver,result
