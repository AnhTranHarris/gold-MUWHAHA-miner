// Rehydrate bounded cooperative components, not the entire ReplayState.
// No callback pointer or raw process address is written into the snapshot.
namespace wu27 {
using Slot=hg41::TimedSlots<hg43::Context>;
struct SpecialistState{
 int mode=0;Slot records;
 template<class A> void wu27_state(A&a){a(mode,records);}
};
struct Slice{
 uint64_t magic=0x313043504d4f4354ULL;uint32_t version=1;
 int64_t next=-1,utc=-1,bid=0,ask=0,native_rows=0;
 State account{};std::vector<Position> open;
 hg41::Ledger dual;maxloss::Ledger loss;
 std::array<SpecialistState,4> specialists;
 hg3::Framework::WU27Cooperation cooperative;
 template<class A> void wu27_state(A&a){
  a(magic,version,next,utc,bid,ask,native_rows,account,open,dual,loss,specialists,cooperative);
  if(magic!=0x313043504d4f4354ULL||version!=1||next<1||native_rows<0||size_t(native_rows)!=a.max_slots||ask<bid||open.size()>1)throw std::runtime_error("component schema or frontier");
  if(dual.enabled && (dual.last!=next-1||dual.last_ms!=utc))throw std::runtime_error("dual frontier");
  if(loss.enabled && (loss.last!=next-1||loss.last_ms!=utc))throw std::runtime_error("loss frontier");
  for(auto&p:open)if(p.i<0||p.i>=native_rows||p.f<0||p.f>=next||p.units<1||p.s<0||p.s>1)throw std::runtime_error("invalid open position");
 }
};
inline std::array<hg43::Specialist*,4> specialists(ReplayState&r){return {&r.sp43,&r.loss_specialist,&r.dual_on_loss,&r.loss_on_dual};}
inline std::vector<uint8_t> pack_live(ReplayState&r,int64_t*out){
 if(r.failed||r.finalized||r.next<1||r.next>r.n||r.open.size()>1)throw std::runtime_error("invalid component boundary");
 // Encode live fields in the same order as Slice, without copying the
 // growing by_id vector or any historical report buffers.
 uint64_t magic=0x313043504d4f4354ULL;uint32_t version=1;
 const auto&q=r.q[r.next-1];int64_t next=r.next,utc=q.t,bid=q.b,ask=q.a,native_rows=r.N;
 Archive<false>a(size_t(r.N));
 a(magic,version,next,utc,bid,ask,native_rows,r.st,r.open,r.dl41,r.loss_book);
 auto sp=specialists(r);for(auto*p:sp)a(p->mode,p->records);
 auto c=r.reciprocal.wu27_capture();a(c);
 if(out){const int64_t v[]={next,int64_t(r.open.size()),int64_t(r.dl41.actual.resident()),int64_t(r.dl41.perfect.resident()),int64_t(r.loss_book.live_count()),
 int64_t(sp[0]->records.resident()),int64_t(sp[1]->records.resident()),int64_t(sp[2]->records.resident()),int64_t(sp[3]->records.resident()),
 int64_t(c.contexts.resident()),int64_t(c.source.records.resident()),int64_t(a.bytes.size()),native_rows};std::copy(v,v+13,out);}
 return std::move(a.bytes);
}
inline std::vector<uint8_t> pack(Slice&s){Archive<false>a(size_t(s.native_rows));a(s);return std::move(a.bytes);}
inline std::unique_ptr<Slice> unpack(const uint8_t* data,size_t len,size_t cap){
 if(!data||!len||len>MAX_BYTES||cap>100000000ULL)throw std::runtime_error("component input bound");
 auto s=std::make_unique<Slice>();Archive<true>a(cap,data,len);a(*s);
 if(a.cursor!=len)throw std::runtime_error("unexpected state suffix");
 return s;
}
inline void stats(Slice&s,int64_t* out,size_t bytes){
 if(!out)return;
 const int64_t v[]={s.next,int64_t(s.open.size()),int64_t(s.dual.actual.resident()),int64_t(s.dual.perfect.resident()),int64_t(s.loss.live_count()),
 int64_t(s.specialists[0].records.resident()),int64_t(s.specialists[1].records.resident()),int64_t(s.specialists[2].records.resident()),int64_t(s.specialists[3].records.resident()),
 int64_t(s.cooperative.contexts.resident()),int64_t(s.cooperative.source.records.resident()),int64_t(bytes),s.native_rows};
 std::copy(v,v+13,out);
}
}
// Positive byte length on success; negative if invalid/error. No engine writes.
extern "C" int64_t hg_wu27_component_export(void*p,uint8_t*out,uint64_t cap,int64_t*stats){
 try{if(!p)return -1;std::lock_guard<std::mutex> lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);
 auto b=wu27::pack_live(r,stats);
 if(out){if(cap!=b.size())return -2;std::copy(b.begin(),b.end(),out);}return int64_t(b.size());}
 catch(...){return -3;}
}
// Decode in a new process with no quote tape, engine, models or callbacks.
extern "C" int hg_wu27_component_verify(const uint8_t*data,uint64_t len,uint64_t slots,int64_t*stats){
 try{auto s=wu27::unpack(data,len,slots);auto b=wu27::pack(*s);
 if(b.size()!=len||!std::equal(b.begin(),b.end(),data))return 0;wu27::stats(*s,stats,len);return 1;}
 catch(...){return 0;}
}
// Restore ONLY this component group at an independently established matching
// native frontier. The remainder of the runtime is NOT restored by this ABI.
extern "C" int hg_wu27_component_restore(void*p,const uint8_t*data,uint64_t len){
 try{if(!p)return 0;std::lock_guard<std::mutex> lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);
 if(r.failed||r.finalized||r.next<1||r.next>r.n)return 0;
 auto s=wu27::unpack(data,len,r.N);const auto&q=r.q[r.next-1];
 if(s->next!=r.next||s->utc!=q.t||s->bid!=q.b||s->ask!=q.a||s->open.size()!=r.open.size()||s->dual.by_id.size()!=r.dl41.by_id.size()||s->loss.size()!=r.loss_book.size()||s->dual.size()!=r.dl41.size()||s->dual.enabled!=r.dl41.enabled||s->loss.enabled!=r.loss_book.enabled)return 0;
 auto sp=wu27::specialists(r);
 for(size_t i=0;i<sp.size();i++)if(s->specialists[i].mode!=sp[i]->mode||s->specialists[i].records.size()!=sp[i]->records.size())return 0;
 for(size_t i=0;i<s->open.size();i++)if(s->open[i].i!=r.open[i].i||s->open[i].f!=r.open[i].f||s->open[i].s!=r.open[i].s||s->open[i].units!=r.open[i].units)return 0;
 if(s->cooperative.contexts.size()!=r.reciprocal.wu27_capture().contexts.size())return 0;
 auto canonical=wu27::pack(*s);if(canonical.size()!=len||!std::equal(canonical.begin(),canonical.end(),data))return 0;
 // All checks and allocations complete before replacement. The incoming
 // ledgers/contexts/positions own new containers, not views of old objects.
 r.st=s->account;r.open=std::move(s->open);r.dl41=std::move(s->dual);r.loss_book=std::move(s->loss);
 for(size_t i=0;i<sp.size();i++)sp[i]->records=std::move(s->specialists[i].records);
 r.reciprocal.wu27_restore(std::move(s->cooperative));return 1;}
 catch(...){return 0;}
}
// Independent ledger-only continuation. Input events are already-observed
// execution acknowledgements (engineering simulation here), NOT predictions.
// It never receives the pre-checkpoint quote prefix, the engine or callbacks.
extern "C" int hg_wu27_ledger_continue(const uint8_t*initial,uint64_t initial_len,
 const Q* suffix,uint64_t count,const int64_t* events,uint64_t n_events,
 const uint8_t* terminal,uint64_t terminal_len,uint64_t slots,int64_t*out){
 try{
  if(!suffix||!count||count>100000000ULL||(!events&&n_events)||n_events>2*count||!out)return 0;
  static_assert(sizeof(Q)==16,"received quote representation");
  auto s=wu27::unpack(initial,initial_len,slots);if(!s->dual.enabled||!s->loss.enabled)return 0;
  const int64_t start=s->next;size_t cursor=0;int64_t fills=0,settles=0;
  for(size_t k=0;k<count;k++){
   int64_t j=start+int64_t(k);const Q&q=suffix[k];
   s->dual.quote(int(j),q.t,q.b,q.a);s->loss.quote(int(j),q.t,q.b,q.a);
   int previous=-1;
   while(cursor<n_events&&events[6*cursor]==j){
    const int64_t*e=events+6*cursor++;
    int kind=int(e[1]),id=int(e[2]),side=int(e[3]),units=int(e[4]),net=int(e[5]);
    if(kind<previous||kind<0||kind>1||id<0||uint64_t(id)>=slots||side<0||side>1||units<1)return 0;
    previous=kind;
    if(kind==0){s->dual.settle(id,int(j),q.t,net);s->loss.settle(id,int(j),q.t,net);++settles;}
    else{s->dual.fill(id,int(j),q.t,q.b,q.a,side,units);s->loss.fill(id,int(j),q.t,q.b,q.a,side,units);++fills;}
   }
   if(cursor<n_events&&events[6*cursor]<j)return 0;
  }
  if(cursor!=n_events)return 0;
  // Only after the continuation, independently decode the terminal witness.
  auto target=wu27::unpack(terminal,terminal_len,slots);
  if(target->next!=start+int64_t(count)||target->utc!=suffix[count-1].t||target->bid!=suffix[count-1].b||target->ask!=suffix[count-1].a)return 0;
  wu27::Archive<false>a(slots),b(slots);a(s->dual,s->loss);b(target->dual,target->loss);
  const bool exact=a.bytes==b.bytes;
  const int64_t v[]={start,int64_t(count),fills,settles,int64_t(s->dual.actual.resident()),int64_t(s->loss.live_count()),int64_t(a.bytes.size()),exact};
  std::copy(v,v+8,out);return exact?1:0;
 }catch(...){return 0;}
}
