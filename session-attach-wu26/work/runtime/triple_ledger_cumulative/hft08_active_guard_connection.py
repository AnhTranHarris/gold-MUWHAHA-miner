"""Read-only active HFT07 exit -> original HFT08 guard receiver.
Source comparator is retrospective reference only, never a causal forecast input.
Actual teaching labels stop at actual settlement, peer books retain Actual provenance.
"""
from hft08_parent_memory_connection import U8,G8,B8,H7,ro,np,pin_bank,gaps,ptr,guard_fit,DeferredCall,V,concat,clone
from v12_book_inputs import api,P,I,L
from r99_r61_ordinary_consumers import LANES
from collections import Counter,defaultdict
from pathlib import Path
import importlib.util
W=Path(__file__).resolve().parent

def source_reference(q,month):
    spec=importlib.util.spec_from_file_location('hft08_source_entry',W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128/load_entries.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    c='R99 broad';d=mod.load_entries(month,c)
    with np.load(W/'original_h06r_cycle4c'/f'decisions_{month}.npz',allow_pickle=False) as z:r=z[c].astype('i4')
    for root,key in [('original_h06r_cycle4p/H06R4S',c+'_ledger_race_profit'),('original_h06r_cycle4u_4x/H06R4X',c+'_ledger_profit')]:
        with np.load(W/root/f'changes_{month}.npz',allow_pickle=False) as z:
            if key+'_index' in z:r[z[key+'_index']]=z[key+'_request']
    assert len(r)==len(d)
    f=d['fill_ordinal'];s=d['side'];assert np.all(f<len(q)) and np.array_equal(q['t'][f],d['fill_ms'])
    strict=U8[False,'progression'].baseline(q,f,r)
    return {(int(a),int(b)):int(x) for a,b,x in zip(f,s,strict)}

class ActiveGuardReceiver:
    def __init__(self,lib,h,q,full_q,month,out,received_reference=None):
        self.lib,self.h,self.q,self.full_q,self.month,self.out=lib,h,q,full_q,month,out
        self.bank=pin_bank(B8,f'guard_model_{month}.npz')
        self.received_only=received_reference is not None
        self.ref=source_reference(full_q,month) if received_reference is None else received_reference
        # In received mode, frozen inference and recipient routing are still
        # active. Only a causally witnessed strict comparison can create labels;
        # absence is not a fabricated request or a learned negative outcome.
        self.packets={};self.lanes=defaultdict(list)
    def connect(self,cutoff):
        q=self.q;h=self.h;lib=self.lib;pre=H7.prefix(q[:cutoff+1]);u=U8[False,'progression'];g=G8[False];count=api(lib,'hg_hft_lifecycle_count',[P]);read=api(lib,'hg_hft_lifecycle_read',[P,I,L,P,P]);lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);lc=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);peer=api(lib,'hg_hft_lifecycle_recipient',[P,I,I,I,I,I,I,L,P,P]);m=np.empty(13,'i8');v=np.empty(5,'f8');stats=Counter();idx=defaultdict(list)
        for i in range(count(h)):
            if not read(h,i,cutoff,ptr(m),ptr(v)) or m[0]!=6:continue
            _,id,f,s,j,ac,mark,age,tr,_,_,ready,ms=map(int,m);assert ac>0 and f<j==ready<cutoff and q['t'][j]==ms and ms-q['t'][f]==age
            assert mark==(int(q['b'][j])-int(q['a'][f])-2 if s==0 else int(q['b'][f])-int(q['a'][j])-2)
            stats['native_exit_requests']+=1
            assert not read(h,i,j,ptr(np.empty_like(m)),ptr(np.empty_like(v)))
            f0=np.array([f],'i4');s0=np.array([s],'i1');j0=np.array([j],'i4')
            # Exact observed guard event features; no strict reference or future quotes in inference.
            if not (50<=mark<500 and age<26500 and pre[2][j]<=f):stats['outside_guard_geometry']+=1;continue
            z=u.scan(q[:j+1],tuple(x[:j+1] for x in pre),f0,s0,j0);assert z['stage'][0]>=0 and not z['k'].any()
            pred={k:ro(g.predict(z,self.bank['teacher'],self.bank[f'co{k}'],k)) for k in (0,1)}
            # Comparator is separate from the frozen, already calculated forecast.
            row=self.out[id];end=int(row[1]);settled=bool(row[14]) and j<end<cutoff
            comparator=None;ready=None;settle_strict=None;settle_ready=None
            if hasattr(self.ref,'evaluate'):
                if settled:
                    settle_strict,settle_ready,_=self.ref.evaluate(f,s,end)
                strict,ready,comparator=self.ref.evaluate(f,s,cutoff)
                if settle_strict is not None and strict!=settle_strict:
                    stats['comparator_prefix_disagreements']+=1
                    settle_strict=None
                stats['received_comparator_evaluations']+=1
            else:
                strict=self.ref.get((f,s))
                settle_strict=strict;settle_ready=end
            eligible=False
            if strict is not None:
                strict_time=int(self.full_q['t'][strict]) if strict>=0 else int(q['t'][f])-strict-1
                eligible=ms<strict_time
            else:stats['missing_source_reference']+=1
            stats['causal_forecasts']+=2;stats['geometry_candidates']+=1;stats['reference_eligible']+=int(eligible)
            packet=dict(meta=ro(m),features=ro(z['x']),forecast=pred,strict_reference=strict,reference_eligible=eligible,teacher=None,reference_replay=None,comparator_provenance=comparator,comparator_ready=ready)
            # Censored Actual labels: only a genuine settlement and observed comparator are admissible.
            if settled:assert int(row[2])==j
            if eligible and settled and settle_strict is not None and settle_ready is not None and settle_ready<=end and (strict<0 or strict<=end):
                qe=q[:end+1];z1=u.scan(qe,tuple(x[:end+1] for x in pre),f0,s0,j0)
                np.testing.assert_array_equal(z['x'],z1['x']);labels=g.ylabels(qe,gaps(qe),z1,np.array([strict],'i4'));yy,known,*_=labels
                packet['teacher']=(z1,labels,end);stats['known_actual_guard_targets']+=int(known.sum());stats['bounded_teacher_packets']+=1
            elif eligible:stats['censored_actual_guard_targets']+=1
            self.packets[i]=packet;idx[(id,s)].append(i)
        lm=np.empty(14,'i8');hi=np.empty(300,'f8');pa=np.empty(24,'f8');r1=np.empty(134,'f4');pm=np.empty(27,'i8');pv=np.empty(5,'f8')
        for key in LANES:
            r,rs,t,ts=key
            # Only Actual own or Actual-as-teacher edges may consume this source event.
            if not ((t<0 and r==0) or t==0):continue
            teacher_side=rs if t<0 else ts
            for k in range(lc(h,*key)):
                args=(h,*key,k)
                if not lane(*args,cutoff,ptr(lm),ptr(hi),ptr(pa),ptr(r1)):continue
                for i in idx.get((int(lm[0]),teacher_side),()):
                    p=self.packets[i]
                    assert peer(*args,i,cutoff,ptr(pm),ptr(pv)) and np.array_equal(pm[:13],p['meta']) and np.array_equal(pm[13:],lm)
                    self.lanes[key].append((p,max(int(lm[5]),int(lm[10]),int(p['meta'][11]))));stats['native_recipient_deliveries']+=1
        # Original reference policies on settled, explicitly endpoint-bounded observations.
        # No forecast, reference request or memory record is granted execution authority.
        self.policy_references={}
        for key,rows in self.lanes.items():
            ps=[p for p,ready in rows if p['teacher'] is not None and ready<cutoff]
            if not ps:continue
            z=concat([p['teacher'][0] for p in ps]);strict=np.asarray([p['strict_reference'] for p in ps],'i4')
            labels=tuple(np.concatenate([p['teacher'][1][i] for p in ps]) for i in range(5))
            original=clone(g.replay,ylabels=lambda *a:labels)
            preds={k:np.concatenate([p['forecast'][k] for p in ps]) for k in (0,1)}
            specs=[('native',0,.05,.10,0),('ledger',1,.05,.10,0),('tail25',1,.10,.25,0),('actual',1,.05,.10,1),('dual',1,.05,.10,2),('calibrated',1,*self.bank['gate'],0)]
            refs={}
            for name,k,th,pr,mode in specs:
                rr=original(q[:cutoff+1],gaps(q[:cutoff+1]),z,strict,preds[k],th,pr,mode)
                refs[name]=rr;stats['reference_policy_requests']+=len(rr[0]);stats['reference_selected_guards']+=int(rr[1].sum());stats['reference_memory_promotions']+=int(rr[3][:2].sum())
            self.policy_references[key]=refs
        return dict(stats,recipient_lanes=len(self.lanes),recipient_books=sorted({k[0] for k in self.lanes}),fit_called=False,authority_changed=False,received_comparator=dict(self.ref.stats) if hasattr(self.ref,'stats') else {},strict_comparator_domain='received_causal_only' if self.received_only else 'historical_reference_only',strict_comparator_count=sum(p['strict_reference'] is not None for p in self.packets.values()) if hasattr(self.ref,'evaluate') else len(self.ref))
    def fit_arguments(self,key,frontier):
        ps=[p for p,ready in self.lanes[key] if p['teacher'] is not None and max(ready,p['teacher'][2])<frontier and p['teacher'][1][1].any()]
        if not ps:return {}
        z=concat([p['teacher'][0] for p in ps]);y=np.concatenate([p['teacher'][1][0] for p in ps]);k=np.concatenate([p['teacher'][1][1] for p in ps]);return {f'active_guard_{i}':DeferredCall.bind(guard_fit,z,y,k,self.bank['teacher'],i,U8[False,'progression'],V[False],prior_role='original-actual-source-peer') for i in (0,1)}
    def fit(self,*a,**k):raise PermissionError('Training disabled')
