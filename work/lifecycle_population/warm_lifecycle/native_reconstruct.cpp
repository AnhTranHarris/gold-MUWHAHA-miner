// WU34 exact H06 clock-owner wire. No code pointers or raw quote prefix.
#define FIELDS(T,...) template<class A>void fields(A&a,T&x){a(__VA_ARGS__);}
FIELDS(H06R4RActive,x.id,x.fill,x.side,x.next_age)
FIELDS(H06R4NActive,x.id,x.fill,x.side,x.next_age)
FIELDS(H06R4UActive,x.id,x.fill,x.actual_side,x.side,x.observed,x.bar,x.req,x.done)
FIELDS(H06R4BContract,x.event,x.action,x.up,x.down,x.trigger,x.type,x.until)
FIELDS(H06R4BClock,x.lastj,x.lastband,x.laststate,x.count)
FIELDS(H06R4DContract,x.event,x.base,x.minimum,x.maximum,x.horizon,x.trigger,x.target,x.nominal)
FIELDS(H06R4EPair,x.event,x.age,x.horizon,x.latency,x.immediate,x.trigger,x.later,x.target)
FIELDS(H06R4FPending,x.row,x.mask)
FIELDS(H06R4BActive,x.id,x.fill,x.actual,x.side,x.hi,x.lo,x.lastj,x.lastband,x.laststate,x.count,x.ever,x.strict_hi,x.strict_lo,x.contracts,x.branches,x.surface,x.atlas_age,x.atlas,x.seq_slot,x.seq_peak,x.seq_path,x.seq_pending)
FIELDS(H06R4DRow,x.id,x.side,x.event,x.horizon,x.latency,x.trigger,x.settle,x.delta,x.minimum,x.maximum)
FIELDS(H06R4ERow,x.id,x.side,x.event,x.age,x.horizon,x.latency,x.immediate,x.trigger,x.later,x.now_cash,x.later_cash)
FIELDS(H06R4FRow,x.id,x.fill,x.side,x.actual,x.event,x.slot,x.group,x.actual_open,x.actual_request,x.cash,x.settle,x.x)
FIELDS(H06R4FPath,x.id,x.fill,x.side,x.last,x.best,x.worst,x.terminal,x.terminal_fill)
#undef FIELDS
namespace wu34 {
struct Owner {
 uint64_t magic=0x34334f4c43484c54ULL;int next=0,N=0;int64_t utc=0;int bid=0,ask=0;
 std::vector<H06R4RActive> r;std::vector<H06R4NActive> n;std::vector<H06R4BActive> b;std::vector<H06R4UActive> u;
 std::vector<H06R4DRow>drows;std::vector<H06R4ERow>erows;std::vector<H06R4FRow>frows;std::vector<H06R4FPath>paths;
 std::deque<size_t> pending;size_t seen=0;std::array<int64_t,9>counts{};
 std::vector<std::pair<int,int64_t>>requests;
 template<class A>void wu27_state(A&a){
  a(magic,next,N,utc,bid,ask,r,n,b,u,drows,erows,frows,paths,pending,seen,counts,requests);
  if(magic!=0x34334f4c43484c54ULL||next<1||N<1||size_t(N)!=a.max_slots||ask<bid)throw std::runtime_error("WU34 owner header");
  auto valid=[&](int id,int f,int s){return id>=0&&id<N&&f>=0&&f<next&&s>=0&&s<=1;};
  for(auto&x:r)if(!valid(x.id,x.fill,x.side)||x.next_age<0||x.next_age>7)throw std::runtime_error("4R owner");
  for(auto&x:n)if(!valid(x.id,x.fill,x.side)||x.next_age<0||x.next_age>10)throw std::runtime_error("4N owner");
  for(auto&x:u)if(!valid(x.id,x.fill,x.side)||x.observed>=next)throw std::runtime_error("4U owner");
  for(auto&x:b){if(!valid(x.id,x.fill,x.side)||x.lastj>=next||x.seq_path>=int(paths.size()))throw std::runtime_error("4B owner");for(auto&p:x.seq_pending)if(p.row>=frows.size()||p.mask>7)throw std::runtime_error("4F pending");}
  for(auto i:pending)if(i>=seen)throw std::runtime_error("4W pending");
  std::set<int>ids;for(auto&p:requests)if(p.first<0||p.first>=N||!ids.insert(p.first).second||p.second>=next)throw std::runtime_error("WU34 requests");
 }
};
inline Owner capture(ReplayState&r){
 if(r.next<1||r.next>r.n||r.failed||r.finalized)throw std::runtime_error("WU34 frontier");
 Owner s;s.next=r.next;s.N=r.N;auto&q=r.q[r.next-1];s.utc=q.t;s.bid=q.b;s.ask=q.a;
 s.r=r.h06r4r_active;s.n=r.h06r4n_active;s.b=r.h06r4b_active;s.u=r.h06r4u_active;
 s.drows=r.h06r4d_rows;s.erows=r.h06r4e_rows;s.frows=r.h06r4f_rows;s.paths=r.h06r4f_paths;
 s.pending=r.h06r4w_pending;s.seen=r.h06r4r_seen;
 s.counts={r.h06r4r_deliveries,r.h06r4n_deliveries,r.h06r4b_events,r.h06r4b_resolutions,r.h06r4e_events,r.h06r4t_deliveries,r.h06r4u_observations,r.h06r4u_resolutions,r.h06r4w_deliveries};
 for(size_t i=r.dl41.actual.first();i<r.dl41.actual.size();i++){int id=int(r.dl41.actual.at(i).id);s.requests.push_back({id,r.receipt[size_t(id)*COLS+2]});}
 return s;
}
inline std::vector<uint8_t>pack(Owner&s){wu27::Archive<false>a(s.N);a(s);return std::move(a.bytes);}
inline Owner decode(const uint8_t*p,size_t n,int N){if(!p||!n||n>wu27::MAX_BYTES||N<1)throw std::runtime_error("WU34 bytes");Owner s;wu27::Archive<true>a(N,p,n);a(s);if(a.cursor!=n||pack(s)!=std::vector<uint8_t>(p,p+n))throw std::runtime_error("WU34 canonical");return s;}
inline void apply(ReplayState&r,Owner&&s){
 if(s.next!=r.next||s.N!=r.N||s.utc!=r.q[r.next-1].t||s.bid!=r.q[r.next-1].b||s.ask!=r.q[r.next-1].a||s.seen!=r.dl41.actual.size())throw std::runtime_error("WU34 owner frontier");
 r.h06r4r_active=std::move(s.r);r.h06r4n_active=std::move(s.n);r.h06r4b_active=std::move(s.b);r.h06r4u_active=std::move(s.u);
 r.h06r4d_rows=std::move(s.drows);r.h06r4e_rows=std::move(s.erows);r.h06r4f_rows=std::move(s.frows);r.h06r4f_paths=std::move(s.paths);
 r.h06r4w_pending=std::move(s.pending);r.h06r4r_seen=s.seen;
 auto&c=s.counts;r.h06r4r_deliveries=c[0];r.h06r4n_deliveries=c[1];r.h06r4b_events=c[2];r.h06r4b_resolutions=c[3];r.h06r4e_events=c[4];r.h06r4t_deliveries=c[5];r.h06r4u_observations=c[6];r.h06r4u_resolutions=c[7];r.h06r4w_deliveries=c[8];
 for(auto&p:s.requests)r.receipt[size_t(p.first)*COLS+2]=p.second;
}
static thread_local std::map<std::tuple<int,int,int>,std::array<int,26>> bars;
static int fill(int,int,int){return 1;}
static int land(int,int,int,int,unsigned,int){return 1;}
static int hazard(int,int,int,int,int,int,int,int,int){return 1;}
static int atlas(int,int,int,int,int,int,int,int,int,int,int,int,int,int,int){return 1;}
static int mature(int,int,int,int,int,int,const int64_t*){return 1;}
static int uobs(int id,int,int side,int j,int,int,int*out){auto k=bars.find({id,side,j});if(k==bars.end())return 0;std::copy(k->second.begin(),k->second.end(),out);bars.erase(k);return 1;}
static int ures(int,int,int,int,int,const int*){return 1;}
struct BaseScope{int old;BaseScope(int b):old(wu34_quote_base){wu34_quote_base=b;}~BaseScope(){wu34_quote_base=old;bars.clear();}};
}
extern "C" int64_t hg_wu34_owner_export(void*p,uint8_t*out,uint64_t n){
 try{if(!p)return -1;std::lock_guard<std::mutex>l(event_mutex);auto s=wu34::capture(*static_cast<ReplayState*>(p));auto bytes=wu34::pack(s);if(out){if(n!=bytes.size())return -2;std::copy(bytes.begin(),bytes.end(),out);}return bytes.size();}catch(...){return -3;}
}
extern "C" int hg_wu34_owner_restore(void*p,const uint8_t*d,uint64_t n){
 try{if(!p)return 0;std::lock_guard<std::mutex>l(event_mutex);auto&r=*static_cast<ReplayState*>(p);auto s=wu34::decode(d,n,r.N);
 auto live=wu34::capture(r);if(wu34::pack(s)!=wu34::pack(live))return 0;wu34::apply(r,std::move(s));return 1;}catch(...){return 0;}
}
extern "C" int hg_wu34_trace_begin(void*p,const char*frames,const char*calls){
 try{if(!p||!frames||!calls)return 0;std::lock_guard<std::mutex>l(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(r.wu34_trace)return 0;auto t=std::make_shared<WU34Trace>();t->frames=fopen(frames,"wb");t->calls=fopen(calls,"wb");if(!t->frames||!t->calls)return 0;r.wu34_trace=t;return 1;}catch(...){return 0;}
}
extern "C" int hg_wu34_trace_end(void*p){
 try{if(!p)return 0;std::lock_guard<std::mutex>l(event_mutex);auto&r=*static_cast<ReplayState*>(p);if(!r.wu34_trace)return 0;bool ok=fflush(r.wu34_trace->frames)==0&&fflush(r.wu34_trace->calls)==0;r.wu34_trace.reset();return ok;}catch(...){return 0;}
}
// Independent engineering continuation: new genuine ReplayState constructor;
// only the H06 dispatch and ledger owners are restored. No trading decision
// engine is invoked; observed execution facts and 4U bar replies are inputs.
extern "C" int hg_wu34_continue(const uint8_t*comp,uint64_t clen,const uint8_t*own,uint64_t olen,
 const Q*q,int base,int end,int N,const int64_t*frames,int nf,const int64_t*calls,int nc,
 const uint8_t*target_comp,uint64_t tclen,const uint8_t*target_owner,uint64_t tolen,
 const char*outcalls,int64_t*stats){
 try{
  if(!q||!frames||!calls||!stats||!outcalls||N<1||N>1000000||nf<1||nc<0||base<0||end<=base)return 0;
  std::lock_guard<std::mutex>lock(event_mutex);wu34::BaseScope guard(base);
  auto c=wu27::unpack(comp,clen,N);auto o=wu34::decode(own,olen,N);int start=c->next;
  if(start!=o.next||start<=base||nf!=end-start||q[start-1].t!=c->utc||q[start-1].b!=c->bid||q[start-1].a!=c->ask)return 0;
  // New non-trading handle. Only constructor-required storage is initialized.
  std::vector<int> dummy(N+1);std::vector<int8_t> sides(N);std::vector<int64_t> receipts(size_t(N)*COLS);std::array<int64_t,36>diag{};
  auto r=std::make_unique<ReplayState>(q,end,end,dummy.data(),sides.data(),N,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,0,0,0,&c->account,receipts.data(),diag.data(),nullptr,nullptr,nullptr,nullptr,0.,0.,0.,0,0,start);
  r->open=std::move(c->open);r->dl41=std::move(c->dual);r->loss_book=std::move(c->loss);
  // Fresh process-local callbacks: no saved pointer. 4U bar responses are
  // externally observed callback replies, not newly generated predictions.
  r->h06r4t_fill=wu34::fill;r->h06r4r_observe=wu34::land;r->h06r4n_observe=wu34::land;
  r->h06r4b_observe=wu34::hazard;r->h06r4b_resolved=wu34::hazard;r->h06r4e_observe=wu34::atlas;r->h06r4w_mature=wu34::mature;
  r->h06r4u_observe=wu34::uobs;r->h06r4u_resolved=wu34::ures;r->h06r4d_enabled=true;r->h06r4f_enabled=true;
  wu34::apply(*r,std::move(o));
  for(int i=0;i<nc;){if(nc-i<3)return 0;int type=calls[i],n=calls[i+2];i+=3;if(n<0||n>nc-i)return 0;
   if(type==8){if(n!=32)return 0;std::array<int,26>a{};for(int j=0;j<26;j++)a[j]=calls[i+6+j];if(!wu34::bars.emplace(std::make_tuple(int(calls[i]),int(calls[i+2]),int(calls[i+3])),a).second)return 0;}i+=n;}
  r->wu34_trace=std::make_shared<WU34Trace>();r->wu34_trace->calls=fopen(outcalls,"wb");if(!r->wu34_trace->calls)return 0;
  int fills=0,settles=0;
  for(int k=0;k<nf;k++){
   const int64_t*v=frames+15*k;int j=start+k;if(v[0]!=j||v[1]<0||v[1]>1||q[j].t<q[j-1].t)return 0;
   r->dl41.quote(j,q[j].t,q[j].b,q[j].a);r->loss_book.quote(j,q[j].t,q[j].b,q[j].a);
   if(v[5]>=0){if(v[5]>=N)return 0;r->dl41.settle(v[5],j,q[j].t,v[6]);r->loss_book.settle(v[5],j,q[j].t,v[6]);r->receipt[size_t(v[5])*COLS+2]=v[7];++settles;}
   if(v[2]>=0){if(v[2]>=N||v[3]<0||v[3]>1||v[4]<1)return 0;r->dl41.fill(v[2],j,q[j].t,q[j].b,q[j].a,v[3],v[4]);r->loss_book.fill(v[2],j,q[j].t,q[j].b,q[j].a,v[3],v[4]);++fills;}
   r->open.clear();if(v[8]>=0){if(v[8]>=N||v[9]<base||v[9]>j)return 0;Position p{};p.i=v[8];p.f=v[9];p.s=v[10];p.units=v[11];p.phase=v[12];p.order.ord=v[13];r->open.push_back(p);r->receipt[size_t(v[8])*COLS+2]=v[14];}
   r->dispatch_h06(j,v[1]);r->next=j+1;
  }
  if(!wu34::bars.empty()||fflush(r->wu34_trace->calls))return 0;r->wu34_trace.reset();
  auto tc=wu27::unpack(target_comp,tclen,N);auto to=wu34::decode(target_owner,tolen,N);auto got=wu34::capture(*r);
  wu27::Archive<false>a(N),b(N);a(r->dl41,r->loss_book);b(tc->dual,tc->loss);
  bool ledger=a.bytes==b.bytes,owner=wu34::pack(got)==wu34::pack(to);
  int64_t out[]={start,end,base,nf,fills,settles,ledger,owner,int64_t(got.frows.size()),int64_t(got.drows.size()),int64_t(got.erows.size())};std::copy(out,out+11,stats);return ledger&&owner;
 }catch(const std::exception&e){fprintf(stderr,"WU34 continuation: %s\n",e.what());return 0;}catch(...){return 0;}
}
