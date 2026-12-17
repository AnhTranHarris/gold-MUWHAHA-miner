"""Test detach/pause/resume, same live PID and exact cumulative worker state,
using the original RunControl; synthetic worker, not a trading run."""
from pathlib import Path
import json,sys,time,subprocess,tempfile
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from resident import launch,status,signal,atomic,read
from run_control import RunControl

def worker(out):
    control=RunControl(out);total=0
    for i in range(1,41):
        total+=i*i
        control.checkpoint({'received':i,'checksum':total})
        time.sleep(.035)
    control.finish(True)

def await_state(out,predicate,timeout=10):
    stop=time.monotonic()+timeout
    while time.monotonic()<stop:
        s=status(out)
        if predicate(s):return s
        time.sleep(.02)
    raise RuntimeError(f'Failed to reach requested condition: {status(out)}')

def test():
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/'run'
        # Independent controller process exits immediately after launch.
        subprocess.run([sys.executable,str(Path(__file__).resolve()),'controller',str(out)],check=True,stdout=subprocess.DEVNULL)
        live=await_state(out,lambda s:s['worker_live'] and (s['received'] or 0)>=5)
        pid=live['worker_pid'];signal(out,'pause')
        paused=await_state(out,lambda s:s['status']=='paused')
        assert paused['worker_pid']==pid and paused['worker_live']
        frozen=paused['received'];time.sleep(.15)
        again=status(out);assert again['received']==frozen and again['worker_pid']==pid
        signal(out,'resume')
        done=await_state(out,lambda s:s['status']=='engineering_complete' and not s['worker_live'])
        assert done['exit_code']==0 and done['progress']['received']==40 and done['progress']['checksum']==sum(i*i for i in range(1,41))
        try:launch(out,['false'])
        except RuntimeError:reuse_rejected=True
        else:raise AssertionError('Existing run incorrectly reused')
        lost=Path(tmp)/'lost';lost.mkdir()
        record=read(out/'resident.json');record['supervisor']['boot_id']='simulated-reboot'
        atomic(lost/'resident.json',record)
        state=status(lost);assert state['status']=='process_lost' and not state['worker_live']
        try:signal(lost,'resume')
        except RuntimeError:stale_rejected=True
        else:raise AssertionError('Lost worker incorrectly resumed')
        print(json.dumps(dict(scope='synthetic stateful worker with original RunControl, same Linux host',controller_exited=True,same_pid_across_pause_resume=True,paused_frontier=frozen,finished_frontier=40,checksum=done['progress']['checksum'],expected_checksum=sum(i*i for i in range(1,41)),duplicate_run_rejected=reuse_rejected,stale_boot_resume_rejected=stale_rejected),indent=2))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':worker(Path(sys.argv[2]))
    elif len(sys.argv)>1 and sys.argv[1]=='controller':launch(Path(sys.argv[2]),[sys.executable,str(Path(__file__).resolve()),'worker',sys.argv[2]])
    else:test()
