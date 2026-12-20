"""Build-time interface only: native immutable execution events, no policy edits."""
import sys,pathlib
p=pathlib.Path(sys.argv[1]);s=p.read_text()
def replace(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError(f"source anchor mismatch {a[:100]}")
 s=s.replace(a,b)
replace('struct ReplayState {','''// Native source-to-execution event interface, independent of model families.
struct NativeLifecycleEvent {
 int64_t id,fill,decision_quote,received_quote,time,side,units,unit_cash,kind;
};
using NativeLifecycleSink=int(*)(void*,const NativeLifecycleEvent*);
struct ReplayState {
 NativeLifecycleSink native_lifecycle_sink=nullptr;
 void* native_lifecycle_context=nullptr;
 void emit_lifecycle(int kind,int id,int fill,int now,int side,int units,int cash) {
  if(!native_lifecycle_sink)return;
  const NativeLifecycleEvent e{ id,fill,fill-1,now,q[now].t,side,units,cash,kind };
  if(native_lifecycle_sink(native_lifecycle_context,&e)!=1)throw std::logic_error("native lifecycle consumer failed");
 }
''')
replace('loss_book.settle(p.i,j,q[j].t,net);hold.close(', 'loss_book.settle(p.i,j,q[j].t,net);emit_lifecycle(2,p.i,p.f,j,p.s,p.units,net);hold.close(')
replace('loss_book.fill(i,j,now,q[j].b,q[j].a,p.s,p.units);diag[15]++','loss_book.fill(i,j,now,q[j].b,q[j].a,p.s,p.units);emit_lifecycle(1,i,j,j,p.s,p.units,0);diag[15]++')
replace('extern "C" void* hg_event_clone(void* p){','''extern "C" int hg_native_lifecycle_bind(void*p,NativeLifecycleSink sink,void*context){
 if(!p||!sink)return 0;
 std::lock_guard<std::mutex> lk(event_mutex);
 auto&v=*static_cast<ReplayState*>(p);
 if(v.next!=v.start_j||v.finalized||v.failed||v.native_lifecycle_sink)return 0;
 v.native_lifecycle_sink=sink;v.native_lifecycle_context=context;return 1;
}
extern "C" void* hg_event_clone(void* p){''')
replace('static_cast<ReplayState*>(p)->native_forward_schedule)return nullptr;','static_cast<ReplayState*>(p)->native_forward_schedule||static_cast<ReplayState*>(p)->native_lifecycle_sink)return nullptr;')
p.write_text(s)
