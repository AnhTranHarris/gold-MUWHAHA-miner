"""Original Early Exit and survivability receivers on the protected WU04 lifecycle.
Accepted PLERCI/V5/R03 order authority is untouched. Original research heads
receive genuine independently matured ledgers; no teacher or reference
forecast may place an order. The existing protected native runtime runs once.
"""
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import numpy as np
from e07_native_connection import E07Runtime, E07History, SIDES
from early_exit_family_connection import Family
from lifecycle_ordinary_consumers import NativeLifecycleBookInputs
from h06r4hi_native_frontier import NativeFrontier
from plerci_sequence_connection import SequenceReceiver
from plerci_capital_connection import ActualChain, CapitalReceiver

class Downstream:
    def __init__(self,lib,h,q,month,out):
        self.lib,self.h,self.q,self.month=lib,h,q,month
        self.out=Path(out)
        # This is the original C++ per-received-quote negative-state engine,
        # not a post-hoc approximation of its features.
        self.early=E07Runtime(lib,h,q,month)
        self.family=Family()

    def early_receipt(self,cut):
        d=self.early.capture(cut)
        d['complete_month']=False
        data=self.family.capture(d,self.q)
        forecasts=self.family.frozen(self.month,data['early_x'])
        data.update({'reference_'+k:v for k,v in forecasts.items()})
        np.savez_compressed(str(self.out)+'_early.npz',**data)
        by_book={}
        for b,s in SIDES:
            mask=(d['meta'][:,0]==b)&(d['meta'][:,1]==s)
            by_book[f'{b}:{s}']=dict(events=int(mask.sum()), continuation_labels=int((mask&(d['meta'][:,8]==1)).sum()),barrier_known=int(data['barrier_valid'][mask].sum()),
                frozen_reference_rows={k:int(mask.sum()) for k in forecasts})
        # The original recipient-index arrays and independent endpoints
        # survive in the output, including the actual/virtual distinctions.
        return dict(events=len(d['meta']),by_book_side=by_book,
                    reference_banks=list(forecasts),
                    native_e07_frozen_rows=int((d['meta'][:,9]>0).sum()),
                    recipient_deliveries=sum(len(v) for k,v in d.items() if k.startswith('lane_')),
                    fit_called=False,authority_changed=False)

    def account_receipt(self,fills,orders,cut):
        f=np.repeat(np.asarray(fills,'i4'),2)
        s=np.tile(np.array([0,1],'i1'),len(fills))
        orders=np.ascontiguousarray(orders[:len(f)])
        book=NativeLifecycleBookInputs(self.lib,self.h,f,s)
        front=NativeFrontier(self.lib,self.h,book,self.q,cut,orders)
        records=[];ix={};reference={}
        for p in front.cache.values():
            if p is None:continue
            identity=p['identity'];ref=p['grades']['reference']
            ix[identity]=len(records); reference[identity]=ref['exit']
            records.append(dict(identity=identity,book=p['book'],side=p['side'],fill=p['fill'],ready=p['ready'],exit=p['observed_exit'],cash=p['observed_signed_cash'],reference=int(p['requests']['reference'][0]),reference_cash=ref['cash'],reference_known=ref['known']))
        # Same original six recipient identities and own/peer origin rules.
        lanes=[]
        for k in front.histories:
            for origin in ('own','peer'):
                rows=front.origin_rows(k,origin,cut)
                if not rows:continue
                teacher=(rows[0]['book'],rows[0]['side'])
                lanes.append(dict(key=repr((k,origin)),teacher=teacher,paths=[ix[p['identity']] for p in rows]))
        frontier=SimpleNamespace(q=front.q,month=self.month,records=records,lane_map=lanes)
        chain=ActualChain(self.q,f,orders,self.month,complete_journal=True)
        seq=SequenceReceiver(frontier,np.asarray(fills,'i4'),reference)
        cap=CapitalReceiver(seq,chain)
        r=cap.connect()
        # Retain actual feature/prediction/label arrays, not just a count.
        # Unique book-side paths are stored once; lane map keeps the routing.
        payload={}
        for i,v in cap.cache.items():
            p=v['p'];j=p['j']
            payload[f'{i}_identity']=np.array(records[i]['identity'],'i8')
            payload[f'{i}_ordinals']=j
            payload[f'{i}_entry']=v['A']
            payload[f'{i}_exit']=v['X']
            payload[f'{i}_signed_close']=p['signed_close']
            payload[f'{i}_signed_hold']=p['signed_hold']
            payload[f'{i}_known']=p['known']
            payload[f'{i}_entry_known']=v['entry_known']
            payload[f'{i}_entry_signed']=v['entry_signed']
            for k,a in v['forecast'].items():
                if a is not None:payload[f'{i}_capital_{k}']=a
            for k,a in p['forecast'].items():
                payload[f'{i}_seq_{k}']=a
            if v['context'] is not None:
                for k,a in v['context'].items():
                    if isinstance(a,np.ndarray):payload[f'{i}_chain_{k}']=a
        # Sparse arrays keyed by record; no raw tick duplication.
        payload['records']=np.asarray([[*p['identity'],p['fill'],p['exit'],p['ready'],p['cash']] for p in records],'i8').reshape(-1,7)
        for k,lane in enumerate(lanes):
            payload[f'lane_{k}_paths']=np.array(lane['paths'],'i8')
            payload[f'lane_{k}_key']=np.array(lane['key'])
        np.savez_compressed(str(self.out)+'_account.npz',**payload)
        return dict(**r,unique_book_paths=len(cap.cache),native_book_paths=len(records),
                    actual_chain_settlements=len(chain.u),sequence_forecast_banks=list(seq.bank.models) if hasattr(seq.bank,'models') else sorted(set(k for p in seq.cache.values() for k in p['forecast'])),
                    order_authority='inherited protected PLERCI/V5/R03 only')
