#pragma once
// A received-only range index: one quote update serves every independent
// active BUY/SELL contract. Ring eviction affects speed only; exact fallback
// reads the already-received prefix, never a future quote.
namespace tl54 {
struct Ext {int bl=INT_MAX,bh=INT_MIN,al=INT_MAX,ah=INT_MIN;};
inline Ext merge(Ext a,Ext b){return {std::min(a.bl,b.bl),std::max(a.bh,b.bh),std::min(a.al,b.al),std::max(a.ah,b.ah)};}
inline Ext point(const Q&x){return {x.b,x.b,x.a,x.a};}
struct Range {
 static constexpr int N=4096;
 std::vector<Ext> t;
 int first=0,last=-1;
 uint64_t updates=0,indexed=0,fallback=0;
 void add(const Q*q,int j){
  if(t.empty())t.resize(2*N);
  if(j!=last+1){std::fill(t.begin(),t.end(),Ext{});first=j;}
  first=std::max(first,j-N+1);last=j;
  int i=N+(j&(N-1));t[i]=point(q[j]);for(i/=2;i;i/=2)t[i]=merge(t[2*i],t[2*i+1]);++updates;
 }
 Ext part(int l,int r)const {Ext x;for(l+=N,r+=N+1;l<r;l/=2,r/=2){if(l&1)x=merge(x,t[l++]);if(r&1)x=merge(x,t[--r]);}return x;}
 Ext query(const Q*q,int l,int r){
  if(l<0||r<l)throw std::logic_error("invalid received range");
  if(!t.empty()&&l>=first&&r<=last){++indexed;int a=l&(N-1),b=r&(N-1);return a<=b?part(a,b):merge(part(a,N-1),part(0,b));}
  ++fallback;Ext x;for(int i=l;i<=r;i++)x=merge(x,point(q[i]));return x;
 }
};
struct Frontier {
 static constexpr int64_t INVALID=INT64_MIN, NEVER=INT64_MAX;
 int64_t atlas=INVALID,surface=INVALID,contract=INVALID,sequence=INVALID;
 int up=INT_MAX,down=INT_MIN;bool triggered=false;
};
inline void marks(Range&idx,const Q*q,int fill,int side,int base,int event,int j,int&lo,int&hi){
 int first=std::max(base,event);if(first>j)return;
 auto x=idx.query(q,first,j);
 int l=side?q[fill].b-x.ah-2:x.bl-q[fill].a-2;
 int h=side?q[fill].b-x.al-2:x.bh-q[fill].a-2;
 lo=std::min(lo,l);hi=std::max(hi,h);
}
// Branches with equal clock origin and condition and greater count can never
// add a future event absent from the lower-count branch. Drop saturated
// clocks, then retain just the minimum count per equivalence class.
template<class Clock> bool branches(std::vector<Clock>&b,const Q*q,int j,int64_t age,int band,int st,int natural_count,bool exceptional){
 bool event=false;const int64_t now=q[j].t;
 size_t out=0;int merged_count=64;
 for(auto c:b){
  if(c.count>=64)continue;
  bool fires=age>=250&&(now-q[c.lastj].t>=1500||(now-q[c.lastj].t>=500&&(band!=c.lastband||st!=c.laststate)));
  if(fires){event=true;merged_count=std::min(merged_count,c.count+1);}
  else if(out==0||b[out-1].lastj!=c.lastj||b[out-1].lastband!=c.lastband||b[out-1].laststate!=c.laststate){b[out++]=c;}
  else b[out-1].count=std::min(b[out-1].count,c.count);
 }
 if(exceptional&&natural_count<64)merged_count=std::min(merged_count,natural_count+1);
 b.resize(out);
 if(merged_count<64)b.push_back({j,band,st,merged_count});
 // Initial/restored legacy ordering is lexicographic; all unchanged clocks
 // retain that ordering, and the sole newly advanced origin j follows them.
 return event;
}
struct Counts {uint64_t surface_steps=0,atlas_steps=0,contract_steps=0,sequence_steps=0,surface_skips=0,atlas_skips=0,contract_skips=0,sequence_skips=0,clock_before=0,clock_after=0;};
}
