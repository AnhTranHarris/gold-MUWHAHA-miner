#pragma once
#include "reciprocal_state.hpp"
// Per-quote quote extrema indexed once. Ticket state contains only causal
// issue publication, independent book targets and a received-gap witness.
// Bounds: 120s max operational evidence; only mature strictly after 30s.
struct Extreme {
 int32_t bmin=INT32_MAX,bmax=INT32_MIN,amin=INT32_MAX,amax=INT32_MIN;
 static Extreme value(Q q){return {q.b,q.b,q.a,q.a};}
};
static Extreme merge(Extreme a,Extreme b){
 return {min(a.bmin,b.bmin),max(a.bmax,b.bmax),min(a.amin,b.amin),max(a.amax,b.amax)};
}
struct QuoteRange {
 const Q* q;static constexpr size_t cap=1200,normal_benchmark=550;std::array<Extreme,2*cap> tree{};size_t front=0,next=0,peak=0,count_retired=0,time_retired=0;uint64_t gaps=0;
 explicit QuoteRange(const Q*p):q(p){}
 void insert(size_t i,Extreme x){size_t p=cap+i%cap;tree[p]=x;while(p>1){p/=2;tree[p]=merge(tree[2*p],tree[2*p+1]);}}
 void append(size_t i){if(i!=next)throw runtime_error("range clock");
  if(i&&q[i].t<q[i-1].t)throw runtime_error("nonchronological");
  if(i&&q[i].t-q[i-1].t>2000)++gaps;
  // Clear time-expired slots. Avoid writing a slot twice if the current
  // received quote will overwrite it. The cap is never resized.
  while(front<i&&q[front].t<q[i].t-TTL){if(front%cap!=i%cap)insert(front,{});++front;++time_retired;}
  while(i-front>=cap){++front;++count_retired;} // overwritten by this quote
  insert(i,Extreme::value(q[i]));++next;peak=max(peak,next-front);
 }
 Extreme local(size_t l,size_t r)const{Extreme a{};for(l+=cap,r+=cap;l<r;l/=2,r/=2){if(l&1)a=merge(a,tree[l++]);if(r&1)a=merge(a,tree[--r]);}return a;}
 Extreme range(size_t l,size_t r)const{
  if(l>=r)return {};
  if(l<front||r>next||r-l>cap)throw runtime_error("expired/unreceived range");
  size_t a=l%cap,t=r-l;return a+t<=cap?local(a,a+t):merge(local(a,cap),local(0,a+t-cap));
 }
 size_t lower(size_t f,size_t r,I t)const{return lower_bound(q+f,q+r,t,[](Q a,I b){return a.t<b;})-q;}
 size_t upper(size_t f,size_t r,I t)const{return upper_bound(q+f,q+r,t,[](I b,Q a){return b<a.t;})-q;}
};
// Keep the previously authorized parent adaptive sums and expiration; use the
// SAME matured path as Profit/Loss evidence rather than marking every ticket
// on every quote a second time.
struct SharedDirection {
 DirectionBooks state;
 void mature(I fill,I now,int grp,const double*pred,const double*peak,const double*low){
  if(!grp||fill<now-TTL)return;
  DirectionBooks::V v{};v.fill=fill;v.grp=grp;
  for(int s=0;s<2;s++){v.profit[s]=clip(peak[s]-pred[s],-4,4);v.loss[s]=low[s]<-3&&peak[s]<1.5;}
  state.publish(v,1);state.mature.push_back(v);++state.published;
 }
 void expire(I now){while(!state.mature.empty()&&state.mature.front().fill<now-TTL){state.publish(state.mature.front(),-1);state.mature.pop_front();}}
 double profit(int g,int s)const{return state.profit(g,s);}
};
struct FastVirtual {
 struct Ticket{size_t d;I issued;int grp;Pub pub;uint64_t gap;int parent_group;double pred[2];};
 QuoteRange market;deque<Ticket> pending;size_t censored=0,peak=0,capacity_censored=0;
 explicit FastVirtual(const Q*q):market(q){}
 void add(size_t d,I t,int grp,const Pub&p,int parent_group=0,double a=0,double b=0){
  if(d+1!=market.next)throw runtime_error("virtual issue frontier");
  pending.push_back({d,t,grp,p,market.gaps,parent_group,{a,b}});peak=max(peak,pending.size());
 }
 void advance(size_t i,Recip&r,SharedDirection*parent=nullptr){
  market.append(i);const Q*q=market.q;
  while(!pending.empty()){
   const auto&v=pending.front();size_t f=v.d+1;
   // A still-pending virtual label outside the hard evidence window is
   // censored, never fabricated or reconstructed from the backing tape.
   if(f<market.front){++censored;++capacity_censored;pending.pop_front();continue;}
   if(f>=i||q[i].t<=q[f].t+30000)break;
   // Gap/witness test covers initial fill and complete observed path.
   if(v.gap!=market.gaps||q[i].t-q[f].t<30001){++censored;pending.pop_front();continue;}
   size_t e15=market.upper(f+1,i,q[f].t+15000),s15=market.lower(f+1,i,q[f].t+15000);
   size_t e30=market.upper(f+1,i,q[f].t+30000),l30=market.lower(f+1,i,q[f].t+30000);
   // Original last-quote condition: current quote is strictly after the
   // first quote at/after 15s, and strictly before 30s.
   size_t l15=s15+1;
   if(l15>=l30){++censored;pending.pop_front();continue;}
   auto early=market.range(f+1,e15),late=market.range(l15,l30),all=market.range(f+1,e30);
   double ep[2]={early.bmax==INT32_MIN?-1e30:.01*(early.bmax-q[f].a)-ENTRY_COST,
                 early.amin==INT32_MAX?-1e30:.01*(q[f].b-early.amin)-ENTRY_COST};
   double lp[2]={.01*(late.bmax-q[f].a)-ENTRY_COST,.01*(q[f].b-late.amin)-ENTRY_COST};
   double el[2]={early.bmin==INT32_MAX?0.:min(0.,.01*(early.bmin-q[f].a)-ENTRY_COST),
                 early.amax==INT32_MIN?0.:min(0.,.01*(q[f].b-early.amax)-ENTRY_COST)};
   double ml[2]={min(0.,.01*(all.bmin-q[f].a)-ENTRY_COST),min(0.,.01*(q[f].b-all.amax)-ENTRY_COST)};
   EventEvidence p{v.issued,v.grp,v.pub,{}},l{v.issued,v.grp,v.pub,{}};
   for(int s=0;s<2;s++){
    p.target.ok[PBOOK][s][0]=p.target.ok[PBOOK][s][1]=true;p.target.v[PBOOK][s][0]=ep[s]>=1.5;p.target.v[PBOOK][s][1]=lp[s]>=1.5;
    l.target.ok[LBOOK][s][0]=l.target.ok[LBOOK][s][1]=true;l.target.v[LBOOK][s][0]=el[s]<-3;l.target.v[LBOOK][s][1]=ml[s]<-3&&lp[s]<1.5;
   }
   if(parent)parent->mature(q[f].t,q[i].t,v.parent_group,v.pred,lp,ml);
   r.publish(p,q[i].t,PBOOK);r.publish(l,q[i].t,LBOOK);pending.pop_front();
  }
  if(parent)parent->expire(q[i].t);
 }
};
