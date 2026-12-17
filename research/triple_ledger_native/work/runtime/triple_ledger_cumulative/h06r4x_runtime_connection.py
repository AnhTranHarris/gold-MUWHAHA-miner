"""4X original full-population economic transfer, native event to actual grader.
4X is validation, not a new learner. No fit, no order authority, no fictitious
virtual-account credit. The source 4X ledger policy is not the 4W memory policy.
"""
from h06r4x_pretraining import (NativeFullContracts,FullContractSource,POLICIES,LAT,CF,H,U,X4,D,DEP,ro,original_defs,np,MappingProxyType,sha,W)
from types import SimpleNamespace
import json


def original_score(f,s,r,req,lat,grade,reference,sign=1):
    # Use exact original source scoring arithmetic with native economic witnesses
    # instead of reinterpreting a virtual endpoint as an executable order.
    li=LAT.index(lat);v=grade['cash'][:,li]*sign;k=grade['known'][:,li];e=grade['exit'][:,li]
    b=reference['cash'][:,li]*sign;bk=reference['known'][:,li];be=reference['exit'][:,li]
    witness=iter(((v,k,e),(b,bk,be)))
    score=original_defs(next(DEP.glob('*CYCLE4F*'))/'run.py',('score',),(),dict(np=np,h=SimpleNamespace(grade=lambda *a:next(witness))))['score']
    return score(None,None,f,s,r,req,np.ones(len(f),bool),lat)


def scalar_score(v,k,b,bk,r,req):
    out=dict.fromkeys(('n','known','wins','net_cents','ref_known','ref_wins','ref_net_cents','common','delta_cents','lost_known','new_known','loss5','changed','loss_to_win','win_to_loss'),0)
    for a,ka,c,kc,rr,jj in zip(v,k,b,bk,r,req):
        a,c,ka,kc=int(a),int(c),bool(ka),bool(kc);out['n']+=1;out['changed']+=int(rr!=jj)
        if ka:out['known']+=1;out['wins']+=int(a>0);out['net_cents']+=a;out['loss5']+=int(a<=-500)
        if kc:out['ref_known']+=1;out['ref_wins']+=int(c>0);out['ref_net_cents']+=c
        if ka and kc:
            out['common']+=1;out['delta_cents']+=a-c;out['loss_to_win']+=int(c<=0<a);out['win_to_loss']+=int(c>0>=a)
        out['lost_known']+=int(kc and not ka);out['new_known']+=int(ka and not kc)
    return out


class NativeEventFullContracts(NativeFullContracts):
    def __init__(self,source,memory,execution):
        super().__init__(source,memory,execution)
        links=grade_checks=ineligible=eligible=changed=0;unknown=0
        for ident,p in tuple(self.cache.items()):
            if p is None:continue
            v=self.ledger.cache.get(ident);ref=p['requests']['reference'];reqs=dict(p['requests']);grades=dict(p['grades'])
            if v is None:
                assert not p['contract_eligible'] and all(r==ref for r in reqs.values());ineligible+=1
                provenance='native_matured_reference_no_eligible_contract'
            else:
                assert v['observation_provenance']=='native_ledger_contract_event' and v['event']<v['ready']<=p['ready'];assert p['contract_eligible'];eligible+=1
                z=v['native_inputs'];assert int(z['r'][0])==ref
                j=v['choice'];role=int(z['role'][0]);rr=int(v['request']);assert rr==int(U['requests'](z,np.array([j],'i2'))[0])
                # Exact 4X source formula; event request, not a post-replay
                # forecast or a memory-policy substitution, is the input.
                a=rr if role==1 else ref;b=rr if role==0 else ref;combo=a if a!=ref else b
                reqs=dict(reference=ref,ledger_profit=a,ledger_loss=b,ledger_combined=combo);assert reqs==dict(p['requests'])
                event_cash=v['event_grade'];event_known=v['event_grade_known'];old=grades['ledger_combined']
                np.testing.assert_array_equal(event_known,old['known']);np.testing.assert_array_equal(event_cash[event_known],old['cash'][event_known]);grade_checks+=2*len(LAT)
                # Carry actual event-derived cash/known arrays into the original
                # 4X score and quote-marked equity consumer. Exits independently
                # resolved by the original grade function remain attached.
                cash=ro(np.where(event_known,event_cash,0).astype('i8'));known=ro(np.asarray(event_known,bool).copy())
                event_grade=MappingProxyType(dict(cash=cash,known=known,exit=old['exit'],objective=ro(cash*(-1 if p['book']==2 else 1))))
                selected='ledger_profit' if role else 'ledger_loss'
                grades['ledger_combined']=event_grade;grades[selected]=event_grade;links+=2;changed+=int(combo!=ref)
                provenance='native_4v_event_request_and_grade'
            for g in grades.values():
                assert np.all(g['exit'][~g['known']]==-1) and np.all(g['exit'][g['known']]<=p['ready']);unknown+=int((~g['known']).sum())
            self.cache[ident]=MappingProxyType(dict(p,requests=MappingProxyType(reqs),grades=MappingProxyType(grades),observation_provenance=provenance,source_ledger_event=None if v is None else v['event']))
        for key,rows in self.histories.items():
            def get(p):return None if p is None else self.cache[(int(p['evidence'][0]),p['book'],p['side'])]
            self.histories[key]=[(i,get(a),get(b),ready) for i,a,b,ready in rows]
        self.event_report=dict(eligible_event_paths=eligible,ineligible_retained_paths=ineligible,native_event_request_grade_links=links,event_grade_coordinate_checks=grade_checks,event_reference_changes=changed,unknown_grade_slots=unknown)
        self.score_records=();self.equity_records=()
    def capture(self,cutoff,*,verify_source=False):
        if cutoff!=self.cutoff:raise ValueError('4X capture requires receiver frontier')
        score_rows=[];equity_rows=[];checks=observations=early=source_links=source_rows=known_checks=0;origins=set();covered=set()
        for key in self.histories:
            rows=self.read(key,cutoff);assert all(r[-1]<cutoff for r in rows)
            if verify_source:
                for source in CF:
                    blocks=list(self.source_read(key,source,cutoff))
                    for z in blocks:
                        assert np.all(z['side']==key[1]) and np.all(z['ready']<cutoff) and z['reference_only'];assert set(z['grades'])==set(POLICIES);source_rows+=len(z['fill'])
                    if blocks:source_links+=1
            for ident,a,b,ready in rows:
                if verify_source:
                    assert not any(x[0] is ident for x in self.read(key,ready));early+=1
                for origin,p,sidekey in [('own',a,key[:2]),('peer',b,key[2:])]:
                    if p is None:continue
                    assert (p['book'],p['side'])==sidekey and p['fill']==ident[1] and p['ready']<=ready
                    assert p['observed_signed_cash']==p['evidence'][9] and p['observed_exit']==p['evidence'][10]
                    observations+=1;covered.add(key);origins.add((key,origin))
                    for g in p['grades'].values():
                        for li in np.flatnonzero(g['known']):
                            f=p['fill'];ex=g['exit'][li];cash=int(self.q['b'][ex])-int(self.q['a'][f])-2 if p['side']==0 else int(self.q['b'][f])-int(self.q['a'][ex])-2
                            assert cash==g['cash'][li];known_checks+=1
            for peer in (False,True):
                if peer and key[2]<0:continue
                sidekey=key[2:] if peer else key[:2];records={}
                for ident,a,b,_ in rows:
                    p=b if peer else a
                    if p is not None:records[int(ident[0]),p['fill']]=p
                ps=sorted(records.values(),key=lambda p:(p['fill'],int(p['evidence'][0])))
                if not ps:continue
                f=np.array([p['fill'] for p in ps],'i4');s=np.full(len(f),sidekey[1],'i1');r=np.array([p['requests']['reference'] for p in ps],'i4')
                def stack(policy):return {k:np.stack([p['grades'][policy][k] for p in ps]) for k in ('cash','known','exit')}
                base=stack('reference');objective_sign=-1 if sidekey[0]==2 else 1
                for policy in POLICIES:
                    g=stack(policy);req=np.array([p['requests'][policy] for p in ps],'i4')
                    for li,lat in enumerate(LAT):
                        raw=original_score(f,s,r,req,lat,g,base);objective=original_score(f,s,r,req,lat,g,base,objective_sign)
                        for sign,score in ((1,raw),(objective_sign,objective)):
                            want=scalar_score(g['cash'][:,li]*sign,g['known'][:,li],base['cash'][:,li]*sign,base['known'][:,li],r,req);assert score==want;checks+=len(want)
                        score_rows.append(dict(recipient=key,origin='peer' if peer else 'own',book=sidekey[0],side=sidekey[1],policy=policy,latency=lat,raw=raw,objective=objective,reference_only=True))
                # Original 4X equity engine only grades reference/profit policy,
                # with unknown prefix censoring and known-subset diagnostics.
                eq=self.daily_equity(key,cutoff,peer);assert eq and all(x['isolated_unit_lot'] and x['reference_only'] for x in eq);equity_rows.extend(eq)
        self.score_records=tuple(score_rows);self.equity_records=tuple(equity_rows)
        return dict(self.event_report,recipient_lanes=len(covered),recipient_origins=len(origins),recipient_observations=observations,original_score_rows=len(score_rows),scalar_score_coordinate_checks=checks,native_isolated_equity_rows=len(equity_rows),native_economic_quote_checks=known_checks,source_connections=source_links,source_rows=source_rows,premature_read_rejections=early,fit_called=False,authority_changed=False)


def connect_h06r4x_event(memory,execution,*,verify_source=False):
    source=FullContractSource(memory.source.raw,memory.source.month);rec=NativeEventFullContracts(source,memory,execution)
    report=rec.capture(memory.cutoff,verify_source=verify_source)
    report.update(native_paths=sum(p is not None for p in rec.cache.values()),unavailable_paths=sum(p is None for p in rec.cache.values()))
    assert report['native_paths']==report['eligible_event_paths']+report['ineligible_retained_paths']
    return source,rec,report


def verify_source_pins():
    # The original full-population execution receipt is already a protected
    # member. Recheck every original artifact pin; do not claim a new full replay.
    receipt=json.loads((W/'h06r4x_source_receipt.json').read_text());assert receipt['status']=='PASS_H06R4X_SOURCE' and len(receipt['months'])==9
    checked=0
    for m in range(1,10):
        for n,h in json.loads((X4/f'complete_{m}.json').read_text()).items():assert sha(X4/n)==h;checked+=1
    return dict(original_source_months=9,source_output_hashes_checked=checked,previous_full_population_receipt=receipt['totals'],new_full_source_replay=False)
