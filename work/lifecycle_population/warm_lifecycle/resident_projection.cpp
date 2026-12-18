#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <vector>
#include <array>
#include <iostream>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
struct Label{int32_t valid,b,s,be,se;};
constexpr int NF=140;

// Non-owning, synchronous, const view. Never retains or copies the tape.
struct QuoteView {
 const Q* data;
 const Q* begin() const noexcept {return data;}
 const Q& operator[](int i) const noexcept {return data[i];}
};
static_assert(sizeof(Q)==16 && alignof(Q)==8);
void feature(const QuoteView&q,int d,float*out){int k=0;const auto& last=q[d];double sp=last.a-last.b;int64_t tm=last.t;auto emit=[&](double x){out[k++]=float(x);};emit(log1p(max(0.,sp)));emit(log1p(d?max<int64_t>(0,tm-q[d-1].t):0));emit(sin(6.28318530718*(tm%86400000)/86400000.));emit(cos(6.28318530718*(tm%86400000)/86400000.));
 for(int w=0;w<8;w++){int st;if(w<4)st=max(0,d-(8<<(2*w)));else {const int ts[]={1000,5000,30000,120000};st=lower_bound(q.begin(),q.begin()+d+1,tm-ts[w-4],[](Q a,int64_t b){return a.t<b;})-q.begin();}double bb=q[st].b,aa=q[st].a,prevB=bb,prevA=aa,rvb=0,rva=0,cross=0,area=0,lagba=0,lagab=0,lastb=0,lasta=0,loB=bb,hiB=bb,loA=aa,hiA=aa;int ilB=0,ihB=0,ilA=0,ihA=0;double spSum=0,turn=0;int sign=0;for(int j=1;j<=16;j++){auto z=q[st+(int64_t)(d-st)*j/16];double b=z.b,a=z.a,db=b-prevB,da=a-prevA;rvb+=db*db;rva+=da*da;cross+=db*da;area+=(prevB-bb)*da-(prevA-aa)*db;lagba+=lastb*da;lagab+=lasta*db;lastb=db;lasta=da;prevB=b;prevA=a;if(b<loB){loB=b;ilB=j;}if(b>hiB){hiB=b;ihB=j;}if(a<loA){loA=a;ilA=j;}if(a>hiA){hiA=a;ihA=j;}spSum+=a-b;int ns=(db+da>0)-(db+da<0);if(ns){turn+=(sign!=0&&ns!=sign);sign=ns;}}
 double scale=1+sp+sqrt(rvb+rva);double denom=1+rvb+rva;emit((last.b-bb)/scale);emit((last.a-aa)/scale);emit(log1p(hiB-loB));emit(log1p(hiA-loA));emit((last.b-loB)/(1+hiB-loB));emit((hiA-last.a)/(1+hiA-loA));emit((ihB-ilB)/16.);emit((ihA-ilA)/16.);emit(area/denom);emit((lagba-lagab)/denom);emit(cross/denom);emit(log1p(rvb+rva));emit((sp-spSum/16)/(1+spSum/16));emit(turn/16.);emit(log1p(tm-q[st].t));emit(log1p(d-st));emit((rvb-rva)/denom);}
 if(k!=NF)throw runtime_error("NF");}

extern "C" int tl_4r_project(const Q* q,int n,const int32_t* d,int N,float* out) noexcept {
 if(n<0 || N<0 || (n && !q) || (N && (!d || !out))) return 0;
 for(int i=0;i<N;++i) if(d[i]<0 || d[i]>=n) return 0;
 try {
  const QuoteView v{q};
  for(int i=0;i<N;++i) feature(v,d[i],out+size_t(i)*NF);
  return 1;
 } catch(...) {return 0;}
}
