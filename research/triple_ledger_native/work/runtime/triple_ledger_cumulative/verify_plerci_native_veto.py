"""Independent native veto branches, only at genuine inherited take events.
Original baseline/alternative quote-order replay; no authority promotion."""
from plerci_native_branch_teacher import NativeAccountBranches,W,qload,np,pd,stress_metrics,KEYS,SimpleNamespace,hashlib,json
from plerci_reserve_connection import paired_teacher_arguments
from collections import Counter
import inspect
# Preserve inherited constructor; observe one additional real quote beyond the
# common terminal time. The admission universe remains unchanged. This fixes a
# maturity assertion when no quote occurs exactly at the 5-minute boundary.
_run_source=inspect.getsource(NativeAccountBranches.run).lstrip().replace('\n  ','\n ',1)
import textwrap,plerci_native_branch_teacher as parent
_run_source=textwrap.dedent(inspect.getsource(NativeAccountBranches.run));needle="int(self.times[hi-1]+32000)),'right'));assert end<len(q)";assert _run_source.count(needle)==1
_run_source=_run_source.replace(needle,"int(self.times[hi-1]+32000)),'right'))+1;assert end<len(q)")
_ns=dict(vars(parent));exec(_run_source,_ns)
class NativeMaturityBranches(NativeAccountBranches):
    run=_ns['run']

def veto_pairs(a,lo,lat,cap):
    hi=int(np.searchsorted(a.times,a.times[lo]+300000,'left'));assert hi>lo
    base,br,events,ix,end=a.run(lo,hi,lat,cap);q=a.q;ff=a.f[2*lo:2*hi][ix];sel=[k for k,(m,v) in enumerate(events) if int(v[41])==1];rows=[]
    def outcome(o,r,maturity):
        j=int(np.searchsorted(q['t'],maturity,'right')-1);need=(q['a'][j]/50.+q['a'][j]-q['b'][j]+2)/100.;res=r['ending_balance']-need;return dict(terminal_reserve=res,access=int(res>=0),restored=int(res>=float(a.e['buffer'])),negative=int(r['net']<0),**r)
    ctx=SimpleNamespace(q=q,f=ff,cap=cap,outcome=outcome)
    # Original event role/age representative sampling; select only genuine take
    # events, never substitute release or choose by future cash.
    chosen=[]
    for k in sel:
        role=int(events[k][1][3]>0);age=events[k][1][1];bucket=int(age>=3)+int(age>=7)+int(age>=14);key=(role,bucket)
        if key not in [x[0] for x in chosen]:chosen.append((key,k))
        if len(chosen)>=5:break
    for _,k in chosen:
        m,v=events[k];tid,j=int(m[1]),int(m[4]);i=int(np.flatnonzero(ix==tid)[0]);alt,ar,ev,_,_=a.run(lo,hi,lat,cap,(tid,j,2));assert sum(int(aa[7])==2 and int(aa[1])==tid and int(aa[4])==j for aa,x in ev)==1
        done=(base[:,14]>0)&(base[:,1]<=j);assert np.array_equal(done,(alt[:,14]>0)&(alt[:,1]<=j)) and np.array_equal(base[done],alt[done]);assert np.array_equal(alt[ff<j,0],base[ff<j,0]);
        if not(base[i,14] and alt[i,14]) or np.any((base[:,0]==1)&(base[:,14]==0)) or np.any((alt[:,0]==1)&(alt[:,14]==0)):continue
        mat=max(int(a.times[lo]+300000),int(base[base[:,14]>0,4].max()),int(alt[alt[:,14]>0,4].max()));assert mat<=q['t'][end-1];b=stress_metrics(ctx,base,br,0,len(ff),i,mat);c=stress_metrics(ctx,alt,ar,0,len(ff),i,mat);row=dict(month=a.month,start=lo,first_id=lo+i,latency=lat,ord=j,ms=int(q['t'][j]),maturity=mat,take=1,act=2,prefix=int(done.sum()),start_capital=cap,evidence_origin='isolated-native-paired-account-reference',**{f'x{n}':float(x) for n,x in enumerate(v)})
        for key in KEYS:row['base_'+key]=b[key];row['alt_'+key]=c[key];row['d_'+key]=c[key]-b[key]
        rows.append(row)
    return rows,len(events),len(sel)

if __name__=='__main__':
    natural=[];stress=[];runs=[];cuts={};quotes={}
    for month,n in [(5,35116),(4,100000)]:
        q=qload(month)[:n];z=dict(np.load(W/f'plerci_veto_hft_m{month}_{n}.npz'));e=dict(np.load(W/f'plerci_veto_protection_m{month}_{n}.npz'));a=NativeMaturityBranches(month,q,z,e);quotes[month]=dict(n=len(q),hash=hashlib.sha256(memoryview(q)).hexdigest());cuts[month]=int(q['t'][-1])+1
        for lo in np.r_[0,np.flatnonzero(np.diff(a.times//1800000))+1]:
            lo=int(lo)
            if a.times[lo]+332000>=q['t'][-1]:continue
            j=max(0,int(a.f[2*lo])-1);need=(q['a'][j]/50.+q['a'][j]-q['b'][j]+2)/100.
            for lat in (0,-2):
                for cap in (100.,*[float(np.ceil((need+res)*100)/100) for res in (.25,1.,2.)]):
                    rows,n_events,n_take=veto_pairs(a,lo,lat,cap);(natural if cap==100. else stress).extend(rows);runs.append([month,lo,lat,cap,n_events,n_take,len(rows)]);print(runs[-1],flush=True)
    oldna=pd.read_csv(W/'plerci_native_natural_reference.csv');oldsa=pd.read_csv(W/'plerci_native_stress_reference.csv');na=pd.concat([oldna,pd.DataFrame(natural)],ignore_index=True);sa=pd.concat([oldsa,pd.DataFrame(stress)],ignore_index=True);assert (na.maturity>=na.ms).all() and (sa.maturity>=sa.ms).all()
    # Earlier months are matured at the later month frontier; no virtual-book attribution.
    b,counts=paired_teacher_arguments(na,sa,max(cuts.values()),W/'deferred_reserve_models'/'isolated_branch_reference_veto',evidence_origin='isolated-native-paired-account-reference')
    na.to_csv(W/'plerci_native_natural_with_veto.csv',index=False);sa.to_csv(W/'plerci_native_stress_with_veto.csv',index=False);rec=dict(quotes=quotes,runs=runs,new_natural_veto=len(natural),new_stress_veto=len(stress),baseline_scenarios=len(runs),inherited_take_events=sum(r[-2] for r in runs),total_natural=len(na),total_stress=len(sa),bindings=len(b),counts=counts,new_veto_by_side=dict(Counter(str(int(r['x0'])) for r in natural+stress)),fit_called=False,authority_changed=False,independent_book_teachers=0);(W/'plerci_native_veto_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print('RECEIPT',json.dumps(rec),flush=True)
