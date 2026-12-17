"""Detached historical research runner on a durable Linux host.
Same-process native-state continuity; never claims restart of a lost heap.
No live brokerage calls or automatic restart. Uses original RunControl.
"""
from pathlib import Path
import argparse,fcntl,json,os,subprocess,sys,time,uuid
D=Path(__file__).resolve().parent

def atomic(path,obj):
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('w') as f:
        json.dump(obj,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
    fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)

def read(path):
    return json.loads(path.read_text()) if path.exists() else None

def boot():
    return Path('/proc/sys/kernel/random/boot_id').read_text().strip()

def identity(pid):
    try:
        a=Path(f'/proc/{pid}/stat').read_text().rpartition(') ')[2].split()
        if len(a)<20 or a[0]=='Z':return None
        return dict(pid=pid,start_ticks=int(a[19]),boot_id=boot())
    except (OSError,ValueError):
        return None

def alive(who):
    return bool(who and identity(int(who['pid']))==who)

def launch(out,command):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    with (out/'resident.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if any((out/n).exists() for n in ('resident.json','resident_worker.json','progress.json','control.json','trades.csv','PAUSE','STOP')):
            raise RuntimeError('Output already has a run or control state; choose a new directory')
        run_id=uuid.uuid4().hex
        with (out/'resident.log').open('ab',buffering=0) as log:
            worker=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'_supervise',str(out),run_id,*command],
                stdin=subprocess.DEVNULL,stdout=log,stderr=log,close_fds=True,start_new_session=True)
        who=identity(worker.pid)
        if who is None:raise RuntimeError('Supervisor exited before its process identity was established')
        atomic(out/'resident.json',dict(run_id=run_id,supervisor=who,command=command,created=time.time(),scope='same-host same-process continuity; not native heap serialization'))
    return status(out)

def supervise(out,run_id,command):
    out=Path(out).resolve()
    record=dict(run_id=run_id,supervisor=identity(os.getpid()),started=time.time())
    try:
        proc=subprocess.Popen(command,stdin=subprocess.DEVNULL,close_fds=True)
        record.update(worker=identity(proc.pid),status='running')
        atomic(out/'resident_worker.json',record)
        code=proc.wait()
        record.update(status='exited',exit_code=code,finished=time.time())
        atomic(out/'resident_worker.json',record)
        return code
    except BaseException as exc:
        record.update(status='launch_failed',error=type(exc).__name__,finished=time.time())
        atomic(out/'resident_worker.json',record)
        return 1

def status(out):
    out=Path(out).resolve()
    r=read(out/'resident.json');w=read(out/'resident_worker.json');c=read(out/'control.json');p=read(out/'progress.json')
    if not r:raise RuntimeError('No resident run record')
    if w and w['run_id']!=r['run_id']:raise RuntimeError('Resident run record mismatch')
    live=alive(r['supervisor'])
    child=bool(w and alive(w.get('worker')))
    state='starting' if live and not w else 'running' if live and child else 'process_lost'
    if state=='running' and c and c.get('pid')==w['worker']['pid']:
        state=c.get('status','running')
    if w and w.get('status') in ('exited','launch_failed'):
        if w.get('exit_code')==0 and c and c.get('status') in ('engineering_complete','month_complete'):
            state=c['status']
        else:state='stopped' if c and c.get('status')=='stopped' else 'failed'
    return dict(output=str(out),status=state,supervisor_live=live,worker_live=child,worker_pid=w.get('worker',{}).get('pid') if w and w.get('worker') else None,
                received=c.get('received') if c else None,progress=p,exit_code=w.get('exit_code') if w else None,
                native_state='in_process_only' if child else 'not_available; use original verified chronological replay if interrupted')

def signal(out,action):
    out=Path(out).resolve()
    with (out/'resident.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        s=status(out)
        if not s['supervisor_live'] or not s['worker_live']:raise RuntimeError('No proven live worker; no resume/restart performed')
        if action=='pause':(out/'PAUSE').touch()
        elif action=='resume':
            if (out/'STOP').exists():raise RuntimeError('Stop requested; cannot resume')
            (out/'PAUSE').unlink(missing_ok=True)
        elif action=='stop':(out/'STOP').touch()
        else:raise ValueError(action)
    return status(out)

def main():
    if len(sys.argv)>1 and sys.argv[1]=='_supervise':
        return supervise(Path(sys.argv[2]),sys.argv[3],sys.argv[4:])
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    st=sub.add_parser('start');st.add_argument('out',type=Path);st.add_argument('mode',choices=('january','protected_month'));st.add_argument('options',nargs=argparse.REMAINDER)
    for k in ('status','pause','resume','stop'):
        q=sub.add_parser(k);q.add_argument('out',type=Path)
    a=p.parse_args()
    if a.action=='start':
        args=list(a.options)
        if args and args[0]=='--':args=args[1:]
        if any(x=='--out' or x.startswith('--out=') for x in args):raise ValueError('Output is set by resident supervisor')
        command=['bash',str(D/'launch.sh'),a.mode]
        command+=([str(a.out.resolve())] if a.mode=='january' else ['--out',str(a.out.resolve())])+args
        s=launch(a.out,command)
    elif a.action=='status':s=status(a.out)
    else:s=signal(a.out,a.action)
    print(json.dumps(s,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
