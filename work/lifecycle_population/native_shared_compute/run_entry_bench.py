from pathlib import Path
import os,subprocess,time,json
D=Path(__file__).resolve().parent
for label,c,tr in [('entry_trace',1,1),('entryA1',0,0),('entryB1',1,0),('entryB2',1,0),('entryA2',0,0)]:
    print('RUN',label,flush=True)
    env=dict(os.environ,TL_V5V7_CANDIDATE='1',TL_V18_SHARED=str(c),TL_SOURCE_TRACE=str(tr),TL_V18_PACKET_PARITY=str(tr),TL_V5V7_TIMING='1')
    t=time.monotonic()
    with (D/(label+'.log')).open('w') as f:
        subprocess.run(['bash',str(D/'launch.sh'),'january',str(D/label),'--prefix','30000'],env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
    (D/(label+'.time')).write_text(json.dumps({'launch_wall_s':time.monotonic()-t})+'\n')
    print(label,(D/(label+'.time')).read_text(),flush=True)
