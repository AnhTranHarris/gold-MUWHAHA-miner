from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def sub(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError(a)
 s=s.replace(a,b)
sub('NativeProtectionSource protection_source=nullptr;', '''const uint8_t* native_trail_valid=nullptr; int native_trail_rows=0;uint64_t native_drained=0;
 bool qualified_trail(int i)const{return !native_trail_valid||(i>=0&&i<native_trail_rows&&native_trail_valid[i]);}
 NativeProtectionSource protection_source=nullptr;''')
# Missing original source provenance is not represented as a fabricated score.
# It still receives the entire inherited mode-1 lifecycle and landmarks.
sub('trail.settle(p.trailing,p.i,p.f,p.s,j,q[j].t,p.units,net,p.gap||q[j].t-q[p.f].t>=MAXAGE,p.order.ord,p.order.t);', '''{int tm=hgtrail::mode;if(tm==4&&!qualified_trail(p.i))hgtrail::mode=1;
 trail.settle(p.trailing,p.i,p.f,p.s,j,q[j].t,p.units,net,p.gap||q[j].t-q[p.f].t>=MAXAGE,p.order.ord,p.order.t);hgtrail::mode=tm;}''')
sub('if(!hgtrail::mode||p.phase==3)return;','''if(!hgtrail::mode||p.phase==3)return;
    struct RestoreTrailMode{int old;~RestoreTrailMode(){hgtrail::mode=old;}} restore_trail{hgtrail::mode};
    if(hgtrail::mode==4&&!qualified_trail(p.i))hgtrail::mode=1;''')
sub('if(hgtrail::entry&&p.i<hgtrail::entry_n){','if(qualified_trail(p.i)&&hgtrail::entry&&p.i<hgtrail::entry_n){')
sub('x[37]=hgtrail::entry&&p.i<hgtrail::entry_n?', 'x[37]=qualified_trail(p.i)&&hgtrail::entry&&p.i<hgtrail::entry_n?')
sub('for(const auto&e:v)a.trail.ingest(e,j);a.source_cursor=hi;', 'for(const auto&e:v)if(a.qualified_trail(e.i))a.trail.ingest(e,j);a.source_cursor=hi;')
sub('extern "C" int hg_native_protection_bind(', '''extern "C" int hg_native_trail_bind(void*p,int m,const float*frame,const uint8_t*valid,int n){
 if(!p||!frame||!valid||n<=0||(m!=1&&m!=4))return 0;
 std::lock_guard<std::mutex> lk(event_mutex);auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||a.trail.online||n!=a.N)return 0;
 ReplayState::Activation active(a);a.native_trail_valid=valid;a.native_trail_rows=n;
 hgtrail::mode=m;a.lane_mode=m;hgtrail::entry=frame;hgtrail::entry_n=n;
 hgtrail::shadow=nullptr;hgtrail::shadow_n=0;a.trail.online=m==4;return 1;
}
extern "C" int hg_native_protection_bind(''')
# Generate rolling book code without changing legacy caller behavior. The
# original read-only model prior remains frozen; only live observations expire.
h=Path.cwd()/'cooperative_trail.hpp'
t=h.read_text()
t=t.replace('bool online=false;std::deque<Episode> incoming;', 'bool online=false,rolling=false;std::deque<Episode> incoming;')
t=t.replace('if(!quotes||j<=0)return;','''if(!quotes||j<=0)return;
  if(rolling){// expire only affected cells when consulted; no 72-cell per-quote scans
   auto cutoff=quotes[j-1].t-120000;
   while(!incoming.empty()&&incoming.front().time<cutoff)incoming.pop_front();
   for(size_t k=0;k<waiting.size();){if(waiting[k].a.time<cutoff){waiting[k]=waiting.back();waiting.pop_back();}else ++k;}
  }''')
# No longer permit an expired sample into the transport kernel.
t=t.replace('if(e.time>now)return 0.;double dt=double(now-e.time);','if(e.time>now||now-e.time>120000)return 0.;double dt=double(now-e.time);')
# Only the native branch uses this header. Physical bounded retention on the
# per-cell access path, as well as a sweep once per second.
t=t.replace('bool online=false,rolling=false;', 'int64_t sweep=-1;bool online=false,rolling=false;')
t=t.replace('auto cutoff=quotes[j-1].t-120000;', '''auto cutoff=quotes[j-1].t-120000;
   if(sweep<0||quotes[j-1].t-sweep>=1000){for(auto*b:{&actual,&correct,&regret})for(auto&side:b->cells)for(auto&cell:side)while(!cell.empty()&&cell.front().e.time<cutoff)cell.pop_front();sweep=quotes[j-1].t;}''')
# Check sample field naming rather than guess.
p.with_name('cooperative_trail.hpp').write_text(t)
# The reliability moments also expire, rather than retaining arbitrary dates
# via an exponentially decayed accumulator. Preserve the three original
# clocks and all independent action/side/context/component cells.
r=(Path.cwd()/'parent/c43/native_headers/reliability.hpp').read_text()
r=r.replace('static constexpr double tau[3]', '''struct Witness{int64_t t,event_t;std::array<double,C> a,b;};
 std::array<std::array<std::array<std::deque<Witness>,ACTIONS>,K>,2> history;
 bool rolling=false;
 void expire(int s,int g,int k,int64_t now){
   auto&v=history[s][g][k];if(v.empty()||now-v.front().event_t<=120000)return;
   while(!v.empty()&&now-v.front().event_t>120000)v.pop_front();
   auto&m=cell[s][g][k];m={};
   for(const auto&w:v)for(int c=0;c<C;++c)for(int h=0;h<3;++h)m[c][h].add(w.a[c],w.b[c],w.t,tau[h]);
 }
 void sweep_expired(int64_t now){if(rolling)for(int s=0;s<2;++s)for(int g=0;g<K;++g)for(int k=0;k<ACTIONS;++k)expire(s,g,k,now);}
 static constexpr double tau[3]''')
r=r.replace('auto z=terms(y),x=terms(a),v=terms(b);for', '''auto z=terms(y),x=terms(a),v=terms(b);if(rolling){expire(e.s,e.group,k,now);Witness w{};w.t=now;w.event_t=e.time;for(int c=0;c<C;++c){w.a[c]=x[c]-z[c];w.b[c]=v[c]-z[c];}history[e.s][e.group][k].push_back(w);}for''')
r=r.replace('int64_t now){double w=0;','int64_t now){if(rolling)expire(side,group,action,now);double w=0;')
p.with_name('reliability.hpp').write_text(r)
t=t.replace('sweep=quotes[j-1].t;', 'reliability.sweep_expired(quotes[j-1].t);sweep=quotes[j-1].t;')
p.with_name('cooperative_trail.hpp').write_text(t)
s=s.replace('a.trail.online=m==4;return 1;', 'a.trail.online=m==4;a.trail.rolling=true;a.trail.reliability.rolling=true;return 1;')
sub('extern "C" int hg_event_pair_advance(void* obs,void* act,int limit,int sparse){', '''extern "C" int hg_native_trail_drain(void*obs,void*act,FILE*of,FILE*af){
 std::lock_guard<std::mutex>lk(event_mutex);if(!obs||!act||obs==act||!of||!af)return 0;
 auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);
 if(o.failed||a.failed||o.next!=a.next||!a.trail.online||a.source_cursor!=o.episodes.size())return 0;
 if((!o.episodes.empty()&&fwrite(o.episodes.data(),sizeof(hgtrail::Episode),o.episodes.size(),of)!=o.episodes.size())||
 (!a.episodes.empty()&&fwrite(a.episodes.data(),sizeof(hgtrail::Episode),a.episodes.size(),af)!=a.episodes.size()))return 0;
 o.native_drained+=o.episodes.size();a.native_drained+=a.episodes.size();
 o.episodes.clear();a.episodes.clear();a.source_cursor=0;return 1;
}
extern "C" uint64_t hg_native_trail_drained(void*p){return p?static_cast<ReplayState*>(p)->native_drained:0;}
extern "C" int hg_native_pair_step(void*obs,void*act,int limit,void(*lane)(void*,int),void*ctx){
 std::lock_guard<std::mutex>lk(event_mutex);if(!obs||!act||obs==act||!lane||!ctx)return 0;
 auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);
 if(o.finalized||a.finalized||o.failed||a.failed||o.lane_mode!=1||a.lane_mode!=4||!a.trail.online||o.q!=a.q||o.f!=a.f||o.side!=a.side||o.n!=a.n||o.next!=a.next||a.source_cursor!=o.episodes.size()||limit!=a.next+1||limit>a.n||o.skip_i!=a.skip_i||o.rebound_i!=a.rebound_i)return 0;
 try{int j=a.next;lane(ctx,0);o.advance(limit);lane(ctx,1);a.advance(limit);deliver(a,o,j);return 1;}catch(const std::exception&e){a.failed=o.failed=true;fprintf(stderr,"paired native: %s\\n",e.what());return 0;}
}
extern "C" int hg_event_pair_advance(void* obs,void* act,int limit,int sparse){''')

# Strict shared chronological market sensing for the paired native lanes.
# Economics, order state, profit/loss paths and release authorities stay private.
sub('struct ReplayState {', """struct PairSense42{
 hg42::Sensing sensor;
 int64_t packet_at=-2;
 std::array<float,180> features{};
 std::array<int64_t,80> clocks{};
 uint64_t updates=0,packets=0,reuses=0;
 void receive(int j,Q q){sensor.receive(j,q);++updates;}
 void packet(float*f,int64_t*c){
  if(packet_at!=sensor.ordinal){sensor.fast.features(features.data());clocks=sensor.clocks.view();packet_at=sensor.ordinal;++packets;}
  else ++reuses;
  std::copy(features.begin(),features.end(),f);std::copy(clocks.begin(),clocks.end(),c);
 }
};
struct ReplayState {""")
sub('hg42::Sensing sense42;', 'std::shared_ptr<PairSense42> sense42=std::make_shared<PairSense42>();bool pair_defer_sense=false;')
sub('sense42.fast.features(sense42_features.data()+180LL*packet_slot(k));auto sw=sense42.clocks.view();std::copy(sw.begin(),sw.end(),sense42_clocks.begin()+80LL*packet_slot(k));','sense42->packet(sense42_features.data()+180LL*packet_slot(k),sense42_clocks.data()+80LL*packet_slot(k));')
sub('if(sense42.enabled)sense42.receive(j,q[j]);','if(sense42->sensor.enabled&&!pair_defer_sense)sense42->receive(j,q[j]);')
sub('void advance(int limit){if(finalized||failed||limit<next||limit>n)', 'void advance(int limit){if((sense42.use_count()>1&&!pair_defer_sense)||finalized||failed||limit<next||limit>n)')
# References to the existing market-only sensor remain fully typed.
s=s.replace('sense42.','sense42->sensor.').replace('sense42->sensor.use_count()','sense42.use_count()')
sub('try{int j=a.next;lane(ctx,0);o.advance(limit);lane(ctx,1);a.advance(limit);deliver(a,o,j);return 1;}catch(const std::exception&e){a.failed=o.failed=true;fprintf(stderr,"paired native: %s\\n",e.what());return 0;}', """try{
  int j=a.next;
  const bool common=o.sense42->sensor.enabled&&a.sense42->sensor.enabled;
  if(common){
   if(o.sense42->sensor.ordinal!=j-1||a.sense42->sensor.ordinal!=j-1)throw std::logic_error("paired sensing frontier");
   if(o.sense42!=a.sense42){
    if(j!=a.start_j||j!=o.start_j)throw std::logic_error("late paired sensing attachment");
    o.sense42=a.sense42;
   }
   // Both policy paths must see the same prior quote, not the observer's new quote.
   o.pair_defer_sense=a.pair_defer_sense=true;
  }
  lane(ctx,0);o.advance(limit);lane(ctx,1);a.advance(limit);
  if(common){a.sense42->receive(j,a.q[j]);o.pair_defer_sense=a.pair_defer_sense=false;}
  deliver(a,o,j);
  if(common&&limit==a.n)fprintf(stderr,"PAIRED_SENSING updates=%llu packets=%llu reuses=%llu\\n",(unsigned long long)a.sense42->updates,(unsigned long long)a.sense42->packets,(unsigned long long)a.sense42->reuses);
  return 1;
 }catch(const std::exception&e){o.pair_defer_sense=a.pair_defer_sense=false;a.failed=o.failed=true;fprintf(stderr,"paired native: %s\\n",e.what());return 0;}""")

# Reserve compact replay/report identity slots only on demand. No specialist
# publication history or context allocation is grown here. Rebind both native
# paths after stable shared input buffers move; all indexes remain absolute.
s+='''
extern "C" int hg_pair_reserve(void*p,int n,const int*f,const int8_t*side,const int*off,const float*score,const int8_t*parent,const float*frame,const uint8_t*valid){
 if(!p||!f||!side||!off||!score||!parent||!frame||!valid||n%2)return 0;
 std::lock_guard<std::mutex> lk(event_mutex);
 auto&r=*static_cast<ReplayState*>(p);
 if(!r.current_packet_only||r.finalized||r.failed||r.native_forward_schedule||n<r.N||r.cap31_mode||r.cap31_cond||r.sp43.advice||r.loss_specialist.advice||r.routes.enabled()||r.advanced.enabled()||r.range05.enabled()||r.range05full.enabled()||off[n]!=0){
  fprintf(stderr,"pair reserve guard packets=%d finalized=%d failed=%d schedule=%d new=%d old=%d modes=%d/%d sp=%d loss=%d routes=%d advanced=%d range=%d/%d off=%d\\n",r.current_packet_only,r.finalized,r.failed,r.native_forward_schedule,n,r.N,r.cap31_mode,r.cap31_cond,bool(r.sp43.advice),bool(r.loss_specialist.advice),r.routes.enabled(),r.advanced.enabled(),r.range05.enabled(),r.range05full.enabled(),off[n]);return 0;
 }
 try{
  ReplayState::Activation active(r);int old=r.N;
  r.receipt.resize(size_t(n)*COLS);for(int i=old;i<n;i++)std::fill_n(r.receipt.data()+size_t(i)*COLS+1,4,-1);
  r.dl41.by_id.resize(n,-1);r.loss_book.grow_forward(n);r.reciprocal.reserve_pair_ids(n/2);
  r.N=n;r.f=f;r.side=side;r.off7=r.off9=r.offE=off;if(r.hft_source){if(r.hold.off!=r.hft_off)throw std::logic_error("native HoldBook ownership");}else if(r.hold.enabled())throw std::logic_error("historical HoldBook not supported in dynamic paired owner");r.cap31_scores=score;r.cap31_old=parent;
  r.native_trail_valid=valid;r.native_trail_rows=n;hgtrail::entry=frame;hgtrail::entry_n=n;
  return 1;
 }catch(const std::exception&e){r.failed=true;fprintf(stderr,"paired identity reserve: %s\\n",e.what());return 0;}
}
'''
p.write_text(s)
