from pathlib import Path
import subprocess
d=Path(__file__).resolve().parent;p=d.parent/'native_trailing'
s=(p/'driver.cpp').read_text()

# Candidate native ABI: availability is a manifest-derived bound, not a filename/calendar rule.
def exact(old,new):
 assert s.count(old)==1,old
 return s.replace(old,new)
s=exact('if(argc!=20)','if(argc!=21)')
s=exact('string bank=filesystem::path(argv[6]).filename().string();if(bank!="four.bin"||q[0].t<1788220800000LL)throw runtime_error("QC bank not available at frontier (September or later)");','if(q[0].t<stoll(argv[20]))throw runtime_error("execution bank not yet causally eligible");')
s=exact('||m!=9)','||m<1||m>9)')
s=exact('UniqueHft hft(q,argv[13],out);','UniqueHft hft(q,argv[13],out,nullptr,stoi(argv[12]));')
s=exact('UniqueHft correction_hft(q,argv[13],out+".corrective",&hft);','UniqueHft correction_hft(q,argv[13],out+".corrective",&hft,stoi(argv[12]));')

s=s.replace('struct Lifecycle {int64_t id,fill,decision_quote,received_quote,time,side,units,unit_cash,kind;};','''#include <coroutine>
#include <utility>
#include "owner_abi.hpp"
using Lifecycle=OwnerEvent;
struct Task {
 struct promise_type {
  int result=-1;
  Task get_return_object(){return Task{std::coroutine_handle<promise_type>::from_promise(*this)};}
  std::suspend_always initial_suspend() noexcept{return {};}
  std::suspend_always final_suspend() noexcept{return {};}
  void return_value(int x){result=x;}
  void unhandled_exception(){result=-1;}
 };
 std::coroutine_handle<promise_type> h{};
 Task()=default;explicit Task(std::coroutine_handle<promise_type> x):h(x){}
 Task(Task&&x)noexcept:h(std::exchange(x.h,{})){}
 Task&operator=(Task&&x)noexcept{if(h)h.destroy();h=std::exchange(x.h,{});return *this;}
 ~Task(){if(h)h.destroy();}
};
struct Owner {
 Task task;OwnerPacket packet{};bool offered=false,ready=false;
 int awaiting=-1,completed=-1,count=0;OwnerEvent events[2]{};OwnerSnapshot snapshot{};
 uint64_t projected=0,broad_only=0,steps=0,views=0,native_ns=0;uint64_t phase[7]{};OwnerViews view_fn=nullptr;void*view_handle=nullptr;
};''')
s=s.replace('bool publish_actual=true;', 'bool publish_actual=true;Owner* owner=nullptr;')
s=s.replace('r.output.write((const char*)e,sizeof *e);return bool(r.output);','''if(r.owner){if(r.owner->count==2)return 0;r.owner->events[r.owner->count++]=*e;}
  r.output.write((const char*)e,sizeof *e);return bool(r.output);''')
s=s.replace('int main(int argc,char**argv){try{','Task run_owner(Owner&owner,int argc,char**argv){try{')
s=s.replace('("configure_governor")(3,calendar.data(),calendar.size());','("configure_governor")(getenv("TL_R03_GOVERNOR")?2:3,calendar.data(),calendar.size());')
s=s.replace('Receiver sink(links,out);','Receiver sink(links,out);sink.owner=&owner;')
a=s.index(' struct Source{');b=s.index('  if(exact){',a)
s=s[:a]+''' uint64_t source_rows=0,source_selected=0,source_overlap=0,source_qualified=0;
 double wait_s=0;
 auto snapshot=engine.fn<int(*)(void*,OwnerSnapshot*)>("hg_owner_live_snapshot");
 owner.view_fn=engine.fn<OwnerViews>("hg_owner_book_views");owner.view_handle=engine.handle;
 for(int base=0;base<n;base+=batch){for(int i=base;i<min(n,base+batch);i++){
  owner.awaiting=i;owner.ready=true;co_await std::suspend_always{};
  const auto&src=owner.packet;bool exact=owner.offered;
  if(exact&&src.d+1!=i)throw runtime_error("source frontier");
'''+s[b:]
s=s.replace('   read_source();\n','')
anchor='''  if(i+1<n&&broad){'''
assert s.count(anchor)==1
# snapshot after all policies are executed, before yielding the next quote.
a=s.index('\n }\n if(paired&&!drain',s.index(anchor))
s=s[:a]+'''
  if(!snapshot(engine.handle,&owner.snapshot))throw runtime_error("owner snapshot");
  owner.completed=i;owner.steps++;owner.offered=false;
'''+s[a:]
a=s.index(' while(input&&src.d==-2');b=s.index(' engine.finish();',a)
s=s[:a]+s[b:]
# Whole-owner phase audit: enable explicitly, no clock calls per phase otherwise.
s=exact(' const auto&src=owner.packet;bool exact=owner.offered;',""" const auto&src=owner.packet;bool exact=owner.offered;
  static const bool profile=getenv("TL_OWNER_PHASE_PROFILE")!=nullptr;
  auto phase_start=profile?chrono::steady_clock::now():chrono::steady_clock::time_point{};
  auto mark=[&](int k){if(profile){auto end=chrono::steady_clock::now();owner.phase[k]+=chrono::duration_cast<chrono::nanoseconds>(end-phase_start).count();phase_start=end;}};
""")
s=exact('  links.expire(q[i].t);','  mark(0);links.expire(q[i].t);')
s=exact('   if(i){if(!step(observer->handle','   mark(1);if(i){if(!step(observer->handle')
s=exact('}else if(i)engine.advance(i+1);trail_frames.retire(sink.active?sink.live.ordinal:-1,correction.active?correction.live.ordinal:-1);virt.advance(i,links,&parent);hold.advance(i,sink);','}else if(i)engine.advance(i+1);trail_frames.retire(sink.active?sink.live.ordinal:-1,correction.active?correction.live.ordinal:-1);mark(2);virt.advance(i,links,&parent);mark(3);hold.advance(i,sink);mark(4);')
s=exact('  bool broad=predictor.update(q[i],side,hash,pub,peer);','  bool broad=predictor.update(q[i],side,hash,pub,peer);mark(5);')
s=exact('  owner.completed=i;owner.steps++;owner.offered=false;', '  owner.completed=i;owner.steps++;owner.offered=false;mark(6);')
s=s.replace('engine.export_results(out);','''engine.export_results(out);
 {ofstream f(out+".ledger_window.json");f<<"{\\"quote_limit\\":"<<virt.market.cap<<",\\"normal_benchmark\\":"<<virt.market.normal_benchmark<<",\\"peak\\":"<<virt.market.peak<<",\\"resident\\":"<<(virt.market.next-virt.market.front)<<",\\"time_retired\\":"<<virt.market.time_retired<<",\\"count_retired\\":"<<virt.market.count_retired<<",\\"censored_outside_window\\":"<<virt.capacity_censored<<"}\\n";}

 auto memory_stat=engine.fn<int64_t(*)(void*,int)>("hg_pair_memory_stat");
 auto memory_report=[&](Engine&e){fprintf(stderr,"PAIR_MEMORY resident=%lld peak=%lld packet_bytes=%lld context_bytes=%lld\\n",(long long)memory_stat(e.handle,0),(long long)memory_stat(e.handle,1),(long long)memory_stat(e.handle,2),(long long)memory_stat(e.handle,3));};
 memory_report(engine);if(paired)memory_report(*observer);
 auto rolled=engine.fn<int64_t(*)(void*,int)>("hg_rolling_book_stat");
 {ofstream f(out+".rolling.json");auto emit=[&](Engine&e){f<<"[";for(int i=0;i<8;i++){if(i)f<<",";f<<rolled(e.handle,i);}f<<"]";};f<<"{\\"actual\\":";emit(engine);if(paired){f<<",\\"observer\\":";emit(*observer);}f<<"}\\n";}
''')
s=s.replace('return 0;\n }catch(exception&e){cerr<<e.what()<<"\\n";return 1;}}','co_return 0;\n }catch(exception&e){cerr<<e.what()<<"\\n";co_return 1;}}')
assert 'co_return 0' in s
s+='''
extern "C" void* owner_create(int argc,char**argv){
 try{auto o=std::make_unique<Owner>();o->task=run_owner(*o,argc,argv);o->task.h.resume();if(o->task.h.done()||!o->ready)return nullptr;return o.release();}catch(...){return nullptr;}
}
extern "C" int owner_offer(void*p,const OwnerPacket*x){
 if(!p||!x)return 0;auto&o=*static_cast<Owner*>(p);
 if(o.offered||o.awaiting!=x->d+1)return 0;o.packet=*x;o.offered=true;return 1;
}
extern "C" int owner_step(void*p,int j,int source_ordinal,OwnerEvent*out,OwnerSnapshot*snapshot){
 if(!p||!out||!snapshot)return -1;auto&o=*static_cast<Owner*>(p);
 if(o.task.h.done()||o.awaiting!=j||o.offered!=(source_ordinal>=0))return -1;
 o.count=0;auto start=chrono::steady_clock::now();o.task.h.resume();o.native_ns+=chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now()-start).count();if(o.completed!=j|| (o.task.h.done()&&o.task.h.promise().result!=0))return -1;
 for(int k=0;k<o.count;k++){out[k]=o.events[k];if(out[k].kind==1){if(source_ordinal>=0)++o.projected;else ++o.broad_only;}}
 *snapshot=o.snapshot;return o.count;
}
extern "C" int owner_views(void*p,int j,int64_t t,int64_t*dual,int64_t*loss){
 if(!p)return 0;auto&o=*static_cast<Owner*>(p);
 if(o.task.h.done()||o.completed!=j||!o.view_fn)return 0;
 if(!o.view_fn(o.view_handle,j,t,dual,loss))return 0;++o.views;return 1;
}
extern "C" int64_t owner_stat(void*p,int k){auto&o=*static_cast<Owner*>(p);switch(k){case 0:return o.steps;case 1:return o.projected;case 2:return o.broad_only;case 3:return o.task.h.done()?o.task.h.promise().result:-1;case 4:return o.views;case 5:return o.native_ns;default:return k>=6&&k<13?o.phase[k-6]:-1;}}
extern "C" void owner_free(void*p){delete static_cast<Owner*>(p);}
'''
src=d/'owner_generated.cpp';src.write_text(s)
try:subprocess.run(['g++','-O3','-std=c++20','-ffp-contract=off','-DTL_SHARED_MARKET_REQUIRED','-shared','-fPIC','-I'+str(p),'-I'+str(d),str(src),str(d.parent/'native_cooperation/h06_contracts_original.cpp'),'-ldl','-o',str(d/'owner.so')],check=True)
finally:src.unlink()
