#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <array>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
struct Row{int64_t id,t,dt;int32_t f,kind,complete,gap;float y[2][12],x[228];};
static_assert(sizeof(Q)==16 && sizeof(Row)==1048);
constexpr int F=180;
template<class T> vector<T> load(const char* p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error(p);size_t n=f.tellg();if(n%sizeof(T))throw runtime_error("size");vector<T> v(n/sizeof(T));f.seekg(0);f.read((char*)v.data(),n);if(!f)throw runtime_error("read");return v;}
void feat(const vector<Q>& q,int d,float* out){int j=0;auto add=[&](double v){out[j++]=float(v);};const auto cur=q[d];double den=1.+max(0,cur.a-cur.b);
for(int k=0;k<12;k++){int i=max(0,d-k),p=max(0,i-1);auto a=q[i],b=q[p];add((a.b-b.b)/den);add((a.a-b.a)/den);add(log1p(double(a.t-b.t)));add((a.a-a.b)/den);add((a.b-cur.b)/den);add((a.a-cur.a)/den);}
for(int w:{50,100,250,500,1000,2000}){int l=lower_bound(q.begin(),q.begin()+d+1,cur.t-w,[](Q a,int64_t t){return a.t<t;})-q.begin();int bl=cur.b,bh=cur.b,al=cur.a,ah=cur.a;double bv=0,av=0,upb=0,dna=0,bu=0,ad=0,bu_a=0,ad_b=0;int lastb=l,lasta=l,nb=0,na=0;double bought=0,sold=0;
 for(int i=l;i<=d;i++){auto z=q[i];bl=min(bl,z.b);bh=max(bh,z.b);al=min(al,z.a);ah=max(ah,z.a);if(i==l)continue;int db=z.b-q[i-1].b,da=z.a-q[i-1].a;bv+=abs(db);av+=abs(da);if(db){lastb=i;nb++;}if(da){lasta=i;na++;}if(db>0){upb+=db;bu++;if(da<=0)bu_a++;}if(da<0){dna-=da;ad++;if(db>=0)ad_b++;}bought+=max(0,z.b-cur.a);sold+=max(0,cur.b-z.a);}
 add((cur.a-al)/den);add((ah-cur.a)/den);add((cur.b-bl)/den);add((bh-cur.b)/den);add((cur.b-q[l].b)/den);add((cur.a-q[l].a)/den);add(upb/(1+bv));add(dna/(1+av));add(bu_a/(1+bu));add(ad_b/(1+ad));add(log1p(double(cur.t-q[lastb].t)));add(log1p(double(cur.t-q[lasta].t)));add((nb-na)/double(1+nb+na));add(log1p(double(d-l)));add(bought/(den*(d-l+1)));add(sold/(den*(d-l+1)));add((bh-cur.a)/den);add((cur.b-al)/den);
}if(j!=F)throw runtime_error("count");}
int main(int argc,char**argv){if(argc!=4)return 2;auto q=load<Q>(argv[1]);auto r=load<Row>(argv[2]);ofstream f(argv[3],ios::binary);array<float,F>x{};int last=-1;for(auto& z:r){int d=z.f-1;if(d<0||d>=int(q.size()))return 3;if(d!=last){feat(q,d,x.data());last=d;}f.write((char*)x.data(),sizeof(x));}cout<<r.size()<<" rows\n";return !f;}
