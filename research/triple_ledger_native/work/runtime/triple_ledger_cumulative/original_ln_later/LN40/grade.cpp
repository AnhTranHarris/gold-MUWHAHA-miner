#include "../LN35/profit_engine.hpp"
#include <fstream>
#include <iostream>
#include <vector>
#include <limits>
#include <cmath>
using namespace std;
#pragma pack(push,1)
struct Key { I ord; int side; };
struct Result { int valid,mark,mfe,mae,best_age,opp_mfe,mae_before_best,first[4],hit_age[4],hit_price[4],stop_age[4],stop_price[4],hit_ord[4],stop_ord[4],mark3,mark8,mark15; I best_ord; };
#pragma pack(pop)
template<class T> vector<T> read(const char*p){ifstream f(p,ios::binary|ios::ate);auto n=f.tellg();if(n<0||n%sizeof(T))throw runtime_error(p);vector<T> a(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),n))throw runtime_error("read");return a;}
int main(int argc,char**argv){if(argc!=4)return 2;auto q=read<Quote>(argv[1]);auto keys=read<Key>(argv[2]);ofstream out(argv[3],ios::binary);constexpr int levels[]={25,50,100,200},stops[]={50,100,200,400};for(auto k:keys){Result z{};z.best_ord=-1;for(int h=0;h<4;++h)z.hit_age[h]=z.stop_age[h]=-1;if(k.ord<0||size_t(k.ord)>=q.size()||(k.side!=1&&k.side!=-1))return 3;auto e=q[k.ord];I due=e.t+30000,last=e.t;int spread=e.a-e.b;z.mfe=z.mae=z.mark=z.opp_mfe=z.mae_before_best=z.mark3=z.mark8=z.mark15=-spread;bool observed=false;for(size_t j=size_t(k.ord)+1;j<q.size();++j){auto a=q[j];if(a.t-last>2000){if(last==due&&observed)z.valid=1;break;}if(a.t>due){z.valid=observed;break;}last=a.t;observed=true;int age=int(a.t-e.t),v=k.side==1?a.b-e.a:e.b-a.a,opp=k.side==1?e.b-a.a:a.b-e.a;z.mark=v;if(age<=3000)z.mark3=v;if(age<=8000)z.mark8=v;if(age<=15000)z.mark15=v;z.mae=min(z.mae,v);z.opp_mfe=z.best_ord<0?opp:max(z.opp_mfe,opp);if(z.best_ord<0||v>z.mfe){z.mfe=v;z.best_age=age;z.best_ord=I(j);z.mae_before_best=z.mae;}for(int h=0;h<4;++h){if(v>=levels[h]&&z.hit_age[h]<0){z.hit_age[h]=age;z.hit_price[h]=v;z.hit_ord[h]=int(j-k.ord);}if(v<=-stops[h]&&z.stop_age[h]<0){z.stop_age[h]=age;z.stop_price[h]=v;z.stop_ord[h]=int(j-k.ord);}if(!z.first[h]&&(v>=levels[h]||v<=-levels[h]))z.first[h]=v>=levels[h]?1:-1;}}
if(last==due&&observed){z.valid=1;}out.write((char*)&z,sizeof(z));}return out?0:4;}
