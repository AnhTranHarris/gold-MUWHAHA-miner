#include <algorithm>
#include <cmath>
#include <cstdint>
#include <unordered_set>
#include <map>
#include <vector>
// Nearest distinct market parent, day-balanced local treatment effects.
extern "C" int summarize(const int32_t* idx,const double* dist,int n,const int64_t* group,const int64_t* day,const double* Y,int cols,int cap,double* out){
 std::unordered_set<int64_t> seen;seen.reserve(cap*2);std::map<int64_t,std::pair<double,std::vector<double>>> days;int used=0;double last=0;
 for(int i=0;i<n&&used<cap;i++){int j=idx[i];if(j<0||!std::isfinite(dist[i]))continue;if(!seen.insert(group[j]).second)continue;double w=1./(1.+dist[i]*dist[i]);auto &d=days[day[j]];if(d.second.empty())d.second.assign(cols,0.);d.first+=w;for(int k=0;k<cols;k++)d.second[k]+=w*Y[j*cols+k];last=dist[i];++used;}
 std::fill(out,out+2*cols+3,0.);int nd=days.size();if(!nd)return 0;
 for(auto &kv:days){auto &d=kv.second;for(int k=0;k<cols;k++){double v=d.second[k]/d.first;out[k]+=v;out[cols+k]+=v*v;}}
 for(int k=0;k<cols;k++){out[k]/=nd;double var=nd>1?std::max(0.,(out[cols+k]-nd*out[k]*out[k])/(nd-1)):0.;out[cols+k]=nd>1?std::sqrt(var/nd):INFINITY;}
 out[2*cols]=used;out[2*cols+1]=nd;out[2*cols+2]=last;return used;
}
// Translate paired immediate reserve changes to the *current* observed reserve.
// Downstream effects remain historical estimates; they are not translated.
extern "C" int transport(const int32_t* idx,const double* dist,int n,const int64_t* group,const int64_t* day,const double* Y,int cap,double reserve,double* out){
 constexpr int C=10;std::unordered_set<int64_t> seen;seen.reserve(cap*2);std::map<int64_t,std::pair<double,std::vector<double>>> days;int used=0;double last=0;
 for(int i=0;i<n&&used<cap;i++){int j=idx[i];if(j<0||!std::isfinite(dist[i]))continue;if(!seen.insert(group[j]).second)continue;const double* y=Y+j*C;double a=reserve+y[0],b=reserve+y[1];double v[C]={double(a<0&&b>=0),double(a>=0&&b<0),y[2],b-a,y[3],y[4],y[5],y[6],y[7],double(a<0&&b>=0)-double(a>=0&&b<0)};double w=1./(1.+dist[i]*dist[i]);auto &d=days[day[j]];if(d.second.empty())d.second.assign(C,0.);d.first+=w;for(int k=0;k<C;k++)d.second[k]+=w*v[k];last=dist[i];++used;}
 std::fill(out,out+2*C+3,0.);int nd=days.size();if(!nd)return 0;for(auto& kv:days){auto& d=kv.second;for(int k=0;k<C;k++){double v=d.second[k]/d.first;out[k]+=v;out[C+k]+=v*v;}}
 for(int k=0;k<C;k++){out[k]/=nd;double var=nd>1?std::max(0.,(out[C+k]-nd*out[k]*out[k])/(nd-1)):0.;out[C+k]=nd>1?std::sqrt(var/nd):INFINITY;}out[2*C]=used;out[2*C+1]=nd;out[2*C+2]=last;return used;
}
