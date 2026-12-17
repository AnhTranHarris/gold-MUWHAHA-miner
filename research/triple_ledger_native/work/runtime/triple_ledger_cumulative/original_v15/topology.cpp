#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <stdexcept>
using namespace std;
struct Q{int64_t t;int32_t b,a;}; struct R{int64_t dt,t;int32_t f,valid,mask,pop,idx,y[2],pad;}; static_assert(sizeof(R)==48);
template<class T> vector<T> read(const char* p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error(p);auto n=f.tellg();if(n%sizeof(T))throw runtime_error("size");vector<T> v(n/sizeof(T));f.seekg(0);f.read((char*)v.data(),n);return v;}
// 3 scales, 16 ordered segments. Acquisition/distribution and confirming quote are separate.
void feature(const vector<Q>&q,int d,float*o){for(int s=0;s<2;s++)for(int h:{32,128,512}){int l=max(0,d-h);double p[17],c[17];int ord[17];for(int k=0;k<=16;k++){ord[k]=l+(d-l)*k/16;auto &z=q[ord[k]];p[k]=s?-z.b:z.a;c[k]=s?-z.a:z.b;}int im=min_element(p,p+17)-p,ic=min_element(c,c+17)-c;double hi=*max_element(p,p+17),lo=p[im],den=1+hi-lo+q[d].a-q[d].b;double fall=0,rise=0,area=0,anti=0,post=0,pre=0,retest=0,failed=0,sp=0;int sign=0;for(int k=1;k<=16;k++){double a=p[k]-p[k-1],b=c[k]-c[k-1];fall+=max(0.,-a);rise+=max(0.,a);area+=(p[k-1]-p[0])*b-(c[k-1]-c[0])*a;anti+=a*b<0; if(k<=im)pre+=abs(a);else post+=abs(a);if(k>im&&p[k]<=lo+.15*(hi-lo))retest++;if(k>im&&a<0&&sign>0)failed++;if(a)sign=a>0?1:-1;sp+=p[k]-c[k];} *o++=(p[16]-lo)/den;*o++=(c[16]-c[ic])/den;*o++=(p[0]-lo)/den;*o++=(16-im)/16.;*o++=(im-ic)/16.;*o++=(rise-fall)/(1+rise+fall);*o++=(p[16]-lo)/(1+post);*o++=(p[0]-lo)/(1+pre);*o++=retest/16.;*o++=failed/16.;*o++=area/(den*den);*o++=anti/16.;*o++=((p[16]-c[16])-sp/16)/den;*o++=log1p(double(q[d].t-q[l].t))/12.;}}
int main(int argc,char**argv){auto r=read<R>(argv[1]);auto q=read<Q>(argv[2]);size_t n=r.size();if(argc==5){size_t cut=stoull(argv[4]);q.resize(min(q.size(),cut));n=lower_bound(r.begin(),r.end(),int(q.size()),[](R a,int f){return a.f<f;})-r.begin();}ofstream out(argv[3],ios::binary);array<float,84>x{};for(size_t i=0;i<n;i++){int d=r[i].f-1;if(d<0||q[d].t!=r[i].dt||q[d+1].t!=r[i].t)throw runtime_error("alignment");feature(q,d,x.data());out.write((char*)x.data(),sizeof(x));}cout<<n<<"\n";return !out;}
