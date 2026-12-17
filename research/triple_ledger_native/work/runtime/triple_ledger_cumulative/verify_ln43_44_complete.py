"""One targeted native witness and original-source fit-day sample. No training."""
from ln43_44_complete_connection import *
import pandas as pd
from h06r_cycles123_connection import Cycle123Receiver
from ln34_45_connection import original_entry

def source_reference(path):
    q=np.memmap(path,Q,'r');a=pd.read_csv(R/'LN41/results/clean_1.0_02.csv.gz');b=pd.read_csv(R/'LN42/results/early100_02.csv.gz');members=[]
    for df in (a,b):
        f=df.fill_quote_ordinal.to_numpy();assert np.array_equal(q['t'][f],df.fill_time_msc) and np.array_equal(q['t'][f-1],df.decision_time_msc);members.append(set(zip(map(int,f),map(int,df.side))))
    anchors=a.fill_quote_ordinal.unique();t=q['t'][anchors-1];f=q['t'][anchors];ok=(f-t<=2000)&(t%DAY>=3600000)&(f%DAY<DAY-32000);rng=np.random.default_rng(4344);selected=[]
    for g in range(5):
        z=anchors[ok&(t//DAY%5==g)];selected.extend(rng.choice(z,min(12,len(z)),replace=False))
    keys=np.empty(2*len(selected),K);keys['ord']=np.repeat(np.sort(selected),2);keys['side']=np.tile([-1,1],len(selected));n=len(keys);pair=np.arange(n)^1
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);a,e,ev,iv,v=group_scan(q,keys,root);good=np.flatnonzero(v);keys[good].tofile(root/'eligible');run('ln44_risk_teacher_path_tap',root/'q',root/'eligible',root/'risk');risk=np.fromfile(root/'risk',RISK);risk['path']=good[risk['path']];out={}
        for name,exe,model,width in [('event','ln43_event_reference',H,4),('risk','ln44_risk_reference',I,4),('intervention','ln44_intervention_reference',I,6)]:
            run(exe,root/'q',root/'k',root/'o',model/'models');out[name]=np.fromfile(root/'o',OUT).reshape(n,width)
        run('ln44_entry_reference',root/'q',root/'k',root/'entry');entry=np.fromfile(root/'entry','f4').reshape(n,64)
    d=teacher_population(q,keys,a,ev,iv,v,np.zeros(n,'i4'));d['risk']=risk;d['decision']=q['t'][keys['ord']-1];d['fill_ms']=q['t'][keys['ord']];m=np.column_stack([[(int(k['ord']),int(k['side'])) in z for k in keys] for z in members]);other=m[pair];r=LN4344CompleteReceiver.__new__(LN4344CompleteReceiver);r.d=d;r.q=q;r.source_reference_only=True;r.ready=q['t'][keys['ord']]+30000;r.lanes={('original_source',):((0,0),np.arange(n))};key=('original_source',);receipt=r.attach({},entry,out,pair,m,other);j=r.complete_inputs(key,int(q['t'][-1])+1,source_reference=True);p=j['backward'];prob,x,_=frozen(a[p.ids]);p.set_hazard_forecasts(prob,recipient=key,indices=p.ids,independent=False,reference_only=True);dc=p.direct_arguments();heads=0;nonempty=0
    for stage in range(16,-1,-1):
        jobs=p.stage_arguments();heads+=len(jobs);nonempty+=sum(len(x['y'])>0 for x in jobs.values());forecast={name:np.column_stack([predict(H/'models'/f'{name}_{stage}_{k}.txt',x[:,stage]) for k in (0,1)]) for name in ('economic','survival')};p.accept_stage_forecasts(forecast,recipient=key,indices=p.ids,stage=stage,independent=False,reference_only=True)
    assert p.stage==-1 and heads==68 and nonempty==68 and all(len(x['y']) for x in j['entry_and_action'].values()) and all(len(x['y']) for x in j['risk'].values());assert all(x['x'].shape[1:]==(17,34) for x in dc.values());return dict(receipt,reference_paths=n,complete_paths=int(v.sum()),backward_heads=heads,nonempty_backward_heads=nonempty,direct_paths={n:len(x['x']) for n,x in dc.items()},hazard_rows={n:len(x['y']) for n,x in p.hazard.items()},fit_rows={n:{k:len(x['y']) for k,x in j[n].items()} for n in ('event','risk','intervention','entry_and_action')},source_reference_only=True,fit_called=False)

def native_witness(path):
    from types import SimpleNamespace
    q=np.memmap(path,Q,'r')[:30000];f=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');r=LN4344CompleteReceiver(f);receipt=r.connect()
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);q.tofile(root/'q.bin');_,rows,names,_=original_entry(root,q)
    member,opp=source_membership(SimpleNamespace(policy_names=names,policy_rows=rows),r.d['keys']);r.attach(receipt,r.entry84[:,:64],r.outputs,r.paired,member,opp)
    cutoff=int(q['t'][-1])+1;nonempty=0
    for key in r.lanes:
        j=pooled_inputs([r],key,cutoff);assert len(j['risk'])==3 and len(j['entry_and_action'])==6;nonempty+=sum(len(a['y'])>0 for a in j['entry_and_action'].values())
    assert receipt['recipient_origins']==54 and receipt['recipient_lanes']==30 and receipt['risk_rows']>0 and receipt['direct_policy_variants']==6
    receipt.update(native_proposal_memberships=int(member.sum()),native_entry_fit_packets_nonempty=nonempty,fit_called=False,full_driver_replay=False)
    return receipt

if __name__=='__main__':
    path=W.parent/'tl_range05_scratch/raw/month02.bin';ref=source_reference(path);print('reference',json.dumps(ref),flush=True);(W/'ln43_44_complete_reference_receipt.json').write_text(json.dumps(ref,indent=2)+'\n');nat=native_witness(path);print('native',json.dumps(nat),flush=True);(W/'ln43_44_complete_native_receipt.json').write_text(json.dumps(nat,indent=2)+'\n')
