"""Original teacher scanners; LN44 tap adds source path index only."""
from pathlib import Path
import subprocess
W=Path(__file__).resolve().parent;R=W/'original_ln_later'
def build():
 for n,p in [('ln43_original_teacher_scan',R/'LN43/scan.cpp'),('ln43_original_event_sample',R/'LN43/event_sample.cpp')]:subprocess.run(['g++','-O2','-std=c++17',str(p),'-o',str(W/n)],check=True)
 s=(R/'LN43/event_sample.cpp').read_text();anchor='for(auto k:keys){';assert s.count(anchor)==1;s=s.replace(anchor,'for(size_t i=0;i<keys.size();++i){auto k=keys[i];');anchor='out.write((char*)&r,sizeof(r));';assert s.count(anchor)==1;s=s.replace(anchor,'int64_t source_path=int64_t(i);out.write((char*)&source_path,sizeof(source_path));'+anchor);p=W/'ln43_event_teacher_path_tap.cpp';p.write_text(s);subprocess.run(['g++','-O2','-std=c++17','-I',str(R/'LN43'),str(p),'-o',str(W/'ln43_event_teacher_path_tap')],check=True)
 s=(R/'LN44/intervention_sample.cpp').read_text();anchor='out.write((char*)&r,sizeof(r));';assert s.count(anchor)==1;s=s.replace(anchor,'int64_t source_path=int64_t(i);out.write((char*)&source_path,sizeof(source_path));'+anchor);p=W/'ln44_teacher_path_tap.cpp';p.write_text(s);subprocess.run(['g++','-O2','-std=c++17','-I',str(R/'LN44'),str(p),'-o',str(W/'ln44_teacher_path_tap')],check=True)
if __name__=='__main__':build()
