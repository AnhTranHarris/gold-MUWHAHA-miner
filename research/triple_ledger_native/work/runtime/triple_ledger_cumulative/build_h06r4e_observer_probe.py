"""Compile the exact additive 4E quote observer loop in a bounded harness."""
from pathlib import Path
import ast,subprocess,tempfile
W=Path(__file__).resolve().parent
# Reuse the accepted 4D harness generator, changing only the additive source list,
# harness fields and C API exports. No production replay is claimed here.
s=(W/'build_h06r4d_observer_probe.py').read_text()
s=s.replace("('d','surface')]","('d','surface'),('e','atlas')]")
s=s.replace('std::vector<H06R4DRow> h06r4d_rows;','std::vector<H06R4DRow> h06r4d_rows; H06R4EObserve h06r4e_observe=nullptr; int64_t h06r4e_events=0; std::vector<H06R4ERow> h06r4e_rows;')
s=s.replace('extern "C" int run_probe(','''extern "C" int hg_h06r4e_bind(void*p,H06R4EObserve cb){if(!p||!cb)return 0;auto&z=*(Probe*)p;z.h06r4e_observe=cb;return 1;}
extern "C" int64_t hg_h06r4e_count(void*p,int kind){auto&z=*(Probe*)p;return kind==0?z.h06r4e_events:kind==1?z.h06r4e_rows.size():-1;}
extern "C" int hg_h06r4e_copy(void*p,int32_t*out,int64_t n){auto&a=*(Probe*)p;if(n!=int64_t(a.h06r4e_rows.size()))return 0;std::memcpy(out,a.h06r4e_rows.data(),n*sizeof(H06R4ERow));return 1;}
extern "C" int run_probe(''')
s=s.replace("'h06r4d_observer_probe.so'","'h06r4e_observer_probe.so'")
exec(compile(s,str(W/'build_h06r4d_observer_probe.py'),'exec'),{'__file__':str(W/'build_h06r4d_observer_probe.py')})
