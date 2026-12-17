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
struct Anchor{I t;int side;};
#pragma pack(pop)
constexpr I WINDOW=120000,HORIZON=30000,MAX_GAP=2000;
struct Shadow {
 I t=0,last=0,ready=0,ordinal=0; int b=0,a=0,side=0,lb=0,hb=0,la=0,ha=0,cb=0,ca=0; bool done=false,valid=true; float path[2]{}; I peak[2]{}; int exit_price[2]{}, exit_mae[2]{}; I exit_t[2]{}, exit_ord[2]{-1,-1};
 void start(Quote q,int s,I ord){t=last=q.t;ordinal=ord;b=lb=hb=cb=q.b;a=la=ha=ca=q.a;side=s;for(int d=0;d<2;++d){path[d]=-1.5f*float(a-b);peak[d]=t;}}
 void update(Quote q,I ord){if(done||!valid)return; const I due=t+HORIZON; if(q.t-last>MAX_GAP){valid=(last==due && exit_ord[0]>=0);done=true;ready=q.t;return;} if(q.t<=due){lb=std::min(lb,q.b);hb=std::max(hb,q.b);la=std::min(la,q.a);ha=std::max(ha,q.a);cb=q.b;ca=q.a;last=q.t;for(int d=0;d<2;++d){int px=d==0?q.b:q.a; if(exit_ord[d]<0||(d==0?px>exit_price[d]:px<exit_price[d])){exit_price[d]=px;exit_t[d]=q.t;exit_ord[d]=ord;exit_mae[d]=int(mae(d==0?1:-1));}}for(int d=0;d<2;++d){int direction=d==0?1:-1;float u=mark(direction)-.5f*std::max(0.f,mae(direction));if(u>path[d]){path[d]=u;peak[d]=q.t;}}} if(q.t>due){done=true;ready=q.t;valid=exit_ord[0]>=0;}}
 float mark(int d)const{return float(d==1?cb-a:b-ca);}
 float mfe(int d)const{return float(d==1?hb-a:b-la);}
 float mae(int d)const{return float(d==1?a-lb:ha-b);}
 float optimal(int d)const{int k=d==1?0:1;return exit_ord[k]<0?float(b-a):float(d==1?exit_price[k]-a:b-exit_price[k]);}
 float utility(int d,int mode)const{if(mode==0)return optimal(d);if(mode==1)return mark(d)+.25f*mfe(d)-.5f*mae(d);if(mode==2)return path[d==1?0:1];return mfe(d)-.5f*mae(d);}
 int best(int mode)const{float x=utility(1,mode),y=utility(-1,mode);return x==y?side:(x>y?1:-1);}
};
struct Engine{
 std::deque<Shadow> r; Quote now{}; I ordinal=-1; bool has=false; unsigned max_size=0;
 void observe(Quote q){if(q.t<=0||q.b<=0||q.a<q.b||(has&&q.t<now.t))throw std::runtime_error("invalid quote chronology");now=q;has=true;++ordinal;while(!r.empty()&&r.front().t<=q.t-WINDOW)r.pop_front();for(auto it=r.rbegin();it!=r.rend();++it){if(q.t-it->t>HORIZON+MAX_GAP && it->done)break;it->update(q,ordinal);}}
 void add(int s){if(!has||(s!=1&&s!=-1)||r.size()>=512)throw std::runtime_error("invalid anchor or capacity");Shadow v;v.start(now,s,ordinal);r.push_back(v);max_size=std::max(max_size,unsigned(r.size()));}
 // 3 utility modes x 4 entry-age bands x 8 fields. No labels, no actual positions.
 std::array<float,96> snapshot()const{std::array<float,96> z{};for(int m=0;m<3;++m){float w[4]{},ss[4]{},quality[4]{},flips[4]{},conf[4]{};for(const auto&v:r){I age=now.t-v.t;if(!v.valid||age<500||age>=WINDOW)continue;int k=age<10000?0:age<30000?1:age<60000?2:3;int d=v.best(m);float u=v.utility(d,m),margin=std::abs(v.utility(1,m)-v.utility(-1,m));float c=std::min(1.f,margin/100.f)*std::min(1.f,float(age)/3000.f);int ix=m*32+k*8;z[ix]+=1;z[ix+1]+=v.done?1:0;w[k]+=c;ss[k]+=c*d;quality[k]+=c*std::clamp(u,-2000.f,2000.f);flips[k]+=c*(d!=v.side);conf[k]+=c;z[ix+6]=float(d);z[ix+7]=float(age)/1000.f;}for(int k=0;k<4;++k){int ix=m*32+k*8;if(w[k]>0){z[ix+2]=ss[k]/w[k];z[ix+3]=quality[k]/w[k];z[ix+4]=flips[k]/w[k];}if(z[ix]>0)z[ix+5]=conf[k]/z[ix];}}return z;}
};
