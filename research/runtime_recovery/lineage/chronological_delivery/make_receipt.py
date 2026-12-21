"""Seal measured connected and independently checked replay evidence."""
from pathlib import Path
import hashlib,json,re,sys,numpy as np
w=Path(sys.argv[1]).resolve();b=Path(sys.argv[2]).resolve()
def pipeline(tag):return w/tag/"lineage/native_source_graph"
def compare(a,c):
 p,q=pipeline(a),pipeline(c);checks={}
 for f in sorted(p.glob(a+".*")):
  if f.suffix==".json":continue
  g=q/f.name.replace(a+".",c+".")
  if f.suffix==".npz":
   with np.load(f) as x,np.load(g) as y:
    assert x.files==y.files
    for k in x.files:checks[f.name.removeprefix(a+".")+":"+k]=x[k].tobytes()==y[k].tobytes()
  else:checks[f.name.removeprefix(a+".")]=f.read_bytes()==g.read_bytes()
 assert len(checks)==25 and all(checks.values()),(a,c,checks)
 return checks
def numdict(s):return {k:int(v) for k,v in re.findall(r"(\w+)=(\d+)",s)}
def run(tag):
 s=(w/(tag+".log")).read_text();m=json.loads((pipeline(tag)/(tag+".json")).read_text());src=json.loads((pipeline(tag)/(tag+".source.json")).read_text())
 j=dict(metrics=m,grade_qps=float(re.search(r'"end_to_end_qps": ([\d.]+)',s).group(1)),authorization=json.loads(re.search(r"EXECUTION_AUTHORIZATION (\{[^\n]+\})",s).group(1)),source_contract={k:src[k] for k in ("coverage","fit_called","retrospective_direction","external_offer_rows_supplied","original_fallback_used")})
 j["stages"]={k:{"calls":int(n),"ns":int(t)} for k,n,t in re.findall(r"UPSTREAM_PROFILE (\w+) calls=(\d+) ns=(\d+)",s)}
 j["agendas"]={k:numdict(v) for k,v in re.findall(r"CHRONO_AGENDA (\w+) ([^\n]+)",s)}
 if j["agendas"]:
  j["agenda_aggregate"]={k:sum(v[k] for v in j["agendas"].values()) for k in ("legacy_visits","wakes","avoided","gap_wakes")}
  j["maturity"]=numdict(re.search(r"CHRONO_MATURITY ([^\n]+)",s).group(1))
  assert j["maturity"]["full_prefix_copies"]==0
 j["resident"]=json.loads(re.search(r"RESIDENT (\{[^\n]+\})",s).group(1))
 j["source_heads"]=json.loads(re.search(r"UPSTREAM_REDESIGN (\{[^\n]+\})",s).group(1))["source_heads"]
 j["analog"]=json.loads(re.search(r"R46_COMPACT_RECEIPT (\{[^\n]+\})",s).group(1))
 if "NATIVE_LANE_QC " in s:j["lane_qc"]=json.loads(re.search(r"NATIVE_LANE_QC (\{[^\n]+\})",s).group(1))
 j["log_sha256"]=hashlib.sha256(s.encode()).hexdigest()
 return j
tags=sys.argv[3:];runs={t:run(t) for t in tags}
pairs=[("control90","chrono90"),("control90","chronocheck"),("control60","chrono60"),("controlgap","chronogap"),("controlgap","chronogapfast"),("control90","chronorepeat")]
comparisons={a+"__"+c:compare(a,c) for a,c in pairs if a in runs and c in runs}
for t in ("chronocheck","chronogap"):
 assert runs[t]["maturity"]["reference"]>0 and runs[t]["lane_qc"]
for t in ("chrono90","chrono60","chronogapfast","chronorepeat"):
 if t in runs:
  assert runs[t]["maturity"]["reference"]==0
  assert runs[t]["analog"]["raw_teacher_banks_loaded"]==0 and runs[t]["analog"]["runtime_fit_calls"]==0
def timed(a,c):
 x,y=runs[a],runs[c];ks=["transition","stress","probe_due","V16"]
 return dict(control_qps=x["grade_qps"],candidate_qps=y["grade_qps"],difference_pct=100*(y["grade_qps"]/x["grade_qps"]-1),stages={k:{"control_s":x["stages"][k]["ns"]/1e9,"candidate_s":y["stages"][k]["ns"]/1e9,"reduction_pct":100*(1-y["stages"][k]["ns"]/x["stages"][k]["ns"])} for k in ks})
timing={a+"__"+c:timed(a,c) for a,c in pairs if a in runs and c in runs and c not in ("chronocheck","chronogap")}
synthetic=(w/"agenda_test.log").read_text();assert "PASS transition state equivalence on 40000 irregular quotes, 2342 rows" in synthetic
stat=dict(parent_commit="d6c7752036c4531641ca3b6fa32ff4a01f8493e7",parent_archive_sha256="7bada6c243424fe3fe922bef5f3646e15fb8e2d149f4b0888c0d5c09681e6828",status="research_candidate_absolute_throughput_gate_not_met",distinct_real_quotes=158000,reference_runs=["chronocheck","chronogap"],synthetic_transition_test=synthetic,runs=runs,comparisons=comparisons,comparison_summary={k:{"exact":sum(v.values()),"total":len(v),"changed":[a for a,b in v.items() if not b]} for k,v in comparisons.items()},timing=timing,contracts={
 "agendas":"absolute source identities, exactly one cancellable deadline per row plus movement/gap/next-tick sets; original ordinal delivery; no suppressed opportunity evaluations; historical visits estimated via active population at source advance; V9/V10 shared agenda is conservative versus two separate old pending sets",
 "transition":"independent 1s and 3s fixed clocks, 5s movement clock, immediate gap expiry, next quote execution, strict 15/30s maturity; synthetic state differential test plus runtime agenda coverage assertions",
 "V8":"independent 100/250/500ms delayed fill and strict 30s maturity",
 "V9_V10":"one shared frame path witness and distinct native output arrays",
 "V11":"independent event fill, strict 30s label and inclusive 32s teacher maturity; original model-family reset",
 "R1_R3_V4":"single native chronological traversal, 24 directional R1 scalars, two metadata scalars, four execution marks and exit ordinals, twelve V4 fields; original callbacks used only in diagnostic mode; equality exact incl NaNs",
 "V16":"two direct R64/R61 parent fields and latest probe identity; full record only authorized nonempty offer union",
 "memory":"no additional historical data retention; unchanged rolling ledgers, finite adaptation and inherited counterfactual exceptions",
 "source":"all inherited authority and family selection unchanged"},
 limitations=["Measured stage timings include real specialist work and host variation, not exclusively polling; transition remains expensive because genuine trigger/head inference is still required. V16 timing did not materially improve.","No price/quote subsampling or threshold changes; equality is observed on tested replays and direct diagnostic comparisons, not a proof of all unseen inputs.","Full 71,794,750 quote population, independent walk-forward survivability, profitability, arbitrary-date family coverage and MT5/live qualification are unproven.","The source plane still scans separate V9/V10/V12/V16/etc witnesses, and the previously approved 125-second specialist counterfactual and inherited V18/V19–V21 infinite decay are unchanged."])
rebuilt=w/"rebuildcheck/engine_aovl_native_retention.so"
if rebuilt.exists():
 artifact=b/"candidate/engine_aovl_historical_independence.so"
 h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 assert h(rebuilt)==h(artifact)
 stat["independent_rebuild"]={"binary_sha256":h(artifact),"byte_identical":True,"protected_runtime_modified":False}
(b/"receipts/chronological_delivery_receipt.json").write_text(json.dumps(stat,indent=2)+"\n")
print(json.dumps({"comparisons":stat["comparison_summary"],"timing":stat["timing"],"agendas":runs["chrono90"]["agenda_aggregate"],"maturity":{k:runs[k]["maturity"] for k in ("chrono90","chronocheck","chrono60","chronogap")}},indent=2))
