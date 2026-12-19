// WU27 wire format: canonical little-endian scalars; no padding, addresses,
// compiler object representations, historical by-id vector, or callback pointers.
#include <type_traits>
#include <cstdint>
#include <cstring>
#include <limits>
#include <set>
namespace wu27 {
constexpr uint64_t MAX_BYTES=32ULL*1024*1024;
static_assert(sizeof(size_t)==8 && sizeof(int)==4 && sizeof(float)==4 && sizeof(double)==8,"qualified 64-bit scalar ABI");
static_assert(std::numeric_limits<float>::is_iec559&&std::numeric_limits<double>::is_iec559,"IEEE754 required");
template<bool Read> struct Archive {
 static constexpr bool reading=Read;
 size_t max_slots; const uint8_t* in=nullptr;size_t length=0,cursor=0;std::vector<uint8_t> bytes;
 explicit Archive(size_t cap,const uint8_t* src=nullptr,size_t len=0):max_slots(cap),in(src),length(len){}
 void block(uint8_t* p,size_t n){
  if constexpr(Read){if(n>length-cursor)throw std::runtime_error("truncated state");std::memcpy(p,in+cursor,n);cursor+=n;}
  else{if(n>MAX_BYTES-bytes.size())throw std::runtime_error("state byte bound");bytes.insert(bytes.end(),p,p+n);}
 }
 template<class U> void unsigned_value(U& v){uint8_t b[sizeof(U)]{};
  if constexpr(!Read)for(size_t i=0;i<sizeof(U);i++)b[i]=uint8_t(v>>(8*i));
  block(b,sizeof(U));if constexpr(Read){v=0;for(size_t i=0;i<sizeof(U);i++)v|=U(b[i])<<(8*i);}
 }
 template<class T> void item(T& t){
  if constexpr(std::is_same_v<T,bool>){uint8_t v=t?1:0;unsigned_value(v);if(v>1)throw std::runtime_error("invalid bool");if constexpr(Read)t=v!=0;}
  else if constexpr(std::is_integral_v<T>){using U=std::make_unsigned_t<T>;U b=0;if constexpr(!Read)std::memcpy(&b,&t,sizeof(T));unsigned_value(b);if constexpr(Read)std::memcpy(&t,&b,sizeof(T));}
  else if constexpr(std::is_floating_point_v<T>){using U=std::conditional_t<sizeof(T)==4,uint32_t,uint64_t>;U b=0;if constexpr(!Read)std::memcpy(&b,&t,sizeof(T));unsigned_value(b);if constexpr(Read)std::memcpy(&t,&b,sizeof(T));}
  else fields(*this,t);
 }
 template<class... T> void operator()(T&... t){(item(t),...);}
 size_t count(size_t n){uint64_t x=n;item(x);if(x>MAX_BYTES|| (Read&&x>length-cursor))throw std::runtime_error("collection size bound");return size_t(x);}
};
template<class A,class T,size_t N> void fields(A&a,std::array<T,N>&s){for(auto&x:s)a(x);}
template<class A,class T,size_t N> void fields(A&a,T(&s)[N]){for(auto&x:s)a(x);}
template<class A,class T,class U> void fields(A&a,std::pair<T,U>&s){a(s.first,s.second);}
template<class A,class T,class Alloc> void fields(A&a,std::vector<T,Alloc>&s){auto n=a.count(s.size());if constexpr(A::reading)s.resize(n);for(auto&x:s)a(x);}
template<class A,class T,class Alloc> void fields(A&a,std::deque<T,Alloc>&s){auto n=a.count(s.size());if constexpr(A::reading)s.resize(n);for(auto&x:s)a(x);}
template<class A,class K,class T> void fields(A&a,std::map<K,T>&s){auto n=a.count(s.size());if constexpr(A::reading){s.clear();for(size_t i=0;i<n;i++){K k{};T v{};a(k,v);if(!s.emplace(k,std::move(v)).second)throw std::runtime_error("duplicate map key");}}else for(auto&kv:s){K k=kv.first;a(k,kv.second);}}
template<class A,class T> void fields(A&a,std::set<T>&s){auto n=a.count(s.size());if constexpr(A::reading){s.clear();for(size_t i=0;i<n;i++){T v{};a(v);if(!s.insert(v).second)throw std::runtime_error("duplicate set key");}}else for(auto x:s)a(x);}
template<class A,class T> auto fields(A&a,T&s)->decltype(s.wu27_state(a),void()){s.wu27_state(a);}
#define WU27_FIELDS(Type,...) template<class A> void fields(A&a,Type&x){a(__VA_ARGS__);}
WU27_FIELDS(hg49::Run,x.start,x.floor,x.longest,x.runs,x.first,x.best)
WU27_FIELDS(hg49::Executable,x.request,x.request_ms,x.settle,x.cash)
WU27_FIELDS(hg41::Actual,x.id,x.fill,x.ms,x.side,x.units,x.bid,x.ask,x.settle,x.settle_ms,x.unit_cash,x.total_cash)
WU27_FIELDS(hg41::Virtual,x.id,x.fill,x.ms,x.units,x.bid,x.ask,x.mature,x.mature_ms,x.gap,x.peak,x.exit,x.strict_peak,x.strict_exit,x.covered,x.strict_covered,x.early_mature,x.early_covered,x.early_peak,x.early_exit,x.first_positive,x.persistence,x.executable)
WU27_FIELDS(hg43::Context,x.g,x.a,x.group,x.original,x.valid,x.recent_cash)
WU27_FIELDS(hg3::Moments,x.weight,x.teacher_sum,x.receiver_sum,x.teacher_sq,x.receiver_sq,x.cross,x.signs,x.unique,x.latency_weight,x.latency_teacher,x.latency_receiver,x.latency_cross,x.persistence_teacher,x.persistence_receiver,x.teacher_total,x.receiver_total,x.count,x.latest)
WU27_FIELDS(hg3::Forecast,x.w,x.sum,x.square,x.latest)
WU27_FIELDS(hg3::Calibration,x.weight,x.sum_forecast,x.sum_outcome,x.forecast_sq,x.outcome_sq,x.cross,x.squared_error,x.count,x.latest)
WU27_FIELDS(hg3::Relationship,x.teacher,x.recipient,x.pair,x.window_count,x.cases,x.calibration)
WU27_FIELDS(hg3::EntryEvidence,x.ordinal,x.time,x.fit_end,x.state,x.input,x.output,x.group,x.valid,x.advice,x.trace)
WU27_FIELDS(hg3::ContextRecord,x.context,x.clocks,x.ordinal,x.time,x.published,x.entry)
WU27_FIELDS(hgobserved::Path,x.ready,x.duration,x.reason,x.raw,x.payload,x.cols,x.basis)
WU27_FIELDS(hgaovl::V4Horizon,x.h15,x.h30,x.a15,x.a30)
WU27_FIELDS(hgaovl::Record,x.observed,x.id,x.fill,x.decision,x.actual_ready,x.path_ready,x.grade_ready,x.actual_side,x.units,x.actual_cash,x.path,x.strict_profit,x.strict_loss,x.strict_valid,x.meta,x.grade,x.raw_valid,x.r1_label_ready,x.r1_label,x.r1_meta,x.r1_valid,x.exec,x.exits,x.exec_ready,x.v4path)
WU27_FIELDS(hgtrail::Context,x.x,x.group,x.side)
WU27_FIELDS(hgtrail::Episode,x.i,x.f,x.s,x.group,x.anchor,x.end,x.units,x.mark,x.peak,x.minmark,x.giveback,x.net,x.time,x.ctx,x.request,x.request_time,x.research_trigger)
WU27_FIELDS(hgtrail::Visit,x.used,x.e)
WU27_FIELDS(hgtrail::Track,x.visits,x.floor,x.last_j,x.last_group,x.last_t,x.triggered,x.policy_route,x.first_commit,x.policy_start)
WU27_FIELDS(Order,x.ord,x.t)
WU27_FIELDS(Position,x.native_plerci_seen,x.native_plerci_first,x.native_plerci_relmark,x.native_plerci_reclaimed,x.trailing,x.coop_bin,x.coop_phase,x.coop_h7,x.coop_h9,x.coop_pe,x.coop_h7ord,x.coop_h7score,x.coop_h7prob,x.coop_h7adj,x.coop_h7bonus,x.coop_h9score,x.coop_e_gain,x.coop_e_benefit,x.coop_e_util,x.coop_e_adv,x.coop_e_rho,x.coop_e_seq,x.coop_cu,x.coop_cb,x.coop_cg,x.coop_eord,x.coop_cord,x.coop_kind,x.i,x.f,x.s,x.units,x.phase,x.act7,x.act9,x.row7,x.rowE,x.anchor,x.mark9,x.age9,x.sh,x.target,x.floor,x.due,x.session_flatten,x.order,x.gap,x.forced,x.pred,x.margin,x.tail95,x.tailmark,x.tailvalid,x.protect,x.protect_kind,x.protect_mark,x.protect_age,x.protect_shadow,x.protect_close,x.protect_hold,x.hi,x.lo,x.peak_j,x.cliff_shadow,x.seen,x.prev_mark,x.hold_anchor,x.hold_act,x.hold_trend,x.hold_mark,x.hold_reached,x.prev_valid,x.override_seen,x.block_until)
WU27_FIELDS(State,x.bal,x.peak,x.min_eq,x.max_dd,x.max_dd_pct,x.min_bal,x.min_free,x.min_level,x.max_margin,x.max_open,x.quote_count)
#undef WU27_FIELDS
}
