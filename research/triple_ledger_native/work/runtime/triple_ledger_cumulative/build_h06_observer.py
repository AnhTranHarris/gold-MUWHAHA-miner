"""Observe the original H06 simulated reference-memory inputs and forecasts.
Preserve source formulas, simulated-policy choices, maturity and decays.
No new Triple Ledger model updates or execution authority."""
from pathlib import Path
import subprocess
W=Path(__file__).resolve().parent;D=next((W/'original_h06').iterdir());src=(D/'memory.cpp').read_text();r=src[src.index('extern "C" void runmem('):];r=r.replace('void runmem(','void observe_memory(').replace('int64_t*qa){','int64_t*qa,void(*update)(int,int,int,int,int,int,int64_t,double,double,double),void(*forecast)(int,int,int,int,int,int,int64_t,int,int,int,const double*)){')
a='perfect.add(k,base,v.t,l[0],l[3]==3,max(0,l[4]-imm));';b='actual[p].add(k,base,v.t,imm-cash[p],0,0);';c='if(trigger){out[3*i+p]=j;done[i][p]=true;qa[4+p]++;}'
assert all(r.count(t)==1 for t in (a,b,c));r=r.replace(a,a+'update(0,i,a,j,k,base,v.t,l[0],l[3]==3,max(0,l[4]-imm));').replace(b,b+'update(p+1,i,a,j,k,base,v.t,imm-cash[p],0,0);').replace(c,'double packet[8]={pm,pe,pr,pl,am,ae,ar,al};forecast(p,i,a,j,k,base,v.t,pk,ak,trigger,packet);'+c)
out=W/'h06_observer_generated.cpp';out.write_text(src+'\n'+r);subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(out),'-o',str(W/'h06_observer.so')],check=True)
