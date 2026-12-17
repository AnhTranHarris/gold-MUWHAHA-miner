// Original parser and original 16-byte quote representation. No raw quote library is written.
#include <zlib.h>
#include <openssl/sha.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cmath>
#include <vector>
#include <array>
#include <algorithm>
#include <string>
#include <stdexcept>
#include <climits>
#include "persistence.hpp"
struct Q{int64_t t;int32_t b,a;};static_assert(sizeof(Q)==16);
using I=int64_t;constexpr int NA=-1000000000;
struct T{I f,e,s,orig,units,net,decision,settle_ms;};
struct Path{int32_t valid=0,peak[2]={NA,NA},peakms[2]={-1,-1},first[2]={-1,-1},premin[2]={0,0},minv[2]={0,0},last[2]={NA,NA};};
struct Row{std::array<std::array<std::array<int32_t,8>,2>,3> receipt{};int32_t cash_verified=0;};static_assert(sizeof(Row)==196);
struct Active{int i;Q f;bool gap=false;hg49::Run run[3][2];};
std::string base;I bounds[10];int m=1,ordinal=0;size_t next=0;std::vector<T> in;std::vector<Row> out;std::vector<Active> active;SHA256_CTX hash;Q prev_month{};
std::string file(const char*s,int m){char x[64];snprintf(x,sizeof x,"%s%02d.bin",s,m);return base+"/"+x;}
void start(){FILE*f=fopen(file("in",m).c_str(),"rb");if(!f)throw std::runtime_error("input");T t;in.clear();while(fread(&t,sizeof t,1,f)==1)in.push_back(t);fclose(f);out.assign(in.size(),Row{});active.clear();ordinal=0;next=0;prev_month={};SHA256_Init(&hash);}
void end(){if(next!=in.size())throw std::runtime_error("missing fill");unsigned char h[32];SHA256_Final(h,&hash);std::string path=file("out",m);FILE*f=fopen((path+".tmp").c_str(),"wb");if(!f)throw std::runtime_error("output");fwrite(out.data(),sizeof(Row),out.size(),f);fclose(f);rename((path+".tmp").c_str(),path.c_str());fprintf(stderr,"MONTH %d QUOTES %d FILLS %zu SHA ",m,ordinal,in.size());for(auto c:h)fprintf(stderr,"%02x",c);fprintf(stderr,"\n");fflush(stderr);}
void mark(Path&x,int age,const std::array<int,2>&v){for(int s=0;s<2;s++){if(v[s]>x.peak[s]){x.peak[s]=v[s];x.peakms[s]=age;}x.minv[s]=std::min(x.minv[s],v[s]);if(x.first[s]<0){x.premin[s]=std::min(x.premin[s],v[s]);if(v[s]>0)x.first[s]=age;}x.last[s]=v[s];}}
void quote(Q q){while(m<=9&&q.t>=bounds[m]){end();++m;if(m<=9)start();}if(m>9||q.t<bounds[m-1])return;SHA256_Update(&hash,&q,sizeof q);bool gap=ordinal>0&&q.t-prev_month.t>2000;prev_month=q;
 for(size_t j=0;j<active.size();){auto &a=active[j];auto &r=out[a.i];const auto &t=in[a.i];a.gap|=gap;I age=q.t-a.f.t;std::array<int,2> v={q.b-a.f.a-2,a.f.b-q.a-2};
  if(ordinal>=t.f+2){for(int h=0;h<3;++h){bool inside=h==0?age<=15000:h==1?age<=30000:ordinal<=t.e;if(inside)for(int sd=0;sd<2;++sd){a.run[h][sd].observe(int(age),v[sd],a.gap);r.receipt[h][sd]=a.run[h][sd].receipt();}}}
  if(ordinal==t.e){r.cash_verified=(v[t.s]*t.units==t.net&&q.t==t.settle_ms)?1:-1;if(r.cash_verified<0)throw std::runtime_error("actual cash mismatch");}
  if(age>30000&&ordinal>=t.e){active[j]=active.back();active.pop_back();}else ++j;
 }
 while(next<in.size()&&in[next].f==ordinal){if(in[next].e<=ordinal)throw std::runtime_error("bad settlement");for(int h=0;h<3;++h)for(int sd=0;sd<2;++sd)out[next].receipt[h][sd]=hg49::Run{}.receipt();active.push_back({int(next),q,false,{}});++next;}
 ++ordinal;}
int main(int argc,char**argv){if(argc<3)return 2;base=argv[1];FILE*f=fopen((base+"/boundaries.bin").c_str(),"rb");if(!f||fread(bounds,8,10,f)!=10)return 3;fclose(f);start();char l[4096];for(int k=2;k<argc&&m<=9;k++){gzFile g=gzopen(argv[k],"rb");if(!g)return 4;gzbuffer(g,1<<20);Q prev{};I n=0;while(gzgets(g,l,sizeof l)){if(l[0]!='R'||strncmp(l,"REAL,",5))continue;char*p=l+5;Q q{};q.t=strtoll(p,&p,10);p=strchr(p+1,',');if(!p)return 5;q.b=std::lround(strtod(p+1,&p)*100);q.a=std::lround(strtod(p+1,&p)*100);if(q.b<=0||q.a<q.b)continue;if(q.t<prev.t)throw std::runtime_error("quote order");if(q.t==prev.t&&q.a==prev.a&&q.b==prev.b)continue;prev=q;quote(q);n++;if(m>9)break;}if(gzclose(g)!=Z_OK)return 6;fprintf(stderr,"PART %d %lld\n",k-1,(long long)n);fflush(stderr);}if(m<=9){end();if(m!=9)return 7;}return 0;}
