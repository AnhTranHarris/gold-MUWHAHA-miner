"""Serial ABBA, identical source tape and runtime settings; independent processes."""
from pathlib import Path
import os,subprocess,time,resource,json
D=Path(__file__).resolve().parent
for label in ('A1','B1','B2','A2'):
    c=str(int(label.startswith('B')))
    print('RUN',label,flush=True)
    env=dict(os.environ,TL_RECORD_BLOCKS=c,TL_R4_CODE_CACHE=c,TL_V5V7_CANDIDATE='1',TL_V5V7_TIMING='1')
    before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.monotonic()
    with (D/(label+'.log')).open('w') as log:
        subprocess.run(['bash',str(D/'launch.sh'),'january',str(D/label),'--prefix','30000'],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    end=time.monotonic();after=resource.getrusage(resource.RUSAGE_CHILDREN)
    result=dict(launch_wall_s=end-start,launch_cpu_user_s=after.ru_utime-before.ru_utime,launch_cpu_system_s=after.ru_stime-before.ru_stime)
    (D/(label+'.time')).write_text(json.dumps(result)+'\n')
    print(label,result,flush=True)
