"""Original 4F sequential stopping observer; additive to 4E, no authority change."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text();source=next(Path('original_h06r_dependencies').glob('*CYCLE4F*/exit.cpp')).read_text()
math=source[source.index('int lower('):source.index('extern "C" void scan(')]
def put(a,b):
 global s
 if s.count(a)!=1:raise ValueError(f'4F anchor missing/ambiguous: {a}')
 s=s.replace(a,b)
mark='struct H06R4DRow {'
put(mark,'''namespace h06r4f_original { using ::Q; using namespace std;
'''+math+'''}
struct H06R4FRow {int32_t id,fill,side,actual,event,slot,group,actual_open,actual_request;int32_t cash[3],settle[3];float x[29];};
struct H06R4FPath {int32_t id,fill,side,last,best=-1000000000,worst=1000000000,terminal=-1,terminal_fill[3]={-1,-1,-1};};
struct H06R4FPending {size_t row;unsigned mask=0;};
'''+mark)
put('std::vector<H06R4EPair> atlas;};','''std::vector<H06R4EPair> atlas;int seq_slot=0,seq_peak=-1,seq_path=-1;std::vector<H06R4FPending> seq_pending;};''')
put(' H06R4EObserve h06r4e_observe=nullptr;int64_t h06r4e_events=0;std::vector<H06R4ERow> h06r4e_rows;', ''' H06R4EObserve h06r4e_observe=nullptr;int64_t h06r4e_events=0;std::vector<H06R4ERow> h06r4e_rows;
 bool h06r4f_enabled=false;std::vector<H06R4FRow> h06r4f_rows;std::vector<H06R4FPath> h06r4f_paths;''')
mark='      const bool extreme=v>a.hi||v<a.lo||(j>=f+2&&(v>a.strict_hi||v<a.strict_lo));'
put(mark,'''      if(h06r4f_enabled){
        if(a.seq_path<0){a.seq_path=int(h06r4f_paths.size());a.seq_peak=f;h06r4f_paths.push_back({a.id,f,side,f});}
        auto &sp=h06r4f_paths[a.seq_path];sp.last=j;
        if(j>=f+2){sp.best=std::max(sp.best,v);sp.worst=std::min(sp.worst,v);}
        if(v>a.hi)a.seq_peak=j;
        constexpr int latencies[3]={0,250,1000};
        if(sp.terminal<0&&age>=28000&&age<=29000)sp.terminal=j;
        if(sp.terminal>=0&&j>sp.terminal)for(int l=0;l<3;l++)if(sp.terminal_fill[l]<0&&now>=q[sp.terminal].t+latencies[l])sp.terminal_fill[l]=j;
        for(auto k=a.seq_pending.begin();k!=a.seq_pending.end();){
          auto &r=h06r4f_rows[k->row];
          for(int l=0;l<3;l++)if(!(k->mask&(1u<<l))&&j>r.event&&now>=q[r.event].t+latencies[l]){r.cash[l]=v;r.settle[l]=j;k->mask|=1u<<l;}
          if(k->mask==7)k=a.seq_pending.erase(k);else ++k;
        }
      }
'''+mark)
mark='      // Original 4E common-clock observations: use only the current prefix.'
put(mark,'''      if(h06r4f_enabled){
        while(a.seq_slot<28&&age>(a.seq_slot+1)*1000+500)++a.seq_slot;
        if(a.seq_slot<28&&age>=(a.seq_slot+1)*1000){
          H06R4FRow r{};r.id=a.id;r.fill=f;r.side=side;r.actual=a.actual;r.event=j;r.slot=a.seq_slot++;r.group=side*3+st;r.actual_open=int(actual_open);r.actual_request=int(actual_request);
          std::fill(r.cash,r.cash+3,-1000000000);std::fill(r.settle,r.settle+3,-1);
          h06r4f_original::features(q,j+1,f,j,side,a.hi,a.lo,a.seq_peak,a.ever,r.x);
          a.seq_pending.push_back({h06r4f_rows.size(),0});h06r4f_rows.push_back(r);
        }
      }
'''+mark)
s+='''
extern "C" int hg_h06r4f_enable(void*p){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4e_observe||a.h06r4f_enabled)return 0;a.h06r4f_enabled=true;return 1;}
extern "C" int64_t hg_h06r4f_count(void*p,int kind){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return kind==0?a.h06r4f_rows.size():kind==1?a.h06r4f_paths.size():-1;}
extern "C" int hg_h06r4f_copy(void*p,int32_t*ids,float*features,int64_t n){if(!p||!ids||!features)return 0;auto&a=*static_cast<ReplayState*>(p);if(n!=int64_t(a.h06r4f_rows.size()))return 0;for(int64_t i=0;i<n;i++){auto&r=a.h06r4f_rows[i];std::memcpy(ids+i*15,&r,15*sizeof(int32_t));std::memcpy(features+i*29,r.x,29*sizeof(float));}return 1;}
extern "C" int hg_h06r4f_paths(void*p,int32_t*out,int64_t n){if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);if(n!=int64_t(a.h06r4f_paths.size()))return 0;static_assert(sizeof(H06R4FPath)==10*sizeof(int32_t),"4F path ABI");std::memcpy(out,a.h06r4f_paths.data(),n*sizeof(H06R4FPath));return 1;}
'''
p.write_text(s)
