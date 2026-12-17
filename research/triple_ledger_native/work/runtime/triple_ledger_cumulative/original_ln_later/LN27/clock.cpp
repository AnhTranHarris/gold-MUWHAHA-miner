#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include <vector>
using I=int64_t;
struct Q{I t;int32_t b,a;};
constexpr int D=80,K=7;
struct E{double mean=0,sm=0,var=0,energy=0,count=0,spread=0,cross=0;};
struct Bar{I key=-1;double o=0,h=0,l=0,c=0,prev=0,atr=1,ema=0;void push(I t,I step,double p){I k=t/step;if(key<0){key=k;o=h=l=c=prev=ema=p;return;}if(k!=key){atr=.9*atr+.1*std::max(h-l,std::abs(c-prev));ema=.9*ema+.1*c;prev=c;key=k;o=h=l=p;}h=std::max(h,p);l=std::min(l,p);c=p;}};
struct Clock{
 std::array<I,K> tau{125,500,2000,8000,32000,128000,512000};std::array<E,K> e{};std::array<Bar,4> bars{};std::array<I,4> steps{5000,15000,60000,300000};std::array<std::array<float,4097>,K> decay{};
 I last=-1,prevEvent=-1,sec=-1,cell=-1;double p=0,sp=0,anchor=0,cusum=0,absCusum=0,peak=0,trough=0;int oldSign=0;
 Clock(){for(int k=0;k<K;k++)for(int j=0;j<=4096;j++)decay[k][j]=std::exp(-double(j)/tau[k]);}
 void update(Q q){double m=(double(q.a)+q.b)*.5,s=q.a-q.b;bool reset=last<0||q.t-last>3600000;I dt=reset?0:q.t-last;double d=reset?0:m-p,sd=reset?0:s-sp;if(reset){for(auto&z:e){z=E{};z.mean=m;z.spread=s;}for(auto&b:bars)b=Bar{};anchor=peak=trough=m;cusum=absCusum=0;prevEvent=-1;sec=cell=-1;oldSign=0;}
 for(int k=0;k<K;k++){auto&z=e[k];double a=dt<=4096?decay[k][dt]:std::exp(-double(dt)/tau[k]);double g=1-a;z.mean+=g*(m-z.mean);z.sm=a*z.sm+d;z.var=a*z.var+std::abs(d);z.energy=a*z.energy+d*d;z.count=a*z.count+1;z.spread+=g*(s-z.spread);z.cross=a*z.cross+d*sd;}for(int i=0;i<4;i++)bars[i].push(q.t,steps[i],m);p=m;sp=s;last=q.t;cusum+=d;absCusum+=std::abs(d);peak=std::max(peak,m);trough=std::min(trough,m);}
 int event(I t){double sigma=std::sqrt(1+e[2].energy),scale=std::max({2.,.25*sp,.40*sigma});bool renewal=t/1000!=sec;double v=e[1].sm/(1+e[1].var);int sign=(v>.32)-(v<-.32);bool crossing=std::abs(p-anchor)>=scale||(sign!=0&&sign!=oldSign)||(absCusum>=2.5*scale&&std::abs(cusum)<=.4*absCusum)||(e[0].count>1.5+.45*e[2].count);bool mark=t/250!=cell&&crossing&&(prevEvent<0||t-prevEvent>=250);return (renewal?1:0)|(mark?2:0);}
 void feat(I t,int flags,float*x){int j=0;auto add=[&](double v){x[j++]=float(v);};double den=std::sqrt(1+e[2].energy);add(sp);add(std::log1p(prevEvent<0?0:t-prevEvent));add(std::sin(2*M_PI*(t%60000)/60000.));add(std::cos(2*M_PI*(t%60000)/60000.));add(std::sin(2*M_PI*(t%86400000)/86400000.));add(std::cos(2*M_PI*(t%86400000)/86400000.));add(flags&1?1:0);add(flags&2?1:0);add((p-anchor)/den);add(cusum/(1+absCusum));add((peak-p)/den);add((p-trough)/den);for(auto&z:e){double v=std::sqrt(1+z.energy);add((p-z.mean)/v);add(z.sm/v);add(z.sm/(1+z.var));add(std::log1p(z.energy));add(std::log1p(z.count));add(std::log1p(z.var));add((sp-z.spread)/(1+z.spread));add(z.cross/(1+z.energy));}for(auto&b:bars){add((p-b.o)/std::max(1.,b.atr));add((2*p-b.h-b.l)/std::max(1.,b.h-b.l));add((p-b.ema)/std::max(1.,b.atr));}if(j!=D)throw std::runtime_error("width");for(int i=0;i<D;i++)if(!std::isfinite(x[i]))throw std::runtime_error("finite");}
 void consume(I t){prevEvent=t;sec=t/1000;cell=t/250;anchor=peak=trough=p;cusum=absCusum=0;double v=e[1].sm/(1+e[1].var);oldSign=(v>.32)-(v<-.32);}
};
int main(int argc,char**argv){try{if(argc<2||argc>3)return 2;std::vector<I>query;if(argc==3){std::ifstream f(argv[2]);I t;while(f>>t)query.push_back(t);if(!f.eof()||!std::is_sorted(query.begin(),query.end()))return 3;}FILE*f=fopen(argv[1],"rb");if(!f)return 4;setvbuf(f,nullptr,_IOFBF,1<<20);setvbuf(stdout,nullptr,_IOFBF,1<<20);auto read=[&](Q&q){size_t n=fread(&q,1,sizeof q,f);if(!n&&feof(f))return false;if(n!=sizeof q||q.b<=0||q.a<q.b)throw std::runtime_error("quote");return true;};Q q;if(!read(q))return 5;Clock c;I rows=0,events=0,renew=0,marked=0,queried=0;size_t k=0;while(true){I t=q.t;bool next=true;do{c.update(q);rows++;next=read(q);if(!next)break;if(q.t<t)throw std::runtime_error("order");}while(q.t==t);if(!next)break;int flags=c.event(t);if(k<query.size()&&query[k]<t)throw std::runtime_error("query missing");bool isq=k<query.size()&&query[k]==t;if(isq){while(k<query.size()&&query[k]==t)k++;queried++;}if(!flags&&!isq)continue;float x[D];c.feat(t,flags,x);int32_t mask=flags|(isq?4:0);fwrite(&t,8,1,stdout);fwrite(&q.t,8,1,stdout);fwrite(&mask,4,1,stdout);fwrite(x,4,D,stdout);events++;renew+=!!(flags&1);marked+=!!(flags&2);if(flags)c.consume(t);}if(k!=query.size())throw std::runtime_error("query missing");if(fclose(f)||ferror(stdout))return 6;fprintf(stderr,"quotes=%lld events=%lld renewal=%lld marked=%lld queries=%lld\n",(long long)rows,(long long)events,(long long)renew,(long long)marked,(long long)queried);return 0;}catch(const std::exception&e){fprintf(stderr,"%s\n",e.what());return 7;}}
