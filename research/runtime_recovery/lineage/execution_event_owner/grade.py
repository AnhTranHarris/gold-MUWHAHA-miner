"""Fail-closed deterministic regression and separately measured performance gates."""
import argparse,hashlib,json,re,statistics
from pathlib import Path
STABLE_SUFFIXES=(
 '.account','.actual_profit','.corrective.account','.corrective.actual_profit',
 '.corrective.hft','.corrective.lifecycle','.corrective.loss','.corrective.orders',
 '.corrective.plerci','.corrective.release','.corrective.trail','.h06','.hft',
 '.hftshare.json','.lifecycle','.loss','.market.json','.orders','.paired.json',
 '.peer','.plerci','.pred','.projection.npz','.protection.json','.r61','.release',
 '.rolling.json','.source_qc.npy','.trail')
TIMING={'.json':{'setup_s','execution_s','qps','resident_qps','qps_including_setup'},
 '.owner.json':{'native_owner_step_s'},
 '.source.json':{'advance_qps','advance_s','callback_initialization_s','wall_s'}}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def snapshot(root,tag):
 p=root/'lineage/native_source_graph'
 return {suffix:sha(p/(tag+suffix)) for suffix in STABLE_SUFFIXES}
def summaries(root,tag):
 p=root/'lineage/native_source_graph'
 return {s:{k:v for k,v in json.loads((p/(tag+s)).read_text()).items() if k not in fields} for s,fields in TIMING.items()}
def grade(ref,rname,trial,tname):
 a,b=snapshot(ref,rname),snapshot(trial,tname)
 x,y=summaries(ref,rname),summaries(trial,tname)
 diff=[k for k in a if a[k]!=b[k]]
 semantic=[k for k in x if x[k]!=y[k]]
 ref_run=json.loads((ref/'lineage/native_source_graph'/(rname+'.json')).read_text())
 run=json.loads((trial/'lineage/native_source_graph'/(tname+'.json')).read_text())
 if ref_run['quotes']!=run['quotes']:raise ValueError('unequal replay lengths')
 return {'exact_artifacts':len(a)-len(diff),'expected_artifacts':len(a),'different':diff,'semantic_differences':semantic,'hashes':b,'reference_qps':ref_run['qps'],'candidate_qps':run['qps'],'relative_change':run['qps']/ref_run['qps']-1,'pass_exact':not diff and not semantic,'absolute_30k_pass':run['qps']>=30000,'relative_5pct_gate_pass':run['qps']>=.95*ref_run['qps'],'fills':run['entries'],'settled':run['settled'],'end_balance_cents':run['end_balance_cents'],'quotes':run['quotes']}
def read_frontier(path):
 result=[]
 for line in path.read_text().splitlines():
  if not line.startswith('EXECUTION_FRONTIER '):continue
  head,*lanes=line.split(' lane=')
  parse=lambda s:{k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',s)}
  r=parse(head);r['lanes']={z.split()[0]:parse(z) for z in lanes};result.append(r)
 return result
def plateau(log,allowed_mib=64.0):
 rows=read_frontier(log)
 if len(rows)<12:raise ValueError('sustained memory plateau requires >=12 chronological frontiers')
 # Skip the first 200,000 quotes; compare four early/four late real frontiers.
 mature=[r for r in rows if r['quote']>=250000 and r.get('rss_bytes',0)>0]
 if len(mature)<8:raise ValueError('insufficient post-warm-up RSS samples')
 a=statistics.median(r['rss_bytes'] for r in mature[:4])/2**20
 b=statistics.median(r['rss_bytes'] for r in mature[-4:])/2**20
 ax=statistics.mean(r['quote'] for r in mature[:4]);bx=statistics.mean(r['quote'] for r in mature[-4:])
 slope=(b-a)/(bx-ax)*1e6
 final=mature[-1]
 return {'frontiers':rows,'quotes':final['quote'],'first_postwarmup_median_mib':a,'last_median_mib':b,'increase_mib':b-a,'slope_mib_per_million_quotes':slope,'allowed_mib':allowed_mib,'rss_plateau_pass':b-a<=allowed_mib and slope<=allowed_mib,'peak_paired_order_rows':max(l['delivery18'] for r in rows for l in r['lanes'].values()),'peak_paired_context_rows':max(l['ctx_peak'] for r in rows for l in r['lanes'].values()),'peak_paired_H7_witnesses':max(l['delivery12'] for r in rows for l in r['lanes'].values()),'peak_paired_ledger_rows':max(l['book4'] for r in rows for l in r['lanes'].values())}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--reference-tag',required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--candidate-tag',required=True);p.add_argument('--plateau-log',type=Path);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();d=grade(a.reference,a.reference_tag,a.candidate,a.candidate_tag)
 if a.plateau_log:d['plateau']=plateau(a.plateau_log)
 d['promotion_pass']=d['pass_exact'] and d['absolute_30k_pass'] and d['relative_5pct_gate_pass'] and d.get('plateau',{}).get('rss_plateau_pass',False)
 a.out.write_text(json.dumps(d,indent=2)+'\n')
 print(json.dumps({k:v for k,v in d.items() if k not in ('hashes','plateau')},indent=2))
 # Code 2 means engineering candidate not promoted; 1 means behavior regression.
 raise SystemExit(1 if not d['pass_exact'] else 0 if d['promotion_pass'] else 2)
