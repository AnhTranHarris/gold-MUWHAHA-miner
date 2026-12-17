"""Long-resident, full-population campaign. Every month starts at its original
received tick 0, verifies any committed prefix, then extends it. Independent
original monthly cold starts permit parallel processes; no within-month split.
No strategy grading or fitting until all nine complete receipts exist.
"""
from pathlib import Path
import argparse,json,os,shutil,subprocess,sys,time
D=Path(__file__).resolve().parent;W=D.parent/'runtime/triple_ledger_cumulative'
PINS=json.loads((D/'nine_month_tapes.json').read_text());GIB=1<<30
a=argparse.ArgumentParser()
a.add_argument('--parallel',type=int,default=1)
a.add_argument('--profit-weight',type=float,default=4.)
a.add_argument('--work-unit-seconds',type=float,default=0,help='0: sustained until all months or controlled stop')
a.add_argument('--min-free-gib',type=float,default=1.5)
a.add_argument('--min-disk-gib',type=float,default=2.)
a.add_argument('--spool-dir',type=Path,help='Existing spacious local disk for native file-backed allocations')
a.add_argument('--spool-threshold',type=int,default=32*1024*1024)
a.add_argument('--control-dir',type=Path,default=D/'wu08/resident')
a.add_argument('--spill-max-gib',type=float,default=2.5,help='maximum additional file-backed native allocation, ordinary allocation after cap')
a.add_argument('--plan',action='store_true')
a.add_argument('--month-order',default='8,9,3,4,5,1,2,6,7',help='All nine months, in the selected execution order; no quote omission')
args=a.parse_args()
try: order=tuple(int(m) for m in args.month_order.split(','))
except ValueError: a.error('--month-order must contain every month 1–9 once')
if sorted(order)!=list(range(1,10)):a.error('--month-order must contain every month 1–9 once')
if args.parallel<1 or args.parallel>9:raise SystemExit('parallel must be 1–9')
if args.min_free_gib<=0 or args.min_disk_gib<=0:raise SystemExit('positive safety headroom required')
env=dict(os.environ,LD_LIBRARY_PATH=str(W)+(':'+os.environ['LD_LIBRARY_PATH'] if os.environ.get('LD_LIBRARY_PATH') else ''))
if os.getenv('TL_WU10')=='1':
 if not (D/'wu10'/'QUALIFIED').is_file():raise SystemExit('WU10 qualification marker absent')
 env['LD_LIBRARY_PATH']=str(D/'wu10'/'overrides')+':'+env['LD_LIBRARY_PATH']
 env.update(TL_R62_EXACT='1',OMP_WAIT_POLICY='PASSIVE',GOMP_SPINCOUNT='0')
 print('WU10 compiled V6/V7 and frozen model worker selected',flush=True)

if not args.spool_dir:raise SystemExit('WU06 requires a real local file-backed spool directory')
if args.spill_max_gib<=0:raise SystemExit('positive spill capacity required')
if args.spool_dir:
 args.spool_dir=args.spool_dir.resolve();args.spool_dir.mkdir(parents=True,exist_ok=True)
 env.update(TL_NATIVE_SPOOL_DIR=str(args.spool_dir),TL_NATIVE_SPOOL_THRESHOLD=str(args.spool_threshold),TL_SPILL_DIR=str(args.spool_dir),TL_SPILL_MAX_BYTES=str(int(args.spill_max_gib*GIB)),TL_SPILL_RESERVE_BYTES=str(int(args.min_disk_gib*GIB)))
 env['LD_PRELOAD']=str(D/'wu06/native_spill.so')+(':'+env['LD_PRELOAD'] if env.get('LD_PRELOAD') else '')
def folder(m):return D/f'm{m:02}_{PINS[str(m)]["quotes"]}_profit-baseline_{args.profit_weight}_fast'
def committed(m):
 p=folder(m)/'received/progress.json';r=folder(m)/'receipt.json';q=PINS[str(m)]['quotes']
 if r.exists():
  v=json.loads(r.read_text());assert v['full_month'] and v['quotes']==q and v['loss_decision_authority']==0 and v['profit_weight']==args.profit_weight
  return dict(received=q,required=q,complete=True,offers=v['offers'])
 if p.exists():
  v=json.loads(p.read_text());assert v['required']==q and 0<=v['received']<=q
  return dict(v,complete=False)
 return dict(received=0,required=q,complete=False,offers=0)
def available():
 try:
  m=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
 except (OSError,StopIteration):
  m=os.sysconf('SC_AVPHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')
 try:
  cap=Path('/sys/fs/cgroup/memory.max').read_text().strip()
  if cap!='max':m=min(m,max(0,int(cap)-int(Path('/sys/fs/cgroup/memory.current').read_text())))
 except (OSError,ValueError):pass
 disks=[shutil.disk_usage(D).free]
 if args.spool_dir:disks.append(shutil.disk_usage(args.spool_dir).free)
 return m/GIB,min(disks)/GIB
def report():
 progress={m:committed(m) for m in range(1,10)}
 x=dict(months=progress,received=sum(p['received'] for p in progress.values()),required=sum(p['required'] for p in progress.values()),complete_months=sum(p['complete'] for p in progress.values()),memory_available_gib=round(available()[0],2),disk_available_gib=round(available()[1],2))
 print(json.dumps(x),flush=True);return x
if args.plan:report();sys.exit(0)
C=args.control_dir.resolve();C.mkdir(parents=True,exist_ok=True)
# Single active supervisor for this campaign: prevents concurrent writers.
import fcntl
lock=(C/'supervisor.lock').open('w')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('A supervisor already owns this campaign')
ctrl=C/'campaign.control';ctrl.write_text('run')
# Existing month initialization is independent, not a portable cross-month fit.
# Prioritize the user's original Jan/Feb/June/July market-structure coverage,
# then every other month, without substituting any partial datasets.
pending=[m for m in order if not committed(m)['complete']]
active={};reason=None;start=time.monotonic()
def launch(m):
 control=C/f'month{m:02}.control';control.write_text('run')
 log=(C/f'month{m:02}.log').open('a',buffering=1)
 log.write(f'\nSTART {time.strftime("%Y-%m-%d %H:%M:%S")}\n')
 cmd=[sys.executable,'-u',str(D/'run_wu08.py'),str(m),'--mode','profit-baseline','--accelerated','--wu02','--v9-exact','--v17-exact','--r1-stream','--r2-stream','--r4-stream','--v5-stream','--r5-vector','--transactional','--profit-weight',str(args.profit_weight),'--control-file',str(control)]
 proc=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
 active[m]=(proc,control,log);print('START MONTH',m,flush=True)
def command_all(cmd):
 for proc,control,log in active.values():
  if proc.poll() is None and control.read_text().strip()!=cmd:control.write_text(cmd)
try:
 while pending or active:
  for m,(p,c,h) in list(active.items()):
   code=p.poll()
   if code is None:continue
   h.close();del active[m]
   if code or not committed(m)['complete']:
    reason=reason or f'month {m} exited incomplete (code {code}); preserve checkpoint'
   else:print('COMPLETE MONTH',m,flush=True)
  if not pending and not active:break
  cmd=ctrl.read_text().strip()
  if cmd not in ('run','pause','stop'):reason=reason or 'unknown campaign command'
  if cmd=='stop':reason=reason or 'operator stop'
  if args.work_unit_seconds and time.monotonic()-start>=args.work_unit_seconds:reason=reason or 'controlled work-unit limit'
  free,disk=available()
  if free<args.min_free_gib or disk<args.min_disk_gib:reason=reason or f'resource headroom: RAM {free:.2f} GiB, disk {disk:.2f} GiB'
  if reason:
   command_all('stop')
   if not active:break
  elif cmd=='pause':
   command_all('pause')
  else:
   command_all('run')
   # Read operator priority before launching a new month; never stop a
   # currently resident month just to reorder the pending queue.
   priority=C/'month_order.json'
   if priority.exists():
    updated=json.loads(priority.read_text())['order']
    if sorted(updated)!=list(range(1,10)):raise ValueError('invalid pending order')
    pending.sort(key=updated.index)
   # Approximate initial worker headroom; actual free-memory guard monitors
   # continuously. File-backed allocation can still need larger local disk.
   while pending and len(active)<args.parallel and free>=args.min_free_gib+2.0 and disk>=args.min_disk_gib:
    launch(pending.pop(0));free-=2
   if pending and not active:reason='insufficient launch headroom'
  report();time.sleep(10)
except KeyboardInterrupt:
 reason='keyboard interrupt';command_all('stop')
finally:
 if active:
  command_all('stop')
  for m,(p,c,h) in active.items():p.wait();h.close()
r=report()
if r['complete_months']!=9:
 print('INCOMPLETE CAMPAIGN —',reason or 'partial frontier','— no training/grade; resume the same full populations',flush=True);sys.exit(0)
subprocess.run([sys.executable,str(D/'grade_full.py'),*[str(folder(m)) for m in range(1,10)]],env=env,check=True)
print('ALL NINE FULL POPULATIONS ACQUIRED; Maximum Loss remains neutral. No automatic model fit or reactivation.',flush=True)
