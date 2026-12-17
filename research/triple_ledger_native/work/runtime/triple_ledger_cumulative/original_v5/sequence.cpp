#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
struct Row{int64_t id,t,decision_t;int32_t f,kind,complete,gap;float y[2][12],x[228];};
static_assert(sizeof(Q)==16 && sizeof(Row)==1048);
constexpr int W=6,F=35,N=W*F;
template<class T> vector<T> load(const char* path){ifstream f(path,ios::binary|ios::ate);if(!f)throw runtime_error(path);size_t n=f.tellg();if(n%sizeof(T))throw runtime_error("size");vector<T> a(n/sizeof(T));f.seekg(0);f.read((char*)a.data(),n);if(!f)throw runtime_error("read");return a;}
int sgn(int a){return (a>0)-(a<0);}
void feat(const vector<Q>& q,int d,int l,float* out){
 double p=0,sp=0,up=0,dn=0,ab=0,area=0,third=0,leadB=0,leadA=0,upmass=0,dnmass=0,spreadmass=0,rv=0,serial=0,early=0,late=0;int hi=0,lo=0,ih=l,il=l,prev=0,pdb=0,pda=0,run=0,maxup=0,maxdn=0,bu=0,bd=0,au=0,ad=0,turnup=0,turndn=0,wide=0,narrow=0,flat=0;double trans[3][3]{};int n=max(1,d-l);int n0=max(1,(d-l)/2);double lastm=0;
 for(int i=l+1;i<=d;i++){int db=q[i].b-q[i-1].b,da=q[i].a-q[i-1].a;int m=db+da,ds=da-db;int s=sgn(m);double dt=min(2000LL,(long long)(q[i].t-q[i-1].t));
  area+=p*ds-sp*m;third+=p*p*ds-2*p*sp*m;leadB+=double(pdb)*da;leadA+=double(pda)*db;serial+=lastm*m;lastm=m;pdb=db;pda=da;
  p+=m;sp+=ds;rv+=double(m)*m;ab+=abs(m);if(m>0){up+=m;upmass+=dt;}else if(m<0){dn-=m;dnmass+=dt;}else flat++;
  if(ds>0)wide++;else if(ds<0)narrow++;spreadmass+=ds*dt;bu+=db>0;bd+=db<0;au+=da>0;ad+=da<0;
  if(p>hi){hi=p;ih=i;}if(p<lo){lo=p;il=i;}if(i-l<=n0)early+=m;else late+=m;
  if(s!=0){if(prev<0&&s>0)turnup++;if(prev>0&&s<0)turndn++;run=(sgn(run)==s?run+s:s);maxup=max(maxup,run);maxdn=max(maxdn,-run);}trans[prev+1][s+1]++;prev=s;
 }
 double den=1+sqrt(rv)+q[d].a-q[d].b, span=max(1.,double(q[d].t-q[l].t));int j=0;
 auto add=[&](double a){out[j++]=float(isfinite(a)?a:0);};
 add(p/den);add(sp/den);add((up-dn)/(ab+1));add((p-lo)/(1+hi-lo));add((hi-p)/(1+hi-lo));add((q[d].t-q[il].t)/span);add((q[d].t-q[ih].t)/span);add((ih-il)/double(n));add((late-early)/den);add(area/(den*den));add(third/(den*den*den));add((leadB-leadA)/(1+rv));add(serial/(1+rv));add(log1p(rv));add(log1p(span));add(log1p(n));add((upmass-dnmass)/span);add(spreadmass/(span*den));add((bu-bd)/double(n));add((au-ad)/double(n));add((wide-narrow)/double(n));add(flat/double(n));add(maxup/double(n));add(maxdn/double(n));add(turnup/double(n));add(turndn/double(n));for(int k=0;k<3;k++)for(int v=0;v<3;v++)add(trans[k][v]/(1+trans[k][0]+trans[k][1]+trans[k][2]));if(j!=F)throw runtime_error("features");
}
int main(int argc,char**argv){if(argc!=4)return 2;auto q=load<Q>(argv[1]);auto r=load<Row>(argv[2]);ofstream out(argv[3],ios::binary);array<float,N> v{};int last=-1;for(auto& z:r){int d=z.f-1;if(d<0||d>=int(q.size()))return 4;if(d!=last){for(int k=0;k<4;k++)feat(q,d,max(0,d-(8<<(2*k))),v.data()+k*F);for(int k=4;k<6;k++){int64_t ts=q[d].t-(k==4?5000:30000);int l=lower_bound(q.begin()+max(0,d-512),q.begin()+d+1,ts,[](Q a,int64_t b){return a.t<b;})-q.begin();feat(q,d,l,v.data()+k*F);}last=d;}out.write((char*)v.data(),sizeof(v));}cerr<<r.size()<<" rows "<<N<<" features\n";return !out;}
