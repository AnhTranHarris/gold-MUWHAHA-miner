#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <stdexcept>
using I=std::int64_t;
#pragma pack(push,1)
struct Quote{I t;int b,a;};
#pragma pack(pop)
constexpr I WINDOW=120000,HORIZON=30000,MAX_GAP=2000;
// Fixed entry, gross observed executable-side profit only. No risk-adjusted utility.
struct Shadow {
 I t=0,last=0,ready=0,ordinal=0; int b=0,a=0; bool done=false,valid=true;
 int exit_price[2]{}; I exit_t[2]{},exit_ord[2]{-1,-1};
 void start(Quote q,I ord){t=last=q.t;ordinal=ord;b=q.b;a=q.a;}
 void update(Quote q,I ord){
  if(done||!valid)return;
  const I due=t+HORIZON;
  if(q.t-last>MAX_GAP){valid=(last==due&&exit_ord[0]>=0);done=true;ready=q.t;return;}
  if(q.t<=due){last=q.t;for(int d=0;d<2;++d){int px=d==0?q.b:q.a;if(exit_ord[d]<0||(d==0?px>exit_price[d]:px<exit_price[d])){exit_price[d]=px;exit_t[d]=q.t;exit_ord[d]=ord;}}}
  if(q.t>due){done=true;ready=q.t;valid=exit_ord[0]>=0;}
 }
 float optimal(int d)const{int k=d==1?0:1;return exit_ord[k]<0?float(b-a):float(d==1?exit_price[k]-a:b-exit_price[k]);}
 // Inference adapter retains the v1 reproducibility tie convention (BUY),
 // but tie() explicitly exposes that there is no unique winning direction.
 bool tie()const{return optimal(1)==optimal(-1);}
 int best(int mode=0)const{if(mode!=0)throw std::runtime_error("only maximum profit objective supported");return optimal(1)>=optimal(-1)?1:-1;}
};
struct Engine{
 std::deque<Shadow> r; Quote now{};I ordinal=-1;bool has=false;unsigned max_size=0;
 void observe(Quote q){if(q.t<=0||q.b<=0||q.a<q.b||(has&&q.t<now.t))throw std::runtime_error("invalid quote chronology");now=q;has=true;++ordinal;while(!r.empty()&&r.front().t<=q.t-WINDOW)r.pop_front();for(auto it=r.rbegin();it!=r.rend();++it){if(q.t-it->t>HORIZON+MAX_GAP&&it->done)break;it->update(q,ordinal);}}
 void add(int unused=1){if(!has||unused!=1||r.size()>=512)throw std::runtime_error("invalid anchor or capacity");Shadow v;v.start(now,ordinal);r.push_back(v);max_size=std::max(max_size,unsigned(r.size()));}
};
