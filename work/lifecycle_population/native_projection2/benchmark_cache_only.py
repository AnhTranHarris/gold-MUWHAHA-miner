from pathlib import Path
import os,subprocess,time,resource,json
D=Path(__file__).resolve().parent
for label,trace in (('cache_only_trace',1),('C1',0),('C2',0)):
    print('RUN',label,flush=True)
    env=dict(os.environ,TL_RECORD_BLOCKS='0',TL_R4_CODE_CACHE='1',TL_V5V7_CANDIDATE='1',TL_V5V7_TIMING='1',TL_SOURCE_TRACE=str(trace))
    before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.monotonic()
    with (D/(label+'.log')).open('w') as log:
        subprocess.run(['bash',str(D/'launch.sh'),'january',str(D/label),'--prefix','30000'],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    result=dict(launch_wall_s=time.monotonic()-start,launch_cpu_user_s=after.ru_utime-before.ru_utime,launch_cpu_system_s=after.ru_stime-before.ru_stime)
    (D/(label+'.time')).write_text(json.dumps(result)+'\n')
    print(label,result,flush=True)
