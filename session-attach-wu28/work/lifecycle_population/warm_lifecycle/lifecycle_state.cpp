// WU28: canonical lifecycle state, preserving independent side-specific learners.
// Historical diagnostic rows, frozen model assets and pointer bindings are not serialized.
namespace wu27 {
#define WU28_FIELDS(T,...) template<class A> void fields(A&a,T&x){a(__VA_ARGS__);}
WU28_FIELDS(H7Record,x.action,x.mark,x.age,x.trend,x.cash,x.success,x.t)
WU28_FIELDS(H7Pending,x.f,x.s,x.anchor,x.action,x.trend,x.mark,x.net,x.closed,x.reached)
WU28_FIELDS(Rec,x.t,x.act,x.mark,x.age,x.value)
WU28_FIELDS(Alt,x.act,x.target,x.floor,x.order,x.done,x.val)
WU28_FIELDS(Shadow,x.i,x.f,x.s,x.anchor,x.mark,x.age,x.due,x.gap,x.actual_done,x.actual,x.alt)
WU28_FIELDS(ProtectShadow,x.s,x.f,x.kind,x.mark,x.age,x.due,x.deadline,x.gap,x.actual_done,x.alt_done,x.actual,x.alt)
WU28_FIELDS(CliffRecord,x.t,x.side,x.role,x.reserve,x.mark,x.age,x.value)
WU28_FIELDS(CliffShadow,x.f,x.s,x.role,x.anchor,x.reserve,x.mark,x.age,x.due,x.deadline,x.gap,x.actual_done,x.alt_done,x.actual,x.alt)
WU28_FIELDS(hgtrail::Pending,x.a,x.c,x.maturity,x.paired,x.mature_time,x.unresolved)
WU28_FIELDS(hgtrail::PathValues,x.net,x.loss,x.worst,x.wait_net,x.wait_loss,x.wait_worst,x.valid)
WU28_FIELDS(hgtrail::Sample,x.e,x.relative,x.path,x.prior)
WU28_FIELDS(hgtrail::Book,x.cells)
WU28_FIELDS(hgtrail::PairMoment,x.mass,x.mass2,x.aa,x.cc,x.ac,x.t)
WU28_FIELDS(hgtrail::Reliability,x.cell)
WU28_FIELDS(policy_lifecycle::Moment,x.n,x.sum,x.sq,x.t)
WU28_FIELDS(policy_lifecycle::Book,x.cells)
WU28_FIELDS(policy_lifecycle::Pending,x.actual,x.route)
#undef WU28_FIELDS
}
namespace wu28 {
// Keep stable indices without copying completed shadow history.
template<class T> struct LiveSlots {
 uint64_t total=0; std::vector<int> active; std::vector<std::pair<int,T>> rows;
 template<class A> void wu27_state(A&a){a(total,active,rows);if(rows.size()>total||active.size()>rows.size())throw std::runtime_error("shadow bounds");int prior=-1;for(auto&v:rows){if(v.first<=prior||uint64_t(v.first)>=total)throw std::runtime_error("shadow index");prior=v.first;}std::set<int> ids;for(int i:active){auto it=std::lower_bound(rows.begin(),rows.end(),i,[](const auto&v,int k){return v.first<k;});if(it==rows.end()||it->first!=i||!ids.insert(i).second)throw std::runtime_error("active shadow index");}}
 static LiveSlots capture(const std::vector<T>&all,const std::vector<int>&active,int ref){LiveSlots s;s.total=all.size();s.active=active;std::set<int> ids(active.begin(),active.end());if(ref>=0)ids.insert(ref);for(int i:ids)s.rows.emplace_back(i,all.at(i));return s;}
 bool matches(const std::vector<T>&all,const std::vector<int>&act,int ref)const{if(total!=all.size()||active!=act)return false;std::set<int> ids(act.begin(),act.end());if(ref>=0)ids.insert(ref);if(ids.size()!=rows.size())return false;auto it=ids.begin();for(auto&v:rows)if(v.first!=*it++)return false;return true;}
 void apply(std::vector<T>&all,std::vector<int>&act){for(auto&v:rows)all[v.first]=std::move(v.second);act=std::move(active);}
};
struct Slice{
 uint64_t magic=0x31385043564c4c54ULL;uint32_t version=1;int64_t next=-1,utc=-1,bid=0,ask=0,native_rows=0,open_id=-1,open_fill=-1;int hold_mode=0,trail_mode=0,trail_variant=0,policy_n=0,shadow_n=0;bool hold_bound=false,trail_bound=false,policy_ready=false; 
 LiveSlots<Shadow> shadow;LiveSlots<CliffShadow> cliff;LiveSlots<ProtectShadow> protect;
 std::array<int64_t,8> hold_stats{};std::array<int64_t,24> trail_stats{};std::array<int64_t,12> policy_stats{};
 std::decay_t<decltype(std::declval<ReplayState&>().actual)> r_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().correct)> r_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().pend_actual)> r_pend_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().pend_correct)> r_pend_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().protection_floor)> r_protection_floor{};
 std::decay_t<decltype(std::declval<ReplayState&>().episode_debt)> r_episode_debt{};
 std::decay_t<decltype(std::declval<ReplayState&>().episode_started)> r_episode_started{};
 std::decay_t<decltype(std::declval<ReplayState&>().ca)> r_ca{};
 std::decay_t<decltype(std::declval<ReplayState&>().cc)> r_cc{};
 std::decay_t<decltype(std::declval<ReplayState&>().pend_ca)> r_pend_ca{};
 std::decay_t<decltype(std::declval<ReplayState&>().pend_cc)> r_pend_cc{};
 std::decay_t<decltype(std::declval<ReplayState&>().pending_debt)> r_pending_debt{};
 std::decay_t<decltype(std::declval<ReplayState&>().prot_actual)> r_prot_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().prot_correct)> r_prot_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().pa)> r_pa{};
 std::decay_t<decltype(std::declval<ReplayState&>().pc)> r_pc{};
 std::decay_t<decltype(std::declval<ReplayState&>().attempts)> r_attempts{};
 std::decay_t<decltype(std::declval<ReplayState&>().hold.actual)> r_hold_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().hold.correct)> r_hold_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().hold.pa)> r_hold_pa{};
 std::decay_t<decltype(std::declval<ReplayState&>().hold.pc)> r_hold_pc{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.actual)> r_trail_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.correct)> r_trail_correct{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.regret)> r_trail_regret{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.reliability)> r_trail_reliability{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.waiting)> r_trail_waiting{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.shadow_order)> r_trail_shadow_order{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.cursor)> r_trail_cursor{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.initialized)> r_trail_initialized{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.online)> r_trail_online{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.incoming)> r_trail_incoming{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.observed)> r_trail_observed{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.expiry)> r_trail_expiry{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.ingested)> r_trail_ingested{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.published)> r_trail_published{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.actual)> r_trail_policy_actual{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.corrective)> r_trail_policy_corrective{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.order)> r_trail_policy_order{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.episode_weight)> r_trail_policy_episode_weight{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.cursor)> r_trail_policy_cursor{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.init)> r_trail_policy_init{};
 std::decay_t<decltype(std::declval<ReplayState&>().trail.policy.pending)> r_trail_policy_pending{};
 template<class A> void wu27_state(A&a){a(magic,version,next,utc,bid,ask,native_rows,open_id,open_fill,hold_mode,trail_mode,trail_variant,policy_n,shadow_n,hold_bound,trail_bound,policy_ready,shadow,cliff,protect,hold_stats,trail_stats,policy_stats,
r_actual,r_correct,r_pend_actual,r_pend_correct,r_protection_floor,r_episode_debt,r_episode_started,r_ca,r_cc,r_pend_ca,r_pend_cc,r_pending_debt,r_prot_actual,r_prot_correct,r_pa,r_pc,r_attempts,r_hold_actual,r_hold_correct,r_hold_pa,r_hold_pc,r_trail_actual,r_trail_correct,r_trail_regret,r_trail_reliability,r_trail_waiting,r_trail_shadow_order,r_trail_cursor,r_trail_initialized,r_trail_online,r_trail_incoming,r_trail_observed,r_trail_expiry,r_trail_ingested,r_trail_published,r_trail_policy_actual,r_trail_policy_corrective,r_trail_policy_order,r_trail_policy_episode_weight,r_trail_policy_cursor,r_trail_policy_init,r_trail_policy_pending);if(magic!=0x31385043564c4c54ULL||version!=1||next<1||native_rows<0||uint64_t(native_rows)!=a.max_slots||ask<bid||open_id>=native_rows||open_fill>=next||open_id< -1||open_fill< -1||(open_id<0)!=(open_fill<0))throw std::runtime_error("lifecycle frontier");}
};
inline std::unique_ptr<Slice> capture(ReplayState&r){
 if(r.failed||r.finalized||r.next<1||r.next>r.n||r.open.size()>1)throw std::runtime_error("invalid lifecycle boundary");
 auto s=std::make_unique<Slice>();auto&q=r.q[r.next-1];s->next=r.next;s->utc=q.t;s->bid=q.b;s->ask=q.a;s->native_rows=r.N;
 int sh=-1,cs=-1,ps=-1;if(!r.open.empty()){auto&p=r.open.front();s->open_id=p.i;s->open_fill=p.f;sh=p.sh;cs=p.cliff_shadow;ps=p.protect_shadow;}
 s->shadow=LiveSlots<Shadow>::capture(r.shadows,r.active_shadows,sh);
 s->cliff=LiveSlots<CliffShadow>::capture(r.cs,r.active_cs,cs);
 s->protect=LiveSlots<ProtectShadow>::capture(r.ps,r.active_ps,ps);
 s->hold_mode=r.hold.mode;s->hold_bound=r.hold.enabled();s->trail_bound=r.trail.quotes!=nullptr;s->trail_mode=hgtrail::mode;s->trail_variant=hgtrail::variant;s->policy_n=policy_lifecycle::pair_n;s->shadow_n=hgtrail::shadow_n;s->policy_ready=policy_lifecycle::ready;
 std::copy_n(r.hold.stats,8,s->hold_stats.begin());std::copy_n(hgtrail::stats,24,s->trail_stats.begin());std::copy_n(policy_lifecycle::counters,12,s->policy_stats.begin());
 s->r_actual=r.actual;
 s->r_correct=r.correct;
 s->r_pend_actual=r.pend_actual;
 s->r_pend_correct=r.pend_correct;
 s->r_protection_floor=r.protection_floor;
 s->r_episode_debt=r.episode_debt;
 s->r_episode_started=r.episode_started;
 s->r_ca=r.ca;
 s->r_cc=r.cc;
 s->r_pend_ca=r.pend_ca;
 s->r_pend_cc=r.pend_cc;
 s->r_pending_debt=r.pending_debt;
 s->r_prot_actual=r.prot_actual;
 s->r_prot_correct=r.prot_correct;
 s->r_pa=r.pa;
 s->r_pc=r.pc;
 s->r_attempts=r.attempts;
 s->r_hold_actual=r.hold.actual;
 s->r_hold_correct=r.hold.correct;
 s->r_hold_pa=r.hold.pa;
 s->r_hold_pc=r.hold.pc;
 s->r_trail_actual=r.trail.actual;
 s->r_trail_correct=r.trail.correct;
 s->r_trail_regret=r.trail.regret;
 s->r_trail_reliability=r.trail.reliability;
 s->r_trail_waiting=r.trail.waiting;
 s->r_trail_shadow_order=r.trail.shadow_order;
 s->r_trail_cursor=r.trail.cursor;
 s->r_trail_initialized=r.trail.initialized;
 s->r_trail_online=r.trail.online;
 s->r_trail_incoming=r.trail.incoming;
 s->r_trail_observed=r.trail.observed;
 s->r_trail_expiry=r.trail.expiry;
 s->r_trail_ingested=r.trail.ingested;
 s->r_trail_published=r.trail.published;
 s->r_trail_policy_actual=r.trail.policy.actual;
 s->r_trail_policy_corrective=r.trail.policy.corrective;
 s->r_trail_policy_order=r.trail.policy.order;
 s->r_trail_policy_episode_weight=r.trail.policy.episode_weight;
 s->r_trail_policy_cursor=r.trail.policy.cursor;
 s->r_trail_policy_init=r.trail.policy.init;
 s->r_trail_policy_pending=r.trail.policy.pending;
 return s;
}
inline std::vector<uint8_t> pack(Slice&s){wu27::Archive<false>a(size_t(s.native_rows));a(s);return std::move(a.bytes);}
inline std::unique_ptr<Slice> unpack(const uint8_t*d,size_t len,size_t slots){if(!d||!len||len>wu27::MAX_BYTES||slots>100000000ULL)throw std::runtime_error("state bound");auto s=std::make_unique<Slice>();wu27::Archive<true>a(slots,d,len);a(*s);if(a.cursor!=len)throw std::runtime_error("suffix");return s;}
template<class T,size_t N> int64_t rows(const std::array<std::deque<T>,N>&b){int64_t n=0;for(auto&x:b)n+=x.size();return n;}
inline int64_t trail_rows(const hgtrail::Book&b){return rows(b.cells[0])+rows(b.cells[1]);}
inline void stats(Slice&s,int64_t*out,size_t size){if(!out)return;const int64_t vals[]={s.next,s.native_rows,s.open_id,s.open_fill,rows(s.r_hold_actual),rows(s.r_hold_correct),int64_t(s.r_hold_pa.size()),int64_t(s.r_hold_pc.size()),trail_rows(s.r_trail_actual),trail_rows(s.r_trail_correct),trail_rows(s.r_trail_regret),int64_t(s.r_trail_waiting.size()),int64_t(s.r_trail_observed.size()),int64_t(s.r_trail_incoming.size()),int64_t(s.shadow.rows.size()),int64_t(s.cliff.rows.size()),int64_t(s.protect.rows.size()),rows(s.r_actual)+rows(s.r_correct),rows(s.r_ca)+rows(s.r_cc),rows(s.r_prot_actual)+rows(s.r_prot_correct),int64_t(s.r_attempts.size()),int64_t(size),int64_t(s.r_trail_ingested),int64_t(s.r_trail_published)};std::copy_n(vals,24,out);}
inline bool restore(ReplayState&r,Slice&s){
 if(r.failed||r.finalized||r.next<1||r.next>r.n||r.open.size()>1)return false;auto&q=r.q[r.next-1];
 if(s.next!=r.next||s.utc!=q.t||s.bid!=q.b||s.ask!=q.a||s.native_rows!=r.N||s.hold_mode!=r.hold.mode||s.hold_bound!=r.hold.enabled()||s.trail_bound!=(r.trail.quotes!=nullptr)||s.trail_variant!=hgtrail::variant||s.trail_mode!=hgtrail::mode||s.policy_ready!=policy_lifecycle::ready||s.policy_n!=policy_lifecycle::pair_n||s.shadow_n!=hgtrail::shadow_n||s.r_trail_online!=r.trail.online)return false;
 int sh=-1,cs=-1,ps=-1,id=-1,fill=-1;if(!r.open.empty()){auto&p=r.open.front();id=p.i;fill=p.f;sh=p.sh;cs=p.cliff_shadow;ps=p.protect_shadow;}
 if(s.open_id!=id||s.open_fill!=fill||!s.shadow.matches(r.shadows,r.active_shadows,sh)||!s.cliff.matches(r.cs,r.active_cs,cs)||!s.protect.matches(r.ps,r.active_ps,ps))return false;
 // All validation and allocations precede application; only owned runtime
 // values and active slots are replaced. Research journals and asset bindings stay intact.
 s.shadow.apply(r.shadows,r.active_shadows);s.cliff.apply(r.cs,r.active_cs);s.protect.apply(r.ps,r.active_ps);
 r.actual=std::move(s.r_actual);
 r.correct=std::move(s.r_correct);
 r.pend_actual=std::move(s.r_pend_actual);
 r.pend_correct=std::move(s.r_pend_correct);
 r.protection_floor=std::move(s.r_protection_floor);
 r.episode_debt=std::move(s.r_episode_debt);
 r.episode_started=std::move(s.r_episode_started);
 r.ca=std::move(s.r_ca);
 r.cc=std::move(s.r_cc);
 r.pend_ca=std::move(s.r_pend_ca);
 r.pend_cc=std::move(s.r_pend_cc);
 r.pending_debt=std::move(s.r_pending_debt);
 r.prot_actual=std::move(s.r_prot_actual);
 r.prot_correct=std::move(s.r_prot_correct);
 r.pa=std::move(s.r_pa);
 r.pc=std::move(s.r_pc);
 r.attempts=std::move(s.r_attempts);
 r.hold.actual=std::move(s.r_hold_actual);
 r.hold.correct=std::move(s.r_hold_correct);
 r.hold.pa=std::move(s.r_hold_pa);
 r.hold.pc=std::move(s.r_hold_pc);
 r.trail.actual=std::move(s.r_trail_actual);
 r.trail.correct=std::move(s.r_trail_correct);
 r.trail.regret=std::move(s.r_trail_regret);
 r.trail.reliability=std::move(s.r_trail_reliability);
 r.trail.waiting=std::move(s.r_trail_waiting);
 r.trail.shadow_order=std::move(s.r_trail_shadow_order);
 r.trail.cursor=std::move(s.r_trail_cursor);
 r.trail.initialized=std::move(s.r_trail_initialized);
 r.trail.online=std::move(s.r_trail_online);
 r.trail.incoming=std::move(s.r_trail_incoming);
 r.trail.observed=std::move(s.r_trail_observed);
 r.trail.expiry=std::move(s.r_trail_expiry);
 r.trail.ingested=std::move(s.r_trail_ingested);
 r.trail.published=std::move(s.r_trail_published);
 r.trail.policy.actual=std::move(s.r_trail_policy_actual);
 r.trail.policy.corrective=std::move(s.r_trail_policy_corrective);
 r.trail.policy.order=std::move(s.r_trail_policy_order);
 r.trail.policy.episode_weight=std::move(s.r_trail_policy_episode_weight);
 r.trail.policy.cursor=std::move(s.r_trail_policy_cursor);
 r.trail.policy.init=std::move(s.r_trail_policy_init);
 r.trail.policy.pending=std::move(s.r_trail_policy_pending);
 std::copy(s.hold_stats.begin(),s.hold_stats.end(),r.hold.stats);std::copy(s.trail_stats.begin(),s.trail_stats.end(),hgtrail::stats);std::copy(s.policy_stats.begin(),s.policy_stats.end(),policy_lifecycle::counters);return true;
}
}
extern "C" int64_t hg_wu28_lifecycle_export(void*p,uint8_t*out,uint64_t cap,int64_t*stats){try{if(!p)return -1;std::lock_guard<std::mutex> lock(event_mutex);auto s=wu28::capture(*static_cast<ReplayState*>(p));auto b=wu28::pack(*s);wu28::stats(*s,stats,b.size());if(out){if(cap!=b.size())return -2;std::copy(b.begin(),b.end(),out);}return b.size();}catch(...){return -3;}}
extern "C" int hg_wu28_lifecycle_verify(const uint8_t*d,uint64_t len,uint64_t slots,int64_t*stats){try{auto s=wu28::unpack(d,len,slots);auto b=wu28::pack(*s);if(b.size()!=len||!std::equal(b.begin(),b.end(),d))return 0;wu28::stats(*s,stats,len);return 1;}catch(...){return 0;}}
extern "C" int hg_wu28_lifecycle_restore(void*p,const uint8_t*d,uint64_t len){try{if(!p)return 0;std::lock_guard<std::mutex> lock(event_mutex);auto&r=*static_cast<ReplayState*>(p);auto s=wu28::unpack(d,len,r.N);auto b=wu28::pack(*s);if(b.size()!=len||!std::equal(b.begin(),b.end(),d))return 0;return wu28::restore(r,*s)?1:0;}catch(...){return 0;}}
