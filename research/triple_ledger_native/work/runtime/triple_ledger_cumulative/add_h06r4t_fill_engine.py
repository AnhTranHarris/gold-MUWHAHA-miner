from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def put(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
put('using H06R4RObserve =','using H06R4TFill = int(*)(int,int,int);\nusing H06R4RObserve =')
put(' H06R4RObserve h06r4r_observe=nullptr;',' H06R4RObserve h06r4r_observe=nullptr;\n H06R4TFill h06r4t_fill=nullptr;\n int64_t h06r4t_deliveries=0;')
put('      h06r4r_active.push_back({int(a.id),int(a.fill),int(a.side),0});','''      if(h06r4t_fill){
        if(!h06r4t_fill(int(a.id),int(a.fill),int(a.side)))throw std::runtime_error("4T fill observer rejected event");
        ++h06r4t_deliveries;
      }
      h06r4r_active.push_back({int(a.id),int(a.fill),int(a.side),0});''')
s+='''
extern "C" int hg_h06r4t_fill_bind(void*p,H06R4TFill cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4r_observe||a.h06r4t_fill)return 0;
 a.h06r4t_fill=cb;return 1;
}
extern "C" int64_t hg_h06r4t_fill_count(void*p){return p?static_cast<ReplayState*>(p)->h06r4t_deliveries:-1;}
'''
p.write_text(s)
