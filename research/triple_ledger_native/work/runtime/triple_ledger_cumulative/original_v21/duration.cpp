#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace std;
struct Q{int64_t t;int32_t b,a;}; struct R{int64_t dt,t;int32_t f,valid,mask,pop,idx,y[2],pad;};static_assert(sizeof(R)==48);
template<class T>vector<T> read(const char*p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error(p);auto n=f.tellg();if(n%sizeof(T))throw runtime_error("size");vector<T>v(n/sizeof(T));f.seekg(0);f.read((char*)v.data(),n);if(!f)throw runtime_error("read");return v;}
int sign(int x){return (x>0)-(x<0)+1;}int bin(int64_t x){return x==0?0:x<=25?1:x<=100?2:x<=250?3:x<=1000?4:5;}
struct Stat{double count[18]{},b[6]{},a[6]{},n[6]{},tot=0;void add(int k,int db,int da){count[k]++;int j=k/3;n[j]++;b[j]+=clamp(db,-200,200);a[j]+=clamp(da,-200,200);tot++;if(tot>20000){for(double &v:count)v*=.5;for(int j=0;j<6;j++){n[j]*=.5;b[j]*=.5;a[j]*=.5;}tot*=.5;}}};
int main(int argc,char**argv){auto r=read<R>(argv[1]);auto q=read<Q>(argv[2]);if(argc==5)q.resize(min(q.size(),size_t(stoull(argv[4]))));ofstream o(argv[3],ios::binary);Stat global;array<Stat,324> ctx;int last=4,oldctx=0;double gap=100,sp=20,flow=0,activity=1;array<double,4> posterior{.25,.25,.25,.25};size_t j=0;int64_t observed=0;for(int i=0;i+1<(int)q.size()&&j<r.size();i++){auto now=q[i];int mark=4;int db=0,da=0;int64_t dt=0;if(i){auto old=q[i-1];db=now.b-old.b;da=now.a-old.a;dt=now.t-old.t;if(dt<0)throw runtime_error("clock");int k=3*bin(dt)+sign(db+da);global.add(k,db,da);ctx[oldctx].add(k,db,da);observed++;mark=3*sign(db)+sign(da);gap=.98*gap+.02*min<int64_t>(dt,2000);sp=.98*sp+.02*(now.a-now.b);flow=.97*flow+.03*(db+da);activity=.97*activity+.03*abs(db+da);
// Four-state forward Bayesian filter: latent fast/slow and signed drift. Fixed emission assumptions, not a fitted HMM.
array<double,4> tmp{};double sum=0;for(int s=0;s<4;s++){double prior=.97*posterior[s]+.03*.25;bool fast=s>=2,up=s%2;double ld=fast?(dt<=100?.78:.22):(dt<=100?.32:.68);int sg=sign(db+da);double lm=sg==1?.12:((sg==2)==up?.51:.37);tmp[s]=prior*ld*lm;sum+=tmp[s];}for(int s=0;s<4;s++)posterior[s]=tmp[s]/sum;
}int gb=dt<=25?0:dt<=100?1:dt<=250?2:3;int sb=now.a-now.b<.85*sp?0:now.a-now.b>1.2*sp?2:1;int dr=flow<-.08*activity?0:flow>.08*activity?2:1;int c=(((mark*4+gb)*3+sb)*3+dr);oldctx=c;last=mark;
if(r[j].f==i+1){if(r[j].dt!=now.t)throw runtime_error("decision clock");float x[60],*p=x;auto &a=ctx[c];for(int k=0;k<18;k++)*p++=(global.count[k]+1)/(global.tot+18);for(int k=0;k<18;k++)*p++=(a.count[k]+30*(global.count[k]+1)/(global.tot+18))/(a.tot+30);for(int k=0;k<6;k++){*p++=asinh((a.b[k]+8*global.b[k]/(global.n[k]+1))/(a.n[k]+8));*p++=asinh((a.a[k]+8*global.a[k]/(global.n[k]+1))/(a.n[k]+8));}for(auto v:posterior)*p++=v;*p++=log1p(gap)/8;*p++=log1p(sp)/5;*p++=flow/(1+activity);*p++=log1p(activity)/5;*p++=log1p(dt)/10;*p++=asinh(db/(1+sp));*p++=asinh(da/(1+sp));*p++=log1p(a.tot)/10;if(p!=x+60)throw runtime_error("width");o.write((char*)x,sizeof x);j++;}}
if(argc==4&&j!=r.size())throw runtime_error("incomplete");cout<<j<<","<<observed<<"\n";
}
