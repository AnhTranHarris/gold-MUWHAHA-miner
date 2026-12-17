// Additive adverse counterpart to the original LN33 Engine. No order authority.
#include "original_ln_later/LN33/engine.hpp"
#include <fstream>
#include <iostream>
struct Adverse {
 Shadow v; int worst[2]{}, ma[2]{}; I ord[2]{-1,-1}, et[2]{}; float risk[2]{};
 void start(Quote q,int s,I i){v.start(q,s,i);risk[0]=risk[1]=1.5f*(q.a-q.b);}
 void update(Quote q,I i){bool active=!v.done&&v.valid&&q.t-v.last<=MAX_GAP&&q.t<=v.t+HORIZON;v.update(q,i);if(!active)return;
  for(int d=0;d<2;++d){int px=d?q.a:q.b,dir=d?-1:1;if(ord[d]<0||(d?px>worst[d]:px<worst[d])){worst[d]=px;ord[d]=i;et[d]=q.t;ma[d]=int(v.mae(dir));}risk[d]=std::max(risk[d],-v.mark(dir)+.5f*std::max(0.f,v.mae(dir)));}}
 float signed_worst(int d)const{return ord[d]<0?float(v.b-v.a):float(d?v.b-worst[d]:worst[d]-v.a);}
 float objective(int d,int mode)const{int dir=d?-1:1;if(mode==0)return -signed_worst(d);if(mode==1)return -v.mark(dir)+.5f*v.mae(dir)-.25f*v.mfe(dir);return risk[d];}
 int best(int mode)const{float a=objective(0,mode),b=objective(1,mode);return a==b?v.side:a>b?1:-1;}
};
struct AdverseEngine{
 std::deque<Adverse> r; Quote now{}; I i=-1;bool has=false;
 void observe(Quote q){if(q.t<=0||q.b<=0||q.a<q.b||(has&&q.t<now.t))throw std::runtime_error("chronology");now=q;has=true;++i;while(!r.empty()&&r.front().v.t<=q.t-WINDOW)r.pop_front();for(auto &a:r)a.update(q,i);}
 void add(int s){if(!has||(s!=1&&s!=-1)||r.size()>=512)throw std::runtime_error("anchor");Adverse a;a.start(now,s,i);r.push_back(a);}
 std::array<float,96> snapshot()const{std::array<float,96>z{};for(int m=0;m<3;++m){float w[4]{},ss[4]{},quality[4]{},flips[4]{},conf[4]{};for(auto &a:r){const auto&v=a.v;I age=now.t-v.t;if(!v.valid||age<500||age>=WINDOW)continue;int k=age<10000?0:age<30000?1:age<60000?2:3;int d=a.best(m);float u=a.objective(d==-1,m),margin=std::abs(a.objective(0,m)-a.objective(1,m));float c=std::min(1.f,margin/100.f)*std::min(1.f,float(age)/3000.f);int ix=m*32+k*8;z[ix]++;z[ix+1]+=v.done?1:0;w[k]+=c;ss[k]+=c*d;quality[k]+=c*std::clamp(u,-2000.f,2000.f);flips[k]+=c*(d!=v.side);conf[k]+=c;z[ix+6]=float(d);z[ix+7]=float(age)/1000.f;}for(int k=0;k<4;++k){int ix=m*32+k*8;if(w[k]>0){z[ix+2]=ss[k]/w[k];z[ix+3]=quality[k]/w[k];z[ix+4]=flips[k]/w[k];}if(z[ix]>0)z[ix+5]=conf[k]/z[ix];}}return z;}
};
int main(int argc,char**argv){try{if(argc!=5)return 2;std::ifstream qs(argv[1],std::ios::binary),as(argv[2],std::ios::binary),ts(argv[3],std::ios::binary);std::ofstream log(argv[4]);if(!qs||!as||!ts||!log)return 3;log<<"entry,ordinal,ready,valid,worst_buy,worst_sell,exit_buy_ord,exit_sell_ord,exit_buy_ms,exit_sell_ms,mae_buy,mae_sell\n";AdverseEngine e;Quote q;Anchor a;I t,last=-1,logged=-1;bool qa=bool(qs.read((char*)&q,sizeof(q))),aa=bool(as.read((char*)&a,sizeof(a)));auto write=[&](){for(auto&x:e.r){auto&v=x.v;if(v.ordinal<=logged)continue;if(!v.done)break;log<<v.t<<','<<v.ordinal<<','<<v.ready<<','<<v.valid<<','<<x.signed_worst(0)<<','<<x.signed_worst(1)<<','<<x.ord[0]<<','<<x.ord[1]<<','<<x.et[0]<<','<<x.et[1]<<','<<x.ma[0]<<','<<x.ma[1]<<'\n';logged=v.ordinal;}};auto ingest=[&](){if(aa&&a.t<q.t)throw std::runtime_error("missing anchor");write();e.observe(q);while(aa&&a.t==q.t){e.add(a.side);aa=bool(as.read((char*)&a,sizeof(a)));}qa=bool(qs.read((char*)&q,sizeof(q)));write();};while(ts.read((char*)&t,sizeof(t))){if(t<=last)throw std::runtime_error("query order");while(qa&&q.t<=t)ingest();if(!e.has||e.now.t!=t)throw std::runtime_error("missing query");auto z=e.snapshot();std::cout.write((const char*)z.data(),sizeof(z));last=t;}while(qa&&(aa||(!e.r.empty()&&!e.r.back().v.done)))ingest();if(aa)throw std::runtime_error("unprocessed anchor");for(auto&x:e.r)if(!x.v.done){x.v.valid=false;x.v.done=true;x.v.ready=0;}write();return std::cout?0:4;}catch(const std::exception&e){std::cerr<<e.what();return 5;}}
