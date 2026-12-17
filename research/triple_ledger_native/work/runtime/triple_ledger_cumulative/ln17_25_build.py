"""Compile original LN17–25 scanners with output-only feature taps. No fit."""
from pathlib import Path
import subprocess,concurrent.futures
W=Path(__file__).resolve().parent; O=W/'original_ln/original'
SPECS={
 'ln17':('LN17_LN19','sync.cpp',616,('prior','neutral','fibonacci','uniform'),('x',)),
 'ln18':('LN17_LN19','kernel.cpp',754,('event_kernel','kernel_only'),('x',)),
 'ln19':('LN17_LN19','graph.cpp',754,('additive','graph'),('x',)),
 'ln20':('LN20_LN22','score3.cpp',754,('control_aux','frozen_aux','joint_aux'),('x',)),
 'ln21':('LN20_LN22','micro.cpp',826,('control_aux','micro_control','micro_supervised'),('x','micro')),
 'ln22':('LN20_LN22','innov.cpp',884,('control_aux','micro_supervised','forecast','forecast_control','innovation'),('x','micro','innov')),
 'ln23_24':('LN23_LN25','traj.cpp',198,('control','proto','contrast','teacher','hard','aligned','elastic'),('x',)),
}
def build(item):
 name,(d,cpp,width,models,fields)=item;src=O/d/cpp;s=src.read_text()
 if name=='ln23_24':
  marker='fwrite(&scores[i*models.size()*2],4,models.size()*2,stdout);';add='fwrite(batch[i].x,4,198,stdout);'
 else:
  n={'ln17':8,'ln18':4,'ln19':4,'ln20':6,'ln21':6,'ln22':6}[name];marker=f'fwrite(r.out,4,{n},stdout);';sizes={'x':616 if name=='ln17' else 754,'micro':72,'innov':58};add=''.join(f'fwrite(r.{f},4,{sizes[f]},stdout);' for f in fields)
 assert s.count(marker)==1,(name,marker);p=W/f'{name}_recipient_tap.cpp';s=s.replace(marker,marker+add)
 if name in ('ln17','ln18','ln19'):
  m='fwrite(&p,sizeof(p),1,stdout);';assert s.count(m)==1;s=s.replace(m,'fwrite(&t,8,1,stdout);fwrite(&q.t,8,1,stdout);'+m)
 p.write_text(s);subprocess.run(['g++','-O2','-std=c++17','-fopenmp','-I',str(src.parent),str(p),'-lz','-o',str(W/f'{name}_recipient_tap')],check=True);return name
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:print(list(e.map(build,SPECS.items())),flush=True)
 src=O/'LN20_LN22/aux.cpp';subprocess.run(['g++','-O2','-std=c++17','-fopenmp',str(src),'-lz','-o',str(W/'ln20_original_teacher')],check=True)
