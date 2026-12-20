#pragma once
#include "hft_forecasts.hpp"
struct LiveHft {
 HftMarket market;HftBank bank;hftgeom::Path path;const Q*q;float frame[96]{};int fill=-1,side=-1,ord=-1;bool eligible=false;
 HftMenu cache9{};bool ready9=false;size_t h7=0,h9=0,h9requests=0,h7menus=0,h9menus=0;ofstream out;
 LiveHft(const Q*t,const string&model,const string&stem):market(t),bank(model),q(t),out(stem+".hft",ios::binary){if(bank.month!=9||q[0].t<1788220800000LL)throw runtime_error("HFT model cutoff");}
 static int bucket(int age){return age<4000?age/250:16+(age-4000)/500;}
 void advance(int i,int f,int s,int id){
  market.advance(i);eligible=ready9=false;
  if(f<0||i<=f||market.gap>f||q[i].t-q[f].t>=28000)return;
  if(f!=fill){path.init(q,f,s);fill=f;side=s;ord=id;}
  if(s!=side||id!=ord)throw runtime_error("HFT position identity");
  path.step(i,frame);eligible=true;
  int mark=hftgeom::cash(q,f,i,s),prev=hftgeom::cash(q,f,i-1,s),age=q[i].t-q[f].t;
  bool cross=false;for(int a:{200,215,300,315})cross|=mark>=a&&prev<a;
  // Original observed tier forecast independent of whether the hold contract
  // delegates execution authority on this quote. Reused on genuine delegation.
  if(cross&&age<26500&&mark>=100&&mark<500){
   float x[90];market.nine(f,s,path,x);cache9={};bank.nine(x,s,cache9);ready9=true;++h9;for(auto k:cache9.mask9)h9menus+=k;record(9,id,i,x,90,nullptr,0,cache9);}

 }
 void record(int type,int id,int j,const float*x,int nx,const float*g,int ng,const HftMenu&m){
  int32_t h[]={type,id,fill,side,j,nx,ng};out.write((char*)h,sizeof h);out.write((const char*)x,nx*4);out.write((const char*)g,ng*4);
  // Canonical fixed-width receipt. No native layout padding in disk contract.
  out.write((const char*)&m.count,4);out.write((const char*)&m.trend,4);out.write((const char*)m.fixed,4);out.write((const char*)m.action,70);out.write((const char*)m.pred,210*4);out.write((const char*)m.score9,13*4);out.write((const char*)m.pred9,13*4);out.write((const char*)m.mask9,13);
  if(!out)throw runtime_error("HFT receipt");
 }
 static int select(void*ctx,int type,int id,int f,int s,int j,HftMenu*m){
  auto&v=*static_cast<LiveHft*>(ctx);try{
   if(!v.eligible)return 0;if(v.fill!=f||v.side!=s||v.ord!=id||v.market.j!=j)throw runtime_error("HFT active identity");
   auto q=v.q;int mark=hftgeom::cash(q,f,j,s),prev=hftgeom::cash(q,f,j-1,s),age=q[j].t-q[f].t,prevAge=q[j-1].t-q[f].t;
   if(type==7){bool anchor=j==f+1||bucket(age)!=bucket(prevAge);for(int a:{0,100,200,300,500})anchor|=mark>=a&&prev<a;if(!anchor||age>=26250||mark<49)return 0;
    float g[20];v.market.seven(s,g);v.bank.seven(v.frame,g,s,age,*m);++v.h7;v.h7menus+=m->count;v.record(7,id,j,v.frame,96,g,20,*m);return 1;
   }
   if(type==9){if(!v.ready9)return 0;*m=v.cache9;++v.h9requests;return 1;
   }return -1;
  }catch(const exception&e){cerr<<e.what()<<"\n";return -1;}}
};
