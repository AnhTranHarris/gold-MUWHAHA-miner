import sys, time, subprocess, psutil, json, resource, os
from pathlib import Path
label=sys.argv[1];cmd=sys.argv[2:]
timeline=[];start=time.monotonic()
with open(label+'.log','w') as o:
 p=subprocess.Popen(cmd,stdout=o,stderr=subprocess.STDOUT)
 proc=psutil.Process(p.pid)
 while p.poll() is None:
  try:
   kids=[proc]+proc.children(recursive=True);rss=0;detail=[]
   for k in kids:
    try:
     m=k.memory_info();rss+=m.rss;detail.append([k.pid,k.name(),m.rss,m.vms,k.cpu_times().user+k.cpu_times().system])
    except psutil.Error:pass
   timeline.append([round(time.monotonic()-start,3),rss,detail])
  except psutil.Error:pass
  time.sleep(.25)
 rc=p.wait()
d={'cmd':cmd,'returncode':rc,'total_wall_s':time.monotonic()-start,'peak_tree_rss':max((x[1] for x in timeline),default=0),'peak_single_process_rss':max((k[2] for x in timeline for k in x[2]),default=0),'max_rss_rusage_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'samples':timeline}
Path(label+'.monitor.json').write_text(json.dumps(d,indent=1))
print(label,rc,d['total_wall_s'],d['peak_tree_rss'],d['peak_single_process_rss'],flush=True)
sys.exit(rc)
