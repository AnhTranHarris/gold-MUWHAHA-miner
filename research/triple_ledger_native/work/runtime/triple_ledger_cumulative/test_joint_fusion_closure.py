"""Original R99 geometry/score regression; explicit fixture predictions only.
No estimator is fitted, no archive is changed, no strategy result asserted.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
from types import SimpleNamespace,MappingProxyType
import tempfile,json,zlib,ctypes as C, numpy as np
from r99_book_connection import ORIGINS,SIDES,Publication,SourceMath,immutable
from r99_reciprocal_runtime import ReciprocalR99,CooperativeHead
from r99_operational_port import OperationalR99Port
from r99_state_transport import NativeForwardWriter,NativeForwardEvidence,FORWARD_DTYPE,FORWARD_FORMAT,LEGACY_FORWARD_FORMAT
from inherited_dual_entry.joint_fusion import JointHead,JointFusion
from r99_chronological_assembly import FiveVariantRouter
from v16_source import CONFIG,RATE
W=Path(__file__).resolve().parent
math=SourceMath()
core=C.CDLL(str(W/'v16_stream_core.so'));core.v16_step.argtypes=[C.c_void_p,C.c_int64,C.c_int64,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_int];core.v16_step.restype=C.c_int
# Reuse original captured, received nine-source offer inputs, not future labels.
with np.load(W/'v16_fixture_capture.npz',allow_pickle=False) as z:
    d=int(z['f'][0])-1;now=int(z['dt'][0]);t=int(z['t'][0]);x=z['x'][:1];p=z['p'][0]
with np.load(W/'v16_archive_union_corrected_masks.npz',allow_pickle=False) as z:
    j=np.searchsorted(z['f1'],d+1);assert z['f1'][j]==d+1;raw=z['mask1'][j]
basis=tuple(math.r['basis']({'x':x,'mask':np.array([raw],'i4')},s) for s in (0,1))
# Fixture only: no archive model can provide the untrained joint heads yet.
clock=now-1
c=SimpleNamespace(dt=np.array([now]),d=np.array([d]),native_basis=basis,math=math,has_true_masks=True,lane_identity=lambda o:(o[0][:2] if o[1]=='own' else o[0][2:]))
r=ReciprocalR99(c);fusion=JointFusion(r)
def publication(mode,o,i,st,banks,authorized=False):
    b,s=c.lane_identity(o);roles=dict(direct=np.arange(4,dtype='f4')/10+(b*2+s)/10,economic=np.array([.3,.7],'f4'))
    if b:roles['orientation']=np.array([.4],'f4')
    return Publication(mode,o,i,now,st,clock,MappingProxyType(roles))
c.adaptive_publication=publication
pubs={o:publication(1,o,0,6,None) for o in ORIGINS}
heads={r:np.array([.1,.2,.3,.4],'f4')+(k/10) for k,r in enumerate(SIDES)}
# Deliberate test-only nonzero sensitivity to every receiver. No fitted weights.
F,base=fusion.features(1,0,0,6,pubs,heads,clock)
weights=np.zeros((len(F),4),'f4');weights[-24:,0]=np.arange(1,25)/100
banks={s:JointHead(s,1,clock,weights) for s in (0,1)}
a=fusion.predict(1,0,6,pubs,heads,clock,banks);scores=fusion.scores(1,pubs,a)
changed=[]
for recipient in SIDES:
    h={k:v.copy() for k,v in heads.items()};h[recipient][0]+=1
    b=fusion.predict(1,0,6,pubs,h,clock,banks);z=fusion.scores(1,pubs,b)
    assert np.all(z!=scores),recipient;changed.append(list(recipient))
for s in (0,1):
    expected=math.reference_score(1,a[s],pubs[((0,s,-1,0),'own')].values['economic'],pubs[((1,s,-1,0),'own')].values['orientation'])
    assert np.isclose(scores[0,s],expected)
# Bind original fit only, using a test-only matured-label fixture (not research data).
c.lane=lambda *args:{'rows':{'direct':(np.array([0]),np.empty((1,318)),np.array([[1.,2.,3.,4.]],'f4'))}}
c.source_book=lambda *args:(1,None,np.array([6]),None,None,None,None)
ix,job=fusion.fit_arguments(1,0,now+1,lambda *args:(pubs,heads,clock));assert ix==(0,) and job.args[2]==180 and r.fit_function is math.r['fit'];np.testing.assert_array_equal(job.args[0][0],F);np.testing.assert_array_equal(job.args[1][0],np.array([1,2,3,4],'f4')-base)
# Real ordinary OperationalR99Port's policy method; source forecasts are
# controlled fixtures, not predictions from trained banks. Use real router.
class Bank:
    trained_before_ms=clock
    def validate(self,*args,**kw):return None
origin_banks={(mode,o,role):Bank() for mode in (0,1) for o in ORIGINS for role in (('direct','economic') if c.lane_identity(o)[0]==0 else ('direct','economic','orientation'))}
coops={};joint={}
for mode in (0,1):
    coops[mode]={}
    for recipient in SIDES:
        f,_=r.features(mode,recipient,0,6,{o:publication(mode,o,0,6,None) for o in r.origins[recipient]});coops[mode][recipient]=CooperativeHead(recipient,mode,clock,len(f),np.zeros((len(f),4),'f4'),'native-nine-source','independent-native-cooperative')
    joint[mode]={s:JointHead(s,mode,clock,weights) for s in (0,1)}
port=OperationalR99Port.__new__(OperationalR99Port);port.month=1;port.current_connection=lambda:(c,r,None);port.source=SimpleNamespace(rows=[dict(d=d,dt=now,t=t,p=p,raw_mask=raw,original_policy_out=np.tile(p[:,None],(1,16))) ]);port.last=(d,{});port.provider=object();port.publication_sink=lambda *a:None;port.native_router=FiveVariantRouter(core)
def domain(stage):
    return {m:dict(banks=origin_banks,cooperative_banks=coops[m],**({'joint_banks':joint[m]} if stage>=2 else {}),provenance='independent-native-forward-publication') for m in (0,1)}
with tempfile.TemporaryDirectory() as tmp:
    store=SimpleNamespace(directory=Path(tmp));writer=NativeForwardWriter(store,1)
    port.last_candidate=port.consume_candidates(domain(1),authorized=True);assert not port.last_candidate
    first=port.prefill_publication(d,now)[0];assert len(first)==14 and all('six_cooperative_values' in v and 'scores' not in v for v in first.values())
    writer(1,d,0,now,{},first);blob=writer.db.execute('SELECT evidence FROM offers').fetchone()[0];z=np.frombuffer(zlib.decompress(blob),FORWARD_DTYPE)[0];assert z['cooperative_present'].all() and not z['joint_present'].any()
    # Read back actual six-head stage via original forward evidence accessor.
    reader=NativeForwardEvidence.__new__(NativeForwardEvidence);reader.c=c;reader.r={'format':FORWARD_FORMAT};reader.row=lambda i:z
    pp,hh,cc=reader.joint_teacher(1,0,6);assert set(pp)==set(ORIGINS) and set(hh)==set(SIDES) and cc==clock
    try:reader.calibration(1)
    except ValueError:pass
    else:raise AssertionError('six-head-only output promoted to calibration')
    writer.close()
    writer=NativeForwardWriter(store,1)
    port.last_candidate=port.consume_candidates(domain(2),authorized=True);assert not port.last_candidate
    final=port.prefill_publication(d,now)[0];assert len(final)==14 and all('joint_actual_values' in v and 'scores' in v for v in final.values())
    writer(1,d,0,now,{},final);blob=writer.db.execute('SELECT evidence FROM offers').fetchone()[0];z=np.frombuffer(zlib.decompress(blob),FORWARD_DTYPE)[0];assert z['joint_present'].all() and z['cooperative_present'].all()
    reader.row=lambda i:z;reader.c.month=1;cal=reader.calibration(1);assert cal['scores'].shape==(2,1,7,2)
    for st in range(7):np.testing.assert_array_equal(cal['scores'][:,0,st],final[1,st]['scores'])
    reader.r={'format':LEGACY_FORWARD_FORMAT}
    try:reader.calibration(1)
    except ValueError:pass
    else:raise AssertionError('old first-stage score accepted as final joint calibration')
    writer.close()
    # Actual calibrated router branch (fixture thresholds only). No authority.
    spec=domain(2)
    for m in (0,1):spec[m].update(thresholds={name:np.array([-100.,-100.]) for name,*_ in CONFIG},thresholds_trained_before_ms=clock,provenance='independent-native-joint-forward-calibration')
    port.native_router=FiveVariantRouter(core);port.last_candidate=port.consume_candidates(spec,authorized=True);assert len(port.last_candidate)==10
    spec[0].pop('joint_banks')
    try:port.consume_candidates(spec,authorized=True)
    except ValueError:pass
    else:raise AssertionError('partial cooperative stage allowed to route')
# In-fit/missing specialist publication rejected.
for bad in ({k:v for k,v in heads.items() if k!=(2,1)},):
    try:fusion.features(1,0,0,6,pubs,bad,clock)
    except ValueError:pass
    else:raise AssertionError('missing recipient accepted')
try:fusion.features(1,0,0,6,pubs,heads,now)
except ValueError:pass
else:raise AssertionError('in-fit six-head publication accepted')
receipt=dict(native_source_offer=d,original_geometry_width=int(basis[0].shape[1]),joint_feature_width=len(F),six_receiver_perturbation_tests=len(changed),seven_state_both_schedule_surfaces=14,original_router_variant_outputs=10,source_solver_bound=True,raw_and_first_stage_not_calibrated=True,complete_joint_publication_roundtrip=True,legacy_calibration_rejected=True,missing_and_immature_recipient_rejected=True,new_fit=False,fixture_only=True,authority_changed=False)
(W/'joint_fusion_closure_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
