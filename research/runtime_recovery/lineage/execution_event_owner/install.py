"""Final isolated paired-engine overlay. Never modify protected inherited paths."""
from pathlib import Path
import sys,shutil
p=Path(sys.argv[1]);stage=Path.cwd();d=Path(__file__).resolve().parent
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def write(path,text):
    if path.is_symlink():path.unlink()
    path.write_text(text)
# Share only exact immutable anchors and quote-transition outputs; each lane's
# previous state stays untouched until its own receipt. Profit and loss are
# separate owners. A pointer is eligible only in this single received quote.
q=stage/'parent/dual/dual_ledger.hpp';s=q.read_text()
s=rep(s,'using Row=std::array<int64_t,23>;', '''struct PairVirtualDelivery {
 std::vector<const Virtual*> packets;
 int j=-1;size_t cursor=0,peak=0;uint64_t evaluated=0,reused=0,branches=0;
 void begin(int at){if(at!=j+1&&j>=0)throw std::logic_error("pair virtual frontier");j=at;packets.clear();cursor=0;}
 void publish(const Virtual&v,int64_t now){++evaluated;if(tl_rolling::retained(now,v.ms,j,v.fill)){if(!packets.empty()&&packets.back()->id>=v.id)throw std::logic_error("pair virtual identity order");packets.push_back(&v);peak=std::max(peak,packets.size());}}
 bool receive(Virtual&v,int at){
  if(at!=j)throw std::logic_error("pair virtual delivery frontier");
  while(cursor<packets.size()&&packets[cursor]->id<v.id)++cursor;
  if(cursor<packets.size()){
   const auto&x=*packets[cursor];
   if(x.id==v.id&&x.fill==v.fill&&x.ms==v.ms&&x.units==v.units&&x.bid==v.bid&&x.ask==v.ask){
    v=x;++reused;return true;
   }
  }
  ++branches;return false;
 }
};
using Row=std::array<int64_t,23>;''')
s=rep(s,'tl_rolling::Ids by_id; std::deque<size_t> pending;', '''tl_rolling::Ids by_id; std::deque<size_t> pending;
 PairVirtualDelivery* shared_transition=nullptr;bool shared_consumer=false;
 void bind_pair_transition(PairVirtualDelivery*owner,bool consumer){shared_transition=owner;shared_consumer=consumer;}
 bool take_transition(Virtual&v,int j){return shared_transition&&shared_consumer&&shared_transition->receive(v,j);}
 void publish_transition(const Virtual&v,int64_t now){if(shared_transition&&!shared_consumer)shared_transition->publish(v,now);}
''')
def ledger(s):
 s=rep(s,'auto&v=perfect[*it];if(gap)v.gap=1;', '''auto&v=perfect[*it];
   if(take_transition(v,j)){if(v.mature==j){it=pending.erase(it);continue;}++it;continue;}
   if(gap)v.gap=1;''')
 s=rep(s,'v.strict_covered=!v.gap&&v.strict_exit[0]>=0&&v.strict_exit[1]>=0;it=pending.erase(it);','v.strict_covered=!v.gap&&v.strict_exit[0]>=0&&v.strict_exit[1]>=0;publish_transition(v,t);it=pending.erase(it);')
 s=rep(s,'   ++it;\n  }\n  expire(t);','   publish_transition(v,t);++it;\n  }\n  expire(t);')
 return s
write(q,ledger(s))
q=stage/'parent/third_ledger/max_loss_ledger.hpp';s=q.read_text()
s=rep(s,'using hg41::Ledger::init;','using hg41::Ledger::init;\n using hg41::Ledger::bind_pair_transition;')
write(q,ledger(s))
# H7 forward evidence owner, preserving the legacy kernel as an offline oracle.
q=stage/'parent/c43/native_headers/holding_feedback.hpp';s=q.read_text()
s=rep(s,'struct H7Record{','#include "h7_path_owner.hpp"\nstruct H7Record{')
s=rep(s,'bool reached;};','bool reached;int id=-1;};')
s=rep(s,'std::vector<H7Pending> pa,pc;', '''std::vector<H7Pending> pa,pc;
 bool forward_delivery=false;int64_t next_due=INT64_MAX;
 std::map<int,H7ForwardPath> paths;
 uint64_t path_resets=0,path_steps=0,mature_deliveries=0,legacy_reconstructions=0,peak_paths=0;
 void sync(const Position&p,const Q*q,int j){
  if(!forward_delivery||p.hold_anchor<0)return;
  auto it=paths.find(p.i);
  if(it==paths.end()||it->second.anchor!=p.hold_anchor){
   if(p.hold_anchor!=j)throw std::logic_error("H7 newly visible anchor");
   auto&v=paths[p.i];v.init(q,p.f,p.s,j);++path_resets;peak_paths=std::max<uint64_t>(peak_paths,paths.size());
  }
 }
 bool due(int64_t t)const{return !forward_delivery||t>=next_due;}
 int witness(const Q*q,int j,const H7Pending&a,int&value){
  if(!forward_delivery){++legacy_reconstructions;return best(q,j,a,value);}
  auto it=paths.find(a.id);
  if(it==paths.end()||it->second.f!=a.f||it->second.s!=a.s||it->second.anchor!=a.anchor)throw std::logic_error("H7 forward witness absent");
  return it->second.best(q,a.net,value);
 }
''')
s=rep(s,'q[j].t,p.hold_reached};','q[j].t,p.hold_reached,p.i};')
s=rep(s,'if(!p.gap&&q[j].t-q[p.f].t<MAXAGE)pc.push_back(a);}', '''if(!p.gap&&q[j].t-q[p.f].t<MAXAGE){pc.push_back(a);next_due=std::min(next_due,q[p.f].t+MAXAGE);}else if(forward_delivery)paths.erase(p.i);}''')
s=rep(s,'pa.clear();for(size_t k=0;k<pc.size();){','pa.clear();if(due(q[j-1].t)){next_due=INT64_MAX;for(size_t k=0;k<pc.size();){')
s=rep(s,'if(q[j-1].t-q[a.f].t<MAXAGE){++k;continue;}int val=0,ac=best(q,j-1,a,val);','if(q[j-1].t-q[a.f].t<MAXAGE){next_due=std::min(next_due,q[a.f].t+MAXAGE);++k;continue;}int val=0,ac=witness(q,j-1,a,val);')
s=rep(s,'pc[k]=pc.back();pc.pop_back();}}','''if(forward_delivery){paths.erase(a.id);++mature_deliveries;}pc[k]=pc.back();pc.pop_back();}}
  if(forward_delivery)for(auto&[id,v]:paths)if(!v.invalid&&!v.complete){v.receive(q,j);++path_steps;}
 }''')
s=rep(s,'p.hold_trend=tr;}if(mark<50','p.hold_trend=tr;sync(p,q,j);}if(mark<50')
s=rep(s,'p.hold_trend=tr;p.hold_mark=mark;}return a;','p.hold_trend=tr;p.hold_mark=mark;sync(p,q,j);}return a;')
write(q,s)
dst=stage/'parent/c43/native_headers/h7_path_owner.hpp'
if dst.is_symlink():dst.unlink()
shutil.copyfile(d/'h7_path_owner.hpp',dst)
# Wire the pair; only configured native lanes activate the new path owner.
s=p.read_text()
s=rep(s,'bool current_packet_only=false;', '''bool current_packet_only=false;
 hg41::PairVirtualDelivery joint_profit,joint_loss;
 int hft_delivery_mask=3;
 uint64_t h7_callbacks=0,h7_suppressed=0,h9_callbacks=0,h9_suppressed=0;
''')
s=rep(s,'v.hold.pred=v.hft_prediction;return 1;','v.hold.pred=v.hft_prediction;v.hold.forward_delivery=true;return 1;')
s=rep(s,'if(hft_source){int v=hft_source(hft_context,9,i,p.f,p.s,j,&live);','if(hft_source){if(!(hft_delivery_mask&2)){++h9_suppressed;diag[8]++;return 0;}++h9_callbacks;int v=hft_source(hft_context,9,i,p.f,p.s,j,&live);')
s=rep(s,'if(hft_source){int v=hft_source(hft_context,7,i,p.f,p.s,j,&menu);','if(hft_source){if(!(hft_delivery_mask&1)){++h7_suppressed;}else{++h7_callbacks;int v=hft_source(hft_context,7,i,p.f,p.s,j,&menu);')
s=rep(s,'hrow=0;fixed7=menu.fixed;}}','hrow=0;fixed7=menu.fixed;}}}')
s=rep(s,'auto h7id=[&](const H7Pending&a){auto it=std::lower_bound(f,f+N,a.f);if(it==f+N||*it!=a.f||it-f+a.s>=N||side[it-f+a.s]!=a.s)throw std::logic_error("H7 identity");return int(it-f)+a.s;};','auto h7id=[&](const H7Pending&a){if(a.id<0||a.id>=N||f[a.id]!=a.f||side[a.id]!=a.s)throw std::logic_error("H7 direct identity");return a.id;};')
s=rep(s,'for(auto&a:hold.pc)if(q[j-1].t-q[a.f].t>=MAXAGE){int val=0,ac=HoldBook::best(q,j-1,a,val);','if(hold.due(q[j-1].t))for(auto&a:hold.pc)if(q[j-1].t-q[a.f].t>=MAXAGE){int val=0,ac=hold.witness(q,j-1,a,val);')
s=rep(s,'extern "C" int hg_native_pair_step(void*obs,void*act,int limit,void(*lane)(void*,int),void*ctx){','extern "C" int hg_native_pair_step_deliver(void*obs,void*act,int limit,void(*lane)(void*,int),void*ctx,int omask,int amask){')
s=rep(s,'int j=a.next;\n  const bool common=', '''int j=a.next;
  if((omask|amask)&~3)throw std::logic_error("HFT readiness flags");
  o.hft_delivery_mask=omask;a.hft_delivery_mask=amask;
  a.joint_profit.begin(j);a.joint_loss.begin(j);
  o.dl41.bind_pair_transition(&a.joint_profit,false);a.dl41.bind_pair_transition(&a.joint_profit,true);
  o.loss_book.bind_pair_transition(&a.joint_loss,false);a.loss_book.bind_pair_transition(&a.joint_loss,true);
  const bool common=''')
s=rep(s,'extern "C" int hg_event_pair_advance(void* obs,void* act,int limit,int sparse){','''extern "C" int hg_native_pair_step(void*obs,void*act,int limit,void(*lane)(void*,int),void*ctx){return hg_native_pair_step_deliver(obs,act,limit,lane,ctx,3,3);}
extern "C" int64_t hg_pair_delivery_stat(void*p,int k){
 if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);
 switch(k){
 case 0:return r.joint_profit.evaluated;case 1:return r.joint_profit.reused;case 2:return r.joint_profit.branches;
 case 3:return r.joint_loss.evaluated;case 4:return r.joint_loss.reused;case 5:return r.joint_loss.branches;
 case 6:return r.joint_profit.peak+r.joint_loss.peak;case 7:return r.h7_callbacks;case 8:return r.h7_suppressed;
 case 9:return r.h9_callbacks;case 10:return r.h9_suppressed;case 11:return r.hold.paths.size();
 case 12:return r.hold.peak_paths;case 13:return r.hold.path_resets;case 14:return r.hold.path_steps;
 case 15:return r.hold.mature_deliveries;case 16:return r.hold.legacy_reconstructions;
 default:return -1;}
}
extern "C" int hg_event_pair_advance(void* obs,void* act,int limit,int sparse){''')
p.write_text(s)
# Split research report transport from the two execution lanes. No inference
# reads retired orders. The archival ABI remains available on non-native lanes.
s=p.read_text()
dst=stage/'order_receipt.hpp'
if dst.is_symlink():dst.unlink()
shutil.copyfile(d/'order_receipt.hpp',dst)
s=rep(s,'struct ReplayState {','#include "order_receipt.hpp"\nstruct ReplayState {\n OrderReceiptOwner order_receipts;')
s=rep(s,'r.current_packet_only=true;return 1;','r.current_packet_only=true;r.order_receipts.init();std::vector<int64_t>().swap(r.receipt);return 1;')
s=rep(s,'auto row=[&](int i){return out+int64_t(i)*COLS;};\n auto rt_eq=', 'auto row=[&](int i){return order_receipts.enabled()?order_receipts.row(i):out+int64_t(i)*COLS;};\n if(order_receipts.enabled()&&(r08_financial_receive||hgbranch::mode||hgchain::model_mode||native_forward_schedule))throw std::logic_error("dense order research requires reference lane");\n auto rt_eq=')
s=rep(s,'\n }\n next=limit;','''
  if(order_receipts.enabled()){int stop=cursor;for(const auto&p:open)stop=std::min(stop,p.i);order_receipts.seal(stop);}
 }
 next=limit;''')
s=rep(s,'auto row=[&](int i){return out+int64_t(i)*COLS;};\n  for(auto&p:open)', 'auto row=[&](int i){return order_receipts.enabled()?order_receipts.row(i):out+int64_t(i)*COLS;};\n  for(auto&p:open)')
s=rep(s,'rt.finish_state();finalized=true;', 'rt.finish_state();if(order_receipts.enabled())order_receipts.seal(cursor);finalized=true;')
s=rep(s,'static_cast<ReplayState*>(p)->expose(s,o,d);return 1;', 'auto&r=*static_cast<ReplayState*>(p);if(r.order_receipts.enabled())return 0;r.expose(s,o,d);return 1;')
s=rep(s,'r.receipt.resize(size_t(n)*COLS);for(int i=old;i<n;i++)std::fill_n(r.receipt.data()+size_t(i)*COLS+1,4,-1);','if(!r.order_receipts.enabled()){r.receipt.resize(size_t(n)*COLS);for(int i=old;i<n;i++)std::fill_n(r.receipt.data()+size_t(i)*COLS+1,4,-1);}')
s=rep(s,'case 15:return r.hold.mature_deliveries;case 16:return r.hold.legacy_reconstructions;', '''case 15:return r.hold.mature_deliveries;case 16:return r.hold.legacy_reconstructions;
 case 17:return r.order_receipts.active.size();case 18:return r.order_receipts.peak;case 19:return r.order_receipts.first;''')
s+='''
extern "C" int hg_pair_final_state(void*p,State*s,int64_t*d){
 if(!p||!s||!d)return 0;auto&r=*static_cast<ReplayState*>(p);if(!r.finalized||r.failed||!r.order_receipts.enabled())return 0;
 *s=r.st;std::copy(r.diagnostics.begin(),r.diagnostics.end(),d);return 1;
}
extern "C" int hg_pair_export_orders(void*p,FILE*f,int count){
 if(!p||!f)return 0;auto&r=*static_cast<ReplayState*>(p);
 return r.finalized&&!r.failed&&r.order_receipts.enabled()&&r.order_receipts.export_to(f,count);
}
'''
p.write_text(s)
# One immutable current-view owner. Equality is proven from identical prior
# lifecycle streams, not inferred from price, side, or a matching score.
s=p.read_text()
s=rep(s,'OrderReceiptOwner order_receipts;', '''OrderReceiptOwner order_receipts;
 struct CanonicalBookView{int j=-2;int64_t t=-1;hg41::View dual{},loss{};uint64_t built=0,reused=0;};
 CanonicalBookView book_view;CanonicalBookView*equivalent_view=nullptr;
 bool book_equivalent=true;
 uint64_t book_splits=0,book_rejoins=0;
 std::array<NativeLifecycleEvent,12> pair_events{};size_t pair_event_n=0;
 const CanonicalBookView&view_for(int j,int64_t t){
  auto&v=equivalent_view?*equivalent_view:book_view;
  if(v.j==j&&v.t==t){++v.reused;return v;}
  if(dl41.last<0){if(j!=0)throw std::logic_error("book bootstrap frontier");v.dual={};v.loss={};}
  else{if(dl41.last!=j||loss_book.last!=j)throw std::logic_error("book view frontier");v.dual=dl41.view(j,t);v.loss=loss_book.view(j,t);}
  v.j=j;v.t=t;++v.built;return v;
 }
''')
# NativeLifecycleEvent already declared before ReplayState by upstream install.
s=rep(s,'const NativeLifecycleEvent e{ id,fill,fill-1,now,q[now].t,side,units,cash,kind };','''const NativeLifecycleEvent e{ id,fill,fill-1,now,q[now].t,side,units,cash,kind };
  if(order_receipts.enabled()){if(pair_event_n==pair_events.size())throw std::logic_error("pair lifecycle event overflow");pair_events[pair_event_n++]=e;}''')
s=rep(s,'''if(dl41.enabled&&dl41.last>=0){auto v=dl41.view(j-1,dt);std::copy(v.begin(),v.end(),dl41_views.begin()+packet_slot(k)*v.size());}
     if(loss_book.enabled&&loss_book.last>=0){auto v=loss_book.view(j-1,dt);std::copy(v.begin(),v.end(),loss_views.begin()+packet_slot(k)*v.size());}''','''if(order_receipts.enabled()){
     const auto&v=view_for(j-1,dt);std::copy(v.dual.begin(),v.dual.end(),dl41_views.begin());std::copy(v.loss.begin(),v.loss.end(),loss_views.begin());
     }else{
     if(dl41.enabled&&dl41.last>=0){auto v=dl41.view(j-1,dt);std::copy(v.begin(),v.end(),dl41_views.begin()+packet_slot(k)*v.size());}
     if(loss_book.enabled&&loss_book.last>=0){auto v=loss_book.view(j-1,dt);std::copy(v.begin(),v.end(),loss_views.begin()+packet_slot(k)*v.size());}
     }''')
s=rep(s,'if(r.dl41.last<0){std::fill_n(dual,hg41::View{}.size(),0);std::fill_n(loss,hg41::View{}.size(),0);return j==0;}','''if(r.order_receipts.enabled()){const auto&v=r.view_for(j,t);std::copy(v.dual.begin(),v.dual.end(),dual);std::copy(v.loss.begin(),v.loss.end(),loss);return 1;}
 if(r.dl41.last<0){std::fill_n(dual,hg41::View{}.size(),0);std::fill_n(loss,hg41::View{}.size(),0);return j==0;}''')
s=rep(s,'o.hft_delivery_mask=omask;a.hft_delivery_mask=amask;','''o.hft_delivery_mask=omask;a.hft_delivery_mask=amask;
  if(!a.order_receipts.enabled()||!o.order_receipts.enabled()||!a.native_lifecycle_sink||!o.native_lifecycle_sink)throw std::logic_error("pair view ownership requires complete lifecycle delivery");
  a.pair_event_n=o.pair_event_n=0;
  // Rejoin only when no unequal evidence can survive: both books and real
  // open positions are empty. Historical receipts cannot enter a view.
  if(!a.book_equivalent&&a.dl41.resident()==0&&o.dl41.resident()==0&&a.loss_book.resident()==0&&o.loss_book.resident()==0&&a.open.empty()&&o.open.empty()){a.book_equivalent=true;++a.book_rejoins;}
  o.equivalent_view=a.book_equivalent?&a.book_view:nullptr;''')
s=rep(s,'lane(ctx,0);o.advance(limit);lane(ctx,1);a.advance(limit);\n  if(common)', '''lane(ctx,0);o.advance(limit);lane(ctx,1);a.advance(limit);
  if(a.book_equivalent&&(a.pair_event_n!=o.pair_event_n||std::memcmp(a.pair_events.data(),o.pair_events.data(),a.pair_event_n*sizeof(NativeLifecycleEvent)))){a.book_equivalent=false;++a.book_splits;}
  o.equivalent_view=nullptr;
  if(common)''')
s=rep(s,'case 19:return r.order_receipts.first;','''case 19:return r.order_receipts.first;
 case 20:return r.book_view.built;case 21:return r.book_view.reused;case 22:return r.book_splits;case 23:return r.book_rejoins;''')
p.write_text(s)
