#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <vector>
#include <stdexcept>
using I=int64_t; struct Q{I t;int32_t b,a;};
constexpr std::array<I,10> H{250,500,1000,2000,5000,15000,30000,60000,300000,3600000};
constexpr int F=12+10*10+5*10+8;
struct Bar{I key=-1;double o=0,h=0,l=0,c=0,po=0,ph=0,pl=0,pc=0,atr=1,ema=0;int n=0;void put(I t,I step,double p){I k=t/step;if(key<0){key=k;o=h=l=c=po=ph=pl=pc=ema=p;return;}if(k!=key){double tr=std::max({h-l,std::abs(h-pc),std::abs(l-pc)});atr=n?.9*atr+.1*tr:std::max(1.,tr);ema=.9*ema+.1*c;po=o;ph=h;pl=l;pc=c;key=k;o=h=l=p;n++;}h=std::max(h,p);l=std::min(l,p);c=p;}};
int main(int argc,char**argv){if(argc!=3)return 2;std::ifstream in(argv[1],std::ios::binary|std::ios::ate);size_t sz=in.tellg();if(sz%sizeof(Q)||!in)return 3;in.seekg(0);std::vector<Q>q(sz/16);in.read((char*)q.data(),sz);if(!in||q.empty())return 4;FILE*ids=fopen(argv[2],"rb");if(!ids)return 5;uint32_t want=0;bool has=fread(&want,4,1,ids)==1;std::array<size_t,10> j{};std::array<Bar,5>bars{};std::array<I,5>step{5000,30000,300000,900000,3600000};std::array<double,10> sm{},sv{},sn{},chg{},up{},dn{},bc{},ac{},zs{};size_t start=0,n=0;setvbuf(stdout,nullptr,_IOFBF,1<<20);
for(size_t i=0;i<q.size()&&has;i++){auto z=q[i];if(i&&z.t<q[i-1].t)return 6;bool reset=!i||z.t-q[i-1].t>3600000;if(reset){start=i;j.fill(i);sm={};sv={};sn={};chg={};up={};dn={};bc={};ac={};zs={};bars={};}double mid=(double(z.b)+z.a)*.5,sp=z.a-z.b;auto old=q[i>start?i-1:i];double db=z.b-old.b,da=z.a-old.a,ds=(z.a-z.b)-(old.a-old.b);double dt=z.t-old.t;
for(size_t k=0;k<H.size();k++){sm[k]+=sp;sv[k]+=sp*sp;sn[k]++;chg[k]+=std::abs(ds);up[k]+=db>0;dn[k]+=da<0;bc[k]+=std::abs(db);ac[k]+=std::abs(da);zs[k]+=ds<0;while(j[k]<i&&q[j[k]].t<z.t-H[k]){size_t a=j[k]++;auto u=q[a],v=q[a>start?a-1:a];double s=u.a-u.b,d=(u.a-u.b)-(v.a-v.b);sm[k]-=s;sv[k]-=s*s;sn[k]--;chg[k]-=std::abs(d);up[k]-=u.b>v.b;dn[k]-=u.a<v.a;bc[k]-=std::abs(u.b-v.b);ac[k]-=std::abs(u.a-v.a);zs[k]-=d<0;}}
for(size_t k=0;k<bars.size();k++){bars[k].put(z.t,step[k],mid);}
if(i!=want){continue;}float x[F];int f=0;auto add=[&](double v){x[f++]=float(std::clamp(v,-1e6,1e6));};add(std::log1p(sp));add(std::log1p(dt));add(db/(1+sp));add(da/(1+sp));add(ds/(1+sp));add((db-da)/(1+std::abs(db)+std::abs(da)));add((db+da)/(1+std::abs(db)+std::abs(da)));add(z.b%100/100.);add(z.a%100/100.);add((z.b%500)/500.);add((z.a%500)/500.);add(std::log1p(std::max(0.,dt))*(ds<0));
for(size_t k=0;k<H.size();k++){double N=std::max(1.,sn[k]),s=sm[k]/N,sd=std::sqrt(std::max(1.,sv[k]/N-s*s)),scale=std::max(1.,s);auto a=q[j[k]];add((sp-s)/sd);add(std::log1p(sd));add(std::log1p(N));add((z.b-a.b)/(1+bc[k]));add((z.a-a.a)/(1+ac[k]));add((z.b-a.b-sp)/scale);add((a.a-z.a-sp)/scale);add((bc[k]-ac[k])/(1+bc[k]+ac[k]));add((up[k]-dn[k])/N);add(zs[k]/N);}
for(auto&b:bars){double den=std::max(1.,b.atr),r=std::max(1.,b.h-b.l);add((mid-b.o)/den);add((mid-b.ema)/den);add((mid-b.ph)/den);add((mid-b.pl)/den);add((mid-b.h)/den);add((mid-b.l)/den);add((2*mid-b.h-b.l)/r);add((b.pc-b.po)/den);add(std::log1p(b.atr));add((b.ph-b.pl)/den);}
for(I h:{1000LL,5000LL,15000LL,30000LL}){double a=6.283185307179586*(z.t%h)/h;add(std::sin(a));add(std::cos(a));}if(f!=F)return 7;for(float v:x)if(!std::isfinite(v))return 8;if(fwrite(x,4,F,stdout)!=F)return 9;n++;uint32_t prev=want;has=fread(&want,4,1,ids)==1;if(has&&want<=prev)return 10;}
if(has){return 11;}
fclose(ids);fprintf(stderr,"rows=%zu features=%d\n",n,F);}
