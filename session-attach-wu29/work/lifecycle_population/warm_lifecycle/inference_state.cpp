// Matching-frontier recovery for AOVL V12-V21 active inference state.
// No archived quotes are saved or advanced, and no callback addresses are persisted.
namespace wu29 {
struct Slice {
 uint64_t magic=0x313953564f41544cULL;uint32_t version=1;
 int64_t next=-1,utc=-1,bid=0,ask=0,native_rows=0;
 hgaovl::Connection::WU29State state;
 explicit Slice(hgaovl::Connection&c):state(c.wu29_capture()){}
 template<class A>void wu27_state(A&a){a(magic,version,next,utc,bid,ask,native_rows,state);if(magic!=0x313953564f41544cULL||version!=1||next<1||ask<bid||native_rows<0||uint64_t(native_rows)!=a.max_slots)throw std::runtime_error("inference frontier");}
};
inline std::vector<uint8_t> pack(Slice&s){wu27::Archive<false>a(s.native_rows);a(s);return std::move(a.bytes);}
inline std::unique_ptr<Slice> decode(const uint8_t*d,size_t n,size_t cap){if(!d||!n||n>wu27::MAX_BYTES||cap>100000000ULL)throw std::runtime_error("wire bounds");auto c=std::make_unique<hgaovl::Connection>();auto s=std::make_unique<Slice>(*c);wu27::Archive<true>a(cap,d,n);a(*s);if(a.cursor!=n)throw std::runtime_error("unexpected suffix");return s;}
inline std::unique_ptr<Slice> capture(ReplayState&r){if(r.failed||r.finalized||r.next<1||r.next>r.n)throw std::runtime_error("invalid boundary");auto s=std::make_unique<Slice>(r.reciprocal.aovl());auto&q=r.q[r.next-1];s->next=r.next;s->utc=q.t;s->bid=q.b;s->ask=q.a;s->native_rows=r.N;return s;}
inline void stats(Slice&s,int64_t*out,size_t n){if(!out)return;auto&v=s.state;const int64_t x[]={s.next,s.native_rows,int64_t(n),v.received_frontier,int64_t(v.frames_count),int64_t(v.probes_count),int64_t(v.events_count),int64_t(v.v12.active.size()),int64_t(v.v13.active.size()),int64_t(v.v14.active.size()),int64_t(v.v15.active.size()),int64_t(v.v16.active.size()),int64_t(v.v17.active.size()),int64_t(v.v18.active.size()),int64_t(v.v19.active.size()),int64_t(v.v20.active.size()),int64_t(v.v21.active.size()),int64_t(v.v19.wait.size()),int64_t(v.v20.processed),int64_t(v.v21.processed)};std::copy_n(x,20,out);}
}
extern "C" int64_t hg_wu29_inference_export(void*p,uint8_t*out,uint64_t cap,int64_t*stats){try{if(!p)return -1;std::lock_guard<std::mutex> lock(event_mutex);auto s=wu29::capture(*static_cast<ReplayState*>(p));auto b=wu29::pack(*s);wu29::stats(*s,stats,b.size());if(out){if(b.size()!=cap)return -2;std::copy(b.begin(),b.end(),out);}return b.size();}catch(...){return -3;}}
extern "C" int hg_wu29_inference_verify(const uint8_t*d,uint64_t n,uint64_t cap,int64_t*out){try{auto s=wu29::decode(d,n,cap);auto b=wu29::pack(*s);if(b.size()!=n||!std::equal(b.begin(),b.end(),d))return 0;wu29::stats(*s,out,n);return 1;}catch(...){return 0;}}
extern "C" int hg_wu29_inference_restore(void*p,const uint8_t*d,uint64_t n){try{if(!p)return 0;std::lock_guard<std::mutex> lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(r.failed||r.finalized||r.next<1||r.next>r.n)return 0;auto s=wu29::decode(d,n,r.N);auto&q=r.q[r.next-1];auto&c=r.reciprocal.aovl();if(s->next!=r.next||s->utc!=q.t||s->bid!=q.b||s->ask!=q.a||!c.wu29_matches(s->state))return 0;auto b=wu29::pack(*s);if(b.size()!=n||!std::equal(b.begin(),b.end(),d))return 0;c.wu29_restore(std::move(s->state));return 1;}catch(...){return 0;}}
