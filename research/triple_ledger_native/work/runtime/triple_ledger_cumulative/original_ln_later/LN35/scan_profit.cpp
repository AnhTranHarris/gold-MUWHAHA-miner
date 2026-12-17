#include "profit_engine.hpp"
#include <fstream>
#include <iostream>
#include <vector>
#include <limits>
#include <cstring>
#include <iomanip>
using namespace std;
template<class T> vector<T> load(const char* p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error(p);auto n=f.tellg();if(n<0||n%sizeof(T))throw runtime_error("input shape");vector<T> v(size_t(n)/sizeof(T));f.seekg(0);if(!f.read((char*)v.data(),n))throw runtime_error("read");return v;}
constexpr int NF=64,NY=16;
// Outcome is an offline label. This function is never used by the feature engine.
array<float,NY> outcome(const vector<Quote>&q,size_t i){array<float,NY> z;z.fill(numeric_limits<float>::quiet_NaN());if(i>=q.size())return z;I t=q[i].t,last=t;int b=q[i].b,a=q[i].a;float best[2]={float(b-a),float(b-a)},worst[2]={float(b-a),float(b-a)},barrier[2]={0,0},barp[2]={0,0};int h=0;constexpr I hs[]={3000,8000,15000,30000};for(size_t j=i+1;j<q.size();++j){if(q[j].t-last>2000){z.fill(numeric_limits<float>::quiet_NaN());return z;}last=q[j].t;float p[2]={float(q[j].b-a),float(b-q[j].a)};if(q[j].t<=t+30000)for(int d=0;d<2;++d){best[d]=max(best[d],p[d]);worst[d]=min(worst[d],p[d]);if(!barrier[d]&&abs(p[d])>=100){barrier[d]=p[d]>0?1:-1;barp[d]=p[d];}}while(h<4&&q[j].t>=t+hs[h]){for(int d=0;d<2;++d)z[d*8+h]=p[d];++h;}if(h==4){for(int d=0;d<2;++d){z[d*8+4]=barrier[d];z[d*8+5]=barrier[d]?barp[d]:p[d];z[d*8+6]=best[d];z[d*8+7]=worst[d];}return z;}}z.fill(numeric_limits<float>::quiet_NaN());return z;}
struct Row{I t,fill; int state,clock; float x[NF]; float y[NY];};static_assert(sizeof(Row)==344);
// The virtual ledger has only one adjudication objective: maximum observed profit.
// No alternate risk-adjusted direction or exit choice is used by this feature layer.
void virtual_state(const Engine&e,float* x){float w[4]{};for(const auto&v:e.r){I age=e.now.t-v.t;if(!v.valid||age<=0||age>=WINDOW||v.exit_ord[0]<0||v.exit_ord[1]<0)continue;int k=age<3000?0:age<10000?1:age<30000?2:3;int d=v.best(0);int p=d==1?0:1;float u=v.optimal(d),margin=abs(v.optimal(1)-v.optimal(-1));float c=0.25f+min(1.f,margin/100.f);float retr=d==1?float(v.exit_price[p]-e.now.b):float(e.now.a-v.exit_price[p]);float live=d==1?float(e.now.b-v.a):float(v.b-e.now.a);int i=k*8;x[i]+=1;w[k]+=c;x[i+1]+=c*d;x[i+2]+=c*u/100.f;x[i+3]+=c*margin/100.f;x[i+4]+=c*d*retr/100.f;x[i+5]+=c*d*live/100.f;x[i+6]+=c*float(e.now.t-v.exit_t[p])/1000.f;x[i+7]+=c*(v.done?1.f:0.f);}for(int k=0;k<4;++k)if(w[k]>0)for(int j=1;j<8;++j)x[k*8+j]/=w[k];}
int main(int argc,char**argv){try{if(argc<3)return 2;auto q=load<Quote>(argv[1]);ofstream o(argv[2],ios::binary);if(!o)return 3;Engine e;I last=0,lastanchor=0;int lastmid=0;bool pending=false;size_t start=0,n=0,counts[4]{};constexpr I hs[]={250,1000,3000,8000,15000,30000,60000,120000,300000};size_t ptr[9]{};double ew[3]{};const I limit=argc>3?stoll(argv[3]):numeric_limits<I>::max();vector<I> queries;if(argc>4)queries=load<I>(argv[4]);size_t qi=0;for(size_t i=0;i<q.size();){size_t j=i+1;while(j<q.size()&&q[j].t==q[i].t)++j;if(q[i].t>limit)break;for(size_t k=i;k<j;++k){if(k&&q[k].t-q[k-1].t>2000){start=k;for(auto&v:ptr)v=k;for(auto&v:ew)v=0.;pending=false;lastanchor=0;}e.observe(q[k]);if(pending){e.add(1);pending=false;}if(k>start){double change=abs(q[k].b+q[k].a-q[k-1].b-q[k-1].a)/200.;for(int h=0;h<3;++h)ew[h]+=(change-ew[h])*(h==0?.15:h==1?.025:.003);}}
 const auto cur=q[j-1];I t=cur.t;int mid=cur.a+cur.b;bool renewal=t/2000!=last/2000;bool shock=t-last>=500&&abs(mid-lastmid)>=100;bool anchor=t/2000!=lastanchor/2000; // independent fixed shadow entries: first subsequent quote only
 if(anchor){pending=true;lastanchor=t;}
 bool native=(renewal||shock)&&j<q.size()&&t-q[start].t>=3000;while(qi<queries.size()&&queries[qi]<t)++qi;bool query=qi<queries.size()&&queries[qi]==t;
 if((native||query)&&j<q.size()){Row r{};r.t=t;r.fill=q[j].t;r.clock=renewal?0:1;for(int h=0;h<9;++h){while(ptr[h]+1<j&&q[ptr[h]+1].t<=t-hs[h])++ptr[h];auto p=q[ptr[h]];r.x[h]=float(mid-p.a-p.b)/200.f;r.x[9+h]=float(j-1-ptr[h])/(1.f+float(t-p.t)/1000.f);r.x[18+h]=float(cur.a-cur.b-p.a+p.b)/100.f;}r.x[27]=(cur.a-cur.b)/100.f;for(int h=0;h<3;++h)r.x[28+h]=ew[h];r.x[31]=float(t%86400000)/86400000.f;virtual_state(e,r.x+32);
 // State assignment uses only observable current state; no reference labels.
 float memory=r.x[32+8+1]+r.x[32+16+1];float fast=r.x[2];float retr=r.x[32+8+4]+r.x[32+16+4];r.state=(abs(memory)<.35f||abs(fast)<.08f)?0:(memory*fast>0?1:(memory*retr>.6f?2:3));
 if(argc<=4||query){auto y=outcome(q,j);copy(y.begin(),y.end(),r.y);o.write((char*)&r,sizeof(r));++counts[r.state];++n;}if(native){last=t;lastmid=mid;}}
 i=j;}cerr<<"rows="<<n<<" states="<<counts[0]<<','<<counts[1]<<','<<counts[2]<<','<<counts[3]<<" max_virtual="<<e.max_size<<'\n';return o?0:4;}catch(exception&x){cerr<<x.what()<<'\n';return 5;}}
