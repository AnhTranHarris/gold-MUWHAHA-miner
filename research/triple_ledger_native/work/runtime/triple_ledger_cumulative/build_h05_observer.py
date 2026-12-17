"""Instrument only the two original H05 source routines to expose event identity.
No change to original source, frozen model or execution authority."""
from pathlib import Path
import subprocess
W=Path(__file__).resolve().parent;D=next((W/'original_h05').iterdir());src=(D/'engine.cpp').read_text()
# Copy original sample function and expose its observed ordinal. All original
# eligibility, every-fourth-event sampling and five-label arithmetic stay intact.
a=src.index('extern "C" int samples(');b=src.index('// Inference replay',a);s=src[a:b];s=s.replace('int samples(','int samples_observed(').replace('int maxrows){','int maxrows,int32_t*event){');marker='owner[count++]=i;';assert s.count(marker)==1;s=s.replace(marker,'event[count]=j;'+marker)
# Copy original inference loop. Observe each original causal event, including
# events after an experimental policy commits. The actual original route stays
# separately callable and unchanged; its committed decisions are checked.
a=src.index('extern "C" void route(');b=src.index('extern "C" void route_multi(',a);r=src[a:b];r=r.replace('void route(','void observe_route(').replace('int16_t*out){','int16_t*out,void(*sink)(int,int,int,const float*,const double*,const double*)){');marker='for(int k=0;k<3;k++)if(!done[k]&&score[k]>threshold[k*6+g])';assert r.count(marker)==1;r=r.replace(marker,'sink(i,j,g,z,pred,score);'+marker);assert r.count('if(done[0]&&done[1]&&done[2])break;')==1;r=r.replace('if(done[0]&&done[1]&&done[2])break;','/* read-only observation continues, committed actions stay fixed */')
# Existing functions remain byte-identical in this derived compilation unit.
out=W/'h05_observer_generated.cpp';out.write_text(src+'\n'+s+'\n'+r);subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(out),'-o',str(W/'h05_observer.so')],check=True)
