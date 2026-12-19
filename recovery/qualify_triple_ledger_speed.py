#!/usr/bin/env python3
"""Bounded, reproducible FULL-scope speed gate; never promotes trading code.

Run in the restored project checkout. Reuse the immutable reference tape and
successful protected control. A failed/slower candidate cannot consume further
qualification time once its wall-clock budget is exceeded. Its files remain.
"""
import argparse, hashlib, json, os, pathlib, re, signal, subprocess, sys, time
ROOT=pathlib.Path(__file__).resolve().parent.parent
W=ROOT/'work/lifecycle_population/warm_lifecycle'
TAPE=ROOT/'recovery/wu31_received_m4.bin'
CONTROL='wu46_control45k'
PIN='bc868e6b8bd4c85584dce70196ee9cbd52826d71134c5eb01955a33c2b2d79fb'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def progress(path):
    rows=[json.loads(l) for l in path.read_text().splitlines() if l.startswith('{"month":')]
    if len(rows)<2 or rows[-1]['received']!=45000:raise ValueError('incomplete chronological workload')
    lo,hi=rows[0],rows[-1]
    assert lo['received']==196 and hi['required']==45000
    return (hi['received']-lo['received'])/(hi['elapsed_s']-lo['elapsed_s']),hi
def wall(path):
    m=re.search(r'real\s+(\d+)m([\d.]+)s',path.read_text())
    if not m:raise ValueError('missing measured wall time')
    return int(m[1])*60+float(m[2])
def run(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--candidate',required=True,help='new directory name under warm_lifecycle')
    p.add_argument('--flag',action='append',default=[],help='candidate opt-in TL_NAME=value')
    p.add_argument('--compare-only',action='store_true')
    p.add_argument('--log',type=pathlib.Path)
    p.add_argument('--time-file',type=pathlib.Path)
    p.add_argument('--min-gain',type=float,default=.05)
    a=p.parse_args(argv)
    if not re.fullmatch(r'[A-Za-z0-9_.-]+',a.candidate) or a.candidate in ('.','..',CONTROL):p.error('new simple candidate name required')
    if not 0<=a.min_gain<=2:p.error('min gain outside qualification range')
    out=W/a.candidate;log=a.log or ROOT/'recovery'/f'{a.candidate}.log';tim=a.time_file or ROOT/'recovery'/f'{a.candidate}.time'
    assert sha(TAPE)==PIN,'reference tape SHA mismatch'
    ref_warm,ref=progress(ROOT/'recovery/wu46_control.log')
    ref_wall=wall(ROOT/'recovery/wu46_control.time')
    result={'protected':CONTROL,'candidate':a.candidate,'tape_sha256':PIN,'quotes':45000,
            'reference_warm_qps':ref_warm,'reference_wall_s':ref_wall,'min_gain':a.min_gain,
            'automatic_promotion':False,'status':'REJECTED'}
    # Do not silently change the full execution/report workload.
    if not a.compare_only:
        if out.exists() or log.exists() or tim.exists():p.error('candidate outputs already exist; use compare-only or a fresh name')
        env=dict(os.environ)
        # Prevent stale research flags leaking from interactive sessions.
        for k in tuple(env):
            if k.startswith('TL_'):del env[k]
        env.update(TL_WU37_BENCHMARK='1',TL_WU35_PARENT=str(W/'wu34_april45k'),
                   TL_COMPONENT_AT='10000',TL_LIFECYCLE_AT='10000',TL_DOWNSTREAM_AT='10000,12000',TL_WU31_RETEST_PARENT='0')
        for flag in a.flag:
            k,sep,v=flag.partition('=')
            if not sep or not re.fullmatch(r'TL_WU\d+_[A-Z0-9_]+',k):p.error('only new candidate research flag permitted')
            if k in env or k in ('TL_WU48_SAMPLE','TL_WU40_NATIVE_PROFILE'):p.error('cannot override protected scope or enable profiling')
            env[k]=v
        budget=ref_wall/(1+a.min_gain)
        result['candidate_wall_budget_s']=budget
        start=time.monotonic()
        with log.open('xb') as f:
            proc=subprocess.Popen(['bash',str(ROOT/'recovery/run_wu44_candidate.sh'),'--received-tape',str(TAPE),'--engineering-prefix','45000','--out',str(out)],cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
            try:code=proc.wait(timeout=budget)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                result.update(status='REJECTED_WALL_BUDGET',elapsed_s=time.monotonic()-start)
                print(json.dumps(result,indent=2));return 1
        elapsed=time.monotonic()-start;minutes,seconds=divmod(elapsed,60)
        tim.write_text(f'real\t{int(minutes)}m{seconds:.6f}s\n')
        result['exit_code']=code
        if code!=0:print(json.dumps(result|{'status':'REJECTED_RUN_ERROR'},indent=2));return 1
    try:
        warm,last=progress(log);elapsed=wall(tim)
        result.update(candidate_warm_qps=warm,candidate_wall_s=elapsed,
                      candidate_end_to_end_qps=45000/elapsed,reference_end_to_end_qps=45000/ref_wall,
                      offers=last['offers'],closed_trades=last['closed_trades'])
        if warm<ref_warm*(1+a.min_gain) or elapsed>ref_wall/(1+a.min_gain):
            result['status']='REJECTED_THROUGHPUT'
        elif not (out/'receipt.json').is_file():
            result['status']='REJECTED_MISSING_RECEIPT'
        elif (last['offers'],last['closed_trades'])!=(ref['offers'],ref['closed_trades']):
            result['status']='REJECTED_TRADE_COUNT'
        else:
            q=subprocess.run([sys.executable,str(ROOT/'recovery/wu38_speed_qc.py'),CONTROL,a.candidate],cwd=ROOT,capture_output=True,text=True,timeout=120)
            if q.returncode:raise ValueError('full output equivalence failed: '+q.stderr[-400:])
            for name in ('wu33_observer_events.jsonl','wu33_grid_witnesses.jsonl'):
                if sha(W/CONTROL/name)!=sha(out/name):raise ValueError('witness mismatch '+name)
            result['exact_quality']=json.loads(q.stdout)
            result['status']='ELIGIBLE_FOR_REVIEW'
    except (ValueError,AssertionError,OSError,subprocess.TimeoutExpired) as e:
        result.update(status='REJECTED_QC',error=str(e))
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='ELIGIBLE_FOR_REVIEW' else 1
if __name__=='__main__':sys.exit(run())
