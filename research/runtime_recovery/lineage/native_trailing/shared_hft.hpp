#include "../operational_retirement/receipt_sink.hpp"
#pragma once
#include "../native_lifecycle/hft_forecasts.hpp"
struct UniqueHft {
 shared_ptr<HftMarket> market_ptr;shared_ptr<const HftBank> bank_ptr;HftMarket&market;const HftBank&bank;bool owns_clock;UniqueHft* primary;shared_ptr<hftgeom::Path> path=make_shared<hftgeom::Path>();const Q*q;float frame[96]{};int fill=-1,side=-1,ord=-1;bool eligible=false,ready7=false;
 struct Memo{int id=-1,j=-1,type=0;HftMenu value{};float features[90]{};};Memo memo7,memo9;HftMenu cache9{};bool ready9=false;size_t h7=0,h9=0,h9requests=0,h7menus=0,h9menus=0,path_evals=0,path_reuse=0,geometry7_reuse=0,geometry9_reuse=0;op_sink::ReceiptSink out;
 UniqueHft(const Q*t,const string&model,const string&stem,UniqueHft* upstream=nullptr,int expected=0):market_ptr(upstream?upstream->market_ptr:make_shared<HftMarket>(t)),bank_ptr(upstream?upstream->bank_ptr:make_shared<HftBank>(model)),market(*market_ptr),bank(*bank_ptr),owns_clock(!upstream),primary(upstream),q(t),out(stem+".hft",ios::binary){if(expected>0?bank.month!=expected:(bank.month!=9||q[0].t<1788220800000LL))throw runtime_error("HFT model cutoff");}
 static int bucket(int age){return age<4000?age/250:16+(age-4000)/500;}
 void advance(int i,int f,int s,int id){
  if(owns_clock)market.advance(i);else if(market.j!=i)throw runtime_error("shared market clock");eligible=ready9=ready7=false;
  if(f<0||i<=f||market.gap>f||q[i].t-q[f].t>=28000)return;
  // A path is determined only by the common received quotes and exact
  // position identity. The corrective lane retains its own authority and
  // may continue the shared path after the actual lane settles.
  if(primary&&primary->eligible&&primary->fill==f&&primary->side==s&&primary->ord==id){
   path=primary->path;fill=f;side=s;ord=id;copy_n(primary->frame,96,frame);++path_reuse;
  }else{
   if(f!=fill){if(!path.unique())path=make_shared<hftgeom::Path>();path->init(q,f,s);fill=f;side=s;ord=id;}
   if(s!=side||id!=ord||path->last!=i-1)throw runtime_error("HFT position identity");
   path->step(i,frame);++path_evals;
  }eligible=true;
  int mark=hftgeom::cash(q,f,i,s),prev=hftgeom::cash(q,f,i-1,s),age=q[i].t-q[f].t;
  const int prevAge=q[i-1].t-q[f].t;
  bool anchor=i==f+1||bucket(age)!=bucket(prevAge);for(int a:{0,100,200,300,500})anchor|=mark>=a&&prev<a;
  ready7=anchor&&age<26250&&mark>=49;
  bool cross=false;for(int a:{200,215,300,315})cross|=mark>=a&&prev<a;
  // Original observed tier forecast independent of whether the hold contract
  // delegates execution authority on this quote. Reused on genuine delegation.
  if(cross&&age<26500&&mark>=100&&mark<500){
   float x[90];cache9={};auto&m=primary?primary->memo9:memo9;if(m.id==id&&m.j==i){cache9=m.value;copy_n(m.features,90,x);++geometry9_reuse;}else{market.nine(f,s,*path,x);bank.nine(x,s,cache9);m={id,i,9,cache9,{}};copy_n(x,90,m.features);}ready9=true;++h9;for(auto k:cache9.mask9)h9menus+=k;record(9,id,i,x,90,nullptr,0,cache9);}

 }
 void record(int type,int id,int j,const float*x,int nx,const float*g,int ng,const HftMenu&m){
  int32_t h[]={type,id,fill,side,j,nx,ng};out.write((char*)h,sizeof h);out.write((const char*)x,nx*4);out.write((const char*)g,ng*4);
  // Canonical fixed-width receipt. No native layout padding in disk contract.
  out.write((const char*)&m.count,4);out.write((const char*)&m.trend,4);out.write((const char*)m.fixed,4);out.write((const char*)m.action,70);out.write((const char*)m.pred,210*4);out.write((const char*)m.score9,13*4);out.write((const char*)m.pred9,13*4);out.write((const char*)m.mask9,13);
  if(!out)throw runtime_error("HFT receipt");
 }
 int delivery_mask()const{return (ready7?1:0)|(ready9?2:0);}
 static int select(void*ctx,int type,int id,int f,int s,int j,HftMenu*m){
  auto&v=*static_cast<UniqueHft*>(ctx);try{
   if(!v.eligible)return 0;if(v.fill!=f||v.side!=s||v.ord!=id||v.market.j!=j)throw runtime_error("HFT active identity");
   auto q=v.q;int mark=hftgeom::cash(q,f,j,s),prev=hftgeom::cash(q,f,j-1,s),age=q[j].t-q[f].t,prevAge=q[j-1].t-q[f].t;
   if(type==7){bool anchor=j==f+1||bucket(age)!=bucket(prevAge);for(int a:{0,100,200,300,500})anchor|=mark>=a&&prev<a;if(!anchor||age>=26250||mark<49)return 0;
    float g[20];auto&memo=v.primary?v.primary->memo7:v.memo7;if(memo.id==id&&memo.j==j){*m=memo.value;copy_n(memo.features,20,g);++v.geometry7_reuse;}else{v.market.seven(s,g);v.bank.seven(v.frame,g,s,age,*m);memo={id,j,7,*m,{}};copy_n(g,20,memo.features);}++v.h7;v.h7menus+=m->count;v.record(7,id,j,v.frame,96,g,20,*m);return 1;
   }
   if(type==9){if(!v.ready9)return 0;*m=v.cache9;++v.h9requests;return 1;
   }return -1;
  }catch(const exception&e){cerr<<e.what()<<"\n";return -1;}}
};
