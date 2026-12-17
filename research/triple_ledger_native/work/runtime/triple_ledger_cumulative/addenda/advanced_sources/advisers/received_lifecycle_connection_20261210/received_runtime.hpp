#pragma once
namespace hgreceived {
using Q=::Q;
using Callback=int(*)(const Q*,int,int,int,int,int); // q, received_count, trade index, fill, side, original tier mask
constexpr int cut=26500;
#include "original_anchor.inc"
// original_anchor.inc declares tiers, endpath, cash, and anchors from the pinned source.
struct Pending{int trade,fill;};
using Event=std::array<int64_t,5>; // trade, fill, side, observed ordinal, mask (bit4=first observed quote)
class Observer {
 Callback cb=nullptr;std::vector<Pending> live;std::vector<Event> events;size_t cursor=0;int64_t last=-1;
public:
 bool enabled()const{return cb!=nullptr;}
 void bind(Callback fn){if(cb||!fn)throw std::invalid_argument("lifecycle bind");cb=fn;}
 int size()const{return events.size();}
 bool read(int i,int64_t cutoff,int64_t*out)const{if(i<0||size_t(i)>=events.size()||cutoff>last||events[i][3]>cutoff)return false;std::copy(events[i].begin(),events[i].end(),out);return true;}
 void receive(const Q*q,int j,const hg41::Ledger&book){
  if(!cb)return;
  if(last>=0&&j!=last+1)throw std::logic_error("lifecycle chronology");
  while(cursor<book.actual.size()){auto&a=book.actual[cursor];if(a.fill!=j)throw std::logic_error("lifecycle missed fill");live.push_back({int(cursor++),int(a.fill)});}
  for(size_t k=0;k<live.size();){const auto v=live[k];int f=v.fill;
   if(j>f&&(q[j].t-q[j-1].t>2000||q[j].t-q[f].t>=cut)){live[k]=live.back();live.pop_back();continue;}
   if(j>f)for(int8_t s=0;s<2;++s){int a[4]={-1,-1,-1,-1};anchors(q,j+1,&f,&s,1,nullptr,a);int m=j==f+1?16:0;for(int x=0;x<4;x++)if(a[x]==j)m|=1<<x;
    if(m){if(cb(q,j+1,v.trade,f,s,m)!=1)throw std::runtime_error("original HFT lifecycle callback failed");events.push_back({v.trade,f,s,j,m});}}
   ++k;
  }
  last=j;
 }
};
}
