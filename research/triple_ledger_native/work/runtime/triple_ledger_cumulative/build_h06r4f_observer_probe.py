"""Small exact-source 4F observer harness; no account replay claim."""
from pathlib import Path
W=Path(__file__).resolve().parent
s=(W/'build_h06r4d_observer_probe.py').read_text()
s=s.replace("('d','surface')]","('d','surface'),('e','atlas'),('f','sequence')]")
s=s.replace('std::vector<H06R4DRow> h06r4d_rows;','std::vector<H06R4DRow> h06r4d_rows; H06R4EObserve h06r4e_observe=nullptr; int64_t h06r4e_events=0; std::vector<H06R4ERow> h06r4e_rows; bool h06r4f_enabled=false; std::vector<H06R4FRow> h06r4f_rows; std::vector<H06R4FPath> h06r4f_paths;')
s=s.replace('extern "C" int run_probe(','''extern "C" int hg_h06r4f_enable(void*p){((Probe*)p)->h06r4f_enabled=true;return 1;}
extern "C" int64_t hg_h06r4f_count(void*p,int kind){auto&a=*(Probe*)p;return kind==0?a.h06r4f_rows.size():kind==1?a.h06r4f_paths.size():-1;}
extern "C" int hg_h06r4f_copy(void*p,int32_t*out,float*x,int64_t n){auto&a=*(Probe*)p;if(n!=int64_t(a.h06r4f_rows.size()))return 0;for(int64_t i=0;i<n;i++){auto&r=a.h06r4f_rows[i];std::memcpy(out+i*15,&r,15*sizeof(int32_t));std::memcpy(x+i*29,r.x,29*sizeof(float));}return 1;}
extern "C" int hg_h06r4f_paths(void*p,int32_t*out,int64_t n){auto&a=*(Probe*)p;if(n!=int64_t(a.h06r4f_paths.size()))return 0;std::memcpy(out,a.h06r4f_paths.data(),n*sizeof(H06R4FPath));return 1;}
extern "C" int run_probe(''')
s=s.replace("'h06r4d_observer_probe.so'","'h06r4f_observer_probe.so'")
exec(compile(s,str(W/'build_h06r4d_observer_probe.py'),'exec'),{'__file__':str(W/'build_h06r4d_observer_probe.py')})
