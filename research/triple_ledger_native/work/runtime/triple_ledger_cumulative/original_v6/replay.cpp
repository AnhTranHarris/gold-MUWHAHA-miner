#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <string>
#include <stdexcept>
using namespace std;
struct Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];}; static_assert(sizeof(Row)==112);
struct Out{int32_t side;float score,actual,virt;};static_assert(sizeof(Out)==16);
constexpr int NG=263; constexpr int MAX=9;
struct Stat{int64_t last=0; double n[2]{},rw[2]{},ru[2]{},vn=0,vr=0; void decay(int64_t t,double half){if(last && t<last)throw runtime_error("time reversal");double a=last?exp2(-double(t-last)/half):1;for(int s=0;s<2;s++){n[s]*=a;rw[s]*=a;ru[s]*=a;}vn*=a;vr*=a;last=t;}};
struct Book{array<array<Stat,NG>,2> stat{};};
struct Policy{string name;int type;double threshold;bool dyn;};
const array<Policy,MAX> policies={{{"v4",0,0,false},{"Actual_static",1,0,false},{"Dual_static",2,0,false},{"Actual_memory",3,0,false},{"Dual_context",4,0,false},{"Dual_multiscale",5,0,false},{"Dual_disagreement",6,0,false},{"Dual_dynamic",6,.48723022949927636,true},{"Dual_broad",6,.418054070610155,true}}};
template<class T> vector<T> load(const string& p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error(p);size_t n=f.tellg();if(n%sizeof(T))throw runtime_error("size");vector<T> v(n/sizeof(T));f.seekg(0);f.read((char*)v.data(),n);if(!f)throw runtime_error("read");return v;}
double val(double v){return clamp(v,-1.,1.);} double utility(int cents){return asinh(cents/100.);}
double virtualPrior(const Row&r){return clamp(double(r.p[8]-r.p[7]),-1.,1.);}
struct Resid{double win[2]{},u[2]{},v=0;};
void learn(Book&b,const Row&r,int s,int64_t now){if(!r.valid)return;int best=r.y[1]>r.y[0];bool unique=r.y[0]!=r.y[1]&&r.y[best]>0;for(int h=0;h<2;h++)for(int g:r.g){auto &x=b.stat[h][g];x.decay(now,h?21600000.:1800000.);x.n[s]++;x.rw[s]+=(r.y[s]>0)-r.p[3+s];x.ru[s]+=utility(r.y[s])-r.p[5+s];if(unique){x.vn++;x.vr+=(best?1.:-1.)-virtualPrior(r);}}}
Resid query(Book&b,const Row&r,int type){Resid out;int levels=type>=5?5:2;int horizons=type>=5?2:1;double wt=0;for(int h=0;h<horizons;h++)for(int k=0;k<levels;k++){auto &x=b.stat[h][r.g[k]];x.decay(r.dt,h?21600000.:1800000.);double w=(k==0?.35:k==1?.9:k==2?1.:k==3?1.15:1.1)*(h?.65:1.);wt+=w;for(int s=0;s<2;s++){out.win[s]+=w*x.rw[s]/(x.n[s]+32);out.u[s]+=w*x.ru[s]/(x.n[s]+32);}out.v+=w*x.vr/(x.vn+32);}for(int s=0;s<2;s++){out.win[s]/=wt;out.u[s]/=wt;}out.v/=wt;return out;}
vector<Out> replay(const vector<Row>&r,const Policy&p){Book book;vector<Out>out(r.size(),{-1,0,0,0});int64_t slots[3]={-1,-1,-1};size_t j=0;for(size_t i=0;i<r.size();i++){const auto&z=r[i];if(i&&z.dt<r[i-1].dt)throw runtime_error("unsorted decision");while(j<i&&r[j].t+32000<=z.dt){if(out[j].side>=0&&p.type>=3)learn(book,r[j],out[j].side,z.dt);j++;}double d=2*z.p[0]-1;double a=0,v=0;int s=z.base_side;if(p.type){Resid e;if(p.type>=3)e=query(book,z,p.type);double win0=clamp(z.p[3]+e.win[0],0.,1.),win1=clamp(z.p[4]+e.win[1],0.,1.);double u0=z.p[5]+e.u[0],u1=z.p[6]+e.u[1];a=.65*(win1-win0)+.35*tanh(u1-u0);v=clamp(virtualPrior(z)+e.v,-1.,1.);double base=.5*d+.25*(2*z.p[9]-1)+.25*(2*z.p[10]-1);double g=.55*base+.45*a;if(p.type==2||p.type>=4)g=.45*base+.35*a+.2*v;if(p.type>=6){double disagreement=(z.p[0]>.5)!=(z.p[10]>.5)||(z.p[0]>.5)!=(z.p[11]>.5);double w=disagreement?.45:.12;g=(1-w)*(.55*base+.45*a)+w*v;}s=g>0?1:0;d=g;}
 bool selected=z.sel;if(p.dyn){double op=z.p[1+s]; // rank with incremental reliability signal relative to static prediction; retain parent threshold and slots
 op+=.035*(s?1:-1)*a+.025*(s?1:-1)*v; selected=false;if(op>=p.threshold){int k=-1;for(int u=0;u<3;u++)if(slots[u]<z.dt){k=u;break;}if(k>=0){if(z.t-z.dt>2000)slots[k]=z.dt+2000;else{selected=true;slots[k]=z.t+30000;}}}}
 out[i]={selected?s:-1,float(d),float(a),float(v)};}
 return out;}
int main(int argc,char**argv){if(argc<3)return 2;auto r=load<Row>(argv[1]);size_t n=r.size();if(argc==4)n=min(n,size_t(stoll(argv[3])));r.resize(n);for(auto &p:policies){auto v=replay(r,p);ofstream f(string(argv[2])+p.name+".bin",ios::binary);f.write((char*)v.data(),v.size()*sizeof(Out));if(!f)return 4;}return 0;}
