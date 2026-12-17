// Policy-conditioned paired reserve outcomes. No future input to inference.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <map>
#include <unordered_set>
#include <vector>
#include <array>
struct Item{int row;double dist;};
static double tail(std::vector<std::pair<double,double>> v){std::sort(v.begin(),v.end(),[](auto a,auto b){return a.first>b.first;});double need=.05,tot=0;for(auto a:v){double use=std::min(need,a.second);tot+=use*a.first;need-=use;if(need<=1e-12)break;}return tot/.05;}
extern "C" int conditional(const int32_t* idx,const double* dist,int n,const int64_t* group,const int64_t* day,const double* Y,double reserve,double scale,double*out){
 constexpr int C=17,K=17;std::vector<Item> v;v.reserve(n);for(int i=0;i<n;i++){int j=idx[i];if(j<0||!std::isfinite(dist[i]))continue;double dr=(Y[j*C+8]-reserve)/scale;double d=std::sqrt(dist[i]*dist[i]+dr*dr);v.push_back({j,d});}std::stable_sort(v.begin(),v.end(),[](auto a,auto b){return a.dist<b.dist;});std::unordered_set<int64_t> seen;std::map<int64_t,std::vector<Item>> days;int used=0;double radius=0;
 for(auto a:v){if(used>=32)break;if(!seen.insert(group[a.row]).second)continue;days[day[a.row]].push_back(a);radius=a.dist;++used;}
 std::fill(out,out+22,0.);if(days.empty())return 0;std::vector<std::pair<double,double>> bt,at;double nd=days.size();
 for(auto& kv:days){double sw=0;for(auto a:kv.second)sw+=1./(1.+a.dist*a.dist);for(auto a:kv.second){const double*y=Y+a.row*C;double w=(1./(1.+a.dist*a.dist))/sw/nd;double h=reserve+y[0],e=reserve+y[1];double q[K]={double(h<0&&e>=0),double(h>=0&&e<0),y[2],e-h,y[3],y[4],y[5],y[6],y[7],double(h<0&&e>=0)-double(h>=0&&e<0),double(y[4]>0||y[16]>y[15]),double(y[10]>y[9]),double(y[10]<y[9]),double(y[12]<3)-double(y[11]<3),y[14]-y[13],double(y[2]>0),double(y[2]<0)};for(int k=0;k<K;k++)out[k]+=w*q[k];bt.push_back({y[9],w});at.push_back({y[10],w});}}
 out[17]=tail(bt);out[18]=tail(at);out[19]=used;out[20]=nd;out[21]=radius;return used;
}
