#include <unordered_map>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
struct Moment{double sum=0;int n=0;};using Table=std::unordered_map<uint64_t,Moment>;
constexpr int F=56,K=18;
int bin(double x,const std::initializer_list<double>&b){int k=0;for(double t:b){if(x<t)return k;++k;}return k;}
int age(const float*x){return std::clamp(int(x[1]/1.5),0,K-1);}
uint64_t key(const float*x,int d){uint64_t k=uint64_t(x[0])+1;auto push=[&](int v){k=(k^(uint64_t(v)+0x9e3779b97f4a7c15ULL+(k<<6)+(k>>2)));};k=k*32+age(x);push(bin(x[2],{-2,-.5,0,.25,1,3}));push(bin(x[3],{0,.25,1,3,8}));push(bin(x[5]/std::max(.15f,x[3]-x[4]),{.15,.35,.65,1.}));if(d>=1){push(int(x[23]));push(bin(x[28],{.5,2,5,10,20}));push(bin(x[26],{0,.25,1,3}));push(bin(x[41],{-.5,-.1,0,.1,.5}));push(bin(x[38],{0,.5,2,5}));}if(d>=2){push(bin(x[13],{-.3,-.05,.05,.3}));push(bin(x[19],{-.7,-.15,.15,.7}));push(bin(x[7],{.15,.3,.6,1.}));push(bin(x[14],{2,5,12,25}));}if(d>=3){push(bin(x[51],{3,5,7,10}));push(x[49]>0);push(bin(x[55],{-3,-.5,.5,3}));}return k;}
double score(const Table*t,const float*x){double v=0;constexpr int prior[]={50,80,120,160};for(int d=0;d<4;++d){auto z=t[d].find(key(x,d));if(z!=t[d].end())v=(z->second.sum+prior[d]*v)/(z->second.n+prior[d]);}return v;}
double u(double x,double l){return x-l*std::max(0.,-x);}double imm(const int32_t*y,double l){double v=0,w=1e9;for(int k=0;k<4;k++){double a=u(y[k]*.01,l);v+=a/4;w=std::min(w,a);}return .75*v+.25*w;}
extern "C" void solve(const float*X,const int32_t*I,const int32_t*Y,const uint8_t*mask,int R,const int64_t*base,const int64_t*units,int N,const float*Z,const int32_t*J,const uint8_t*eligible,int S,int M,double lam,double reserve,int32_t*out,const char*model){
 Table t[4];std::vector<int> rows[K];std::vector<double> val(N);std::vector<int> last(N,-1);for(int i=0;i<N;i++)val[i]=units[i]?u(double(base[i])/units[i]/100.,lam):0.;
 for(int r=0;r<R;r++){if(!mask[r])continue;int i=I[r],a=age(X+F*int64_t(r));if(a==last[i])continue;last[i]=a;rows[a].push_back(r);}
 for(int a=K-1;a>=0;a--){for(int r:rows[a]){const float*x=X+F*int64_t(r);double delta=imm(Y+4LL*r,lam)-val[I[r]];for(int d=0;d<4;d++){auto&z=t[d][key(x,d)];z.sum+=std::clamp(delta,-50.,50.);z.n++;}}
  for(int r:rows[a])if(score(t,X+F*int64_t(r))>reserve)val[I[r]]=imm(Y+4LL*r,lam);}
 if(model&&*model){std::ofstream f(model);f<<std::setprecision(17)<<lam<<' '<<reserve<<'\n';for(int d=0;d<4;d++)for(auto&v:t[d])f<<d<<' '<<v.first<<' '<<v.second.sum<<' '<<v.second.n<<'\n';}
 std::fill(out,out+M,-1);last.assign(M,-1);for(int r=0;r<S;r++){if(!eligible[r])continue;int i=J[r],a=age(Z+F*int64_t(r));if(out[i]>=0||last[i]==a)continue;last[i]=a;if(score(t,Z+F*int64_t(r))>reserve)out[i]=r;}
}
