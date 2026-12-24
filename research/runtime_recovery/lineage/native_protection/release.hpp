#include "../operational_retirement/receipt_sink.hpp"
#pragma once
#include <queue>
#include <numeric>
#include <unordered_set>
#include <map>
// Native PLERCI-27 rescue/harm head, locally supported direct policy and the
// original V5 reserve-translation inference. Frozen support is indexed once,
// not reconstructed from historical trade dates or replayed opportunities.
struct ReleasePolicy {
 static constexpr int D=36,T=21;
 struct Head {unique_ptr<BModel> model;double constant=0;double eval(const float*x){return model?(*model)(x)[0]:constant;}};
 struct Direct {double c[D]{},sc[D]{};vector<double> z,y;vector<int64_t> g,day;int groups=0,n=0;};
 struct Analog {
  double c[T]{},sc[T]{};vector<double> z,y;vector<int64_t> g,day;vector<int> order;int n=0;
  void build(int lo,int hi,int depth){if(lo>=hi)return;int mid=(lo+hi)/2,ax=depth%T;auto cmp=[&](int a,int b){double x=z[size_t(a)*T+ax],y=z[size_t(b)*T+ax];return x<y||(x==y&&a<b);};nth_element(order.begin()+lo,order.begin()+mid,order.begin()+hi,cmp);build(lo,mid,depth+1);build(mid+1,hi,depth+1);}
  using Pair=pair<double,int>;
  void query(const double*x,int lo,int hi,int dp,int k,priority_queue<Pair>&heap)const{
   if(lo>=hi)return;int mid=(lo+hi)/2,a=order[mid],ax=dp%T;auto*p=z.data()+size_t(a)*T;double d=0;for(int j=0;j<T;j++){double v=x[j]-p[j];d+=v*v;}
   Pair v={d,a};if(int(heap.size())<k)heap.push(v);else if(v<heap.top()){heap.pop();heap.push(v);}
   double diff=x[ax]-p[ax];int l0=diff<=0?lo:mid+1,l1=diff<=0?mid:hi,r0=diff<=0?mid+1:lo,r1=diff<=0?hi:mid;
   query(x,l0,l1,dp+1,k,heap);if(int(heap.size())<k||diff*diff<=heap.top().first)query(x,r0,r1,dp+1,k,heap);
  }
 };
 vector<Head> cap[2],direct[2];Direct support[2];Analog analog[2][2];double tq[33]{};
 using Transport=int(*)(const int32_t*,const double*,int,const int64_t*,const int64_t*,const double*,int,double,double*);
 Transport transport;void*lib=nullptr;op_sink::ReceiptSink trace;int calls=0,accept[2]{},route[3]{};
 static inline thread_local ReleasePolicy* current=nullptr;
 ReleasePolicy(ProtectionBank&b,const string&root,const string&path,const string&out):trace(out+".release",ios::binary){
  ifstream f(path,ios::binary);char magic[8];ProtectionBank::read(f,magic,8);if(string(magic,8)!="RELEASE1")throw runtime_error("release bank");
  auto rd=[&](auto*p,size_t n){ProtectionBank::read(f,p,n);};
  for(int a=0;a<2;a++)for(int type=0;type<2;type++){
   int valid;rd(&valid,1);if(!valid)continue;auto&h=type?direct[a]:cap[a];h.resize(type?8:13);
   for(auto&m:h){int n;rd(&n,1);if(n<0||n>240)throw runtime_error("release path");string name(n,' ');if(n)rd(name.data(),n);rd(&m.constant,1);if(n)m.model=make_unique<BModel>(b.lgb,root+"/plerci_release/"+name);}
   if(type){auto&s=support[a];rd(s.c,D);rd(s.sc,D);rd(&s.n,1);if(s.n<1||s.n>100000)throw runtime_error("release support size");
    s.z.resize(size_t(s.n)*D);s.y.resize(size_t(s.n)*8);s.g.resize(s.n);s.day.resize(s.n);rd(s.z.data(),s.z.size());rd(s.y.data(),s.y.size());rd(s.g.data(),s.g.size());rd(s.day.data(),s.day.size());rd(&s.groups,1);}
  }
  rd(tq,33);for(auto&as:analog)for(auto&s:as){
   rd(&s.n,1);if(s.n<16||s.n>1000000)throw runtime_error("transport support size");rd(s.c,T);rd(s.sc,T);
   s.z.resize(size_t(s.n)*T);s.g.resize(s.n);s.day.resize(s.n);s.y.resize(size_t(s.n)*10);rd(s.z.data(),s.z.size());rd(s.g.data(),s.g.size());rd(s.day.data(),s.day.size());rd(s.y.data(),s.y.size());s.order.resize(s.n);iota(s.order.begin(),s.order.end(),0);s.build(0,s.n,0);}
  lib=ProtectionBank::load(root+"/protected_transport/native.so");transport=BModel::fn<Transport>(lib,"transport");
 }
 bool local(int a,const float*x)const{
  auto&s=support[a];if(s.groups<16)return false;double xx[D];for(int j=0;j<D;j++)xx[j]=(x[j]-s.c[j])/s.sc[j];
  vector<pair<double,int>> dist(s.n);for(int i=0;i<s.n;i++){double d=0;for(int j=0;j<D;j++){double v=xx[j]-s.z[size_t(i)*D+j];d+=min(100.,v*v);}dist[i]={d/D,i};}
  sort(dist.begin(),dist.end());unordered_set<int64_t>seen;map<int64_t,pair<double,int>>days;double y[8]{};int n=0;
  for(auto [d,i]:dist){if(!seen.insert(s.g[i]).second)continue;auto*p=s.y.data()+8LL*i;for(int j=0;j<8;j++)y[j]+=p[j];auto&ds=days[s.day[i]];ds.first+=p[7];ds.second++;if(++n==32)break;}
  int nd=days.size();if(n<16||nd<4)return false;double avg=0,var=0;for(auto&[k,v]:days)avg+=v.first/v.second;avg/=nd;
  for(auto&[k,v]:days){double d=v.first/v.second-avg;var+=d*d;}
  double lb=avg-tq[nd]*sqrt(var/(nd-1))/sqrt(nd);for(auto&v:y)v/=n;
  return lb>0&&y[0]>0&&y[2]>=-1e-9&&y[3]>=-1e-9&&y[5]<=1e-9&&y[6]<=1e-9;
 }
 int select(const double*x,int n){
  if(n!=60&&n!=45)throw runtime_error("release feature contract");int a=x[41]?1:0,s=int(x[0]);if(s<0||s>1)throw runtime_error("release side");++calls;
  constexpr int idx[D]={0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,18,19,20,21,22,23,24,25,26,27,31,32,33,34,35,38,39,41,42};
  float xx[D];for(int k=0;k<D;k++)xx[k]=x[idx[k]];double p[13]{};int route0=0;
  if(cap[a].size()==13){for(int k=0;k<13;k++)p[k]=cap[a][k].eval(xx);
   if(p[9]>p[10]&&p[6]>0&&p[1]>0&&p[2]>=-1e-9&&p[3]<=1e-9&&p[7]<=1e-9&&p[8]<=1e-9)route0=1;
   if(!route0&&direct[a].size()==8&&support[a].groups>=16){for(int k=0;k<8;k++)p[k]=direct[a][k].eval(xx);
    if(p[7]>0&&p[0]>0&&p[3]>=-1e-9&&p[5]<=1e-9&&p[6]<=1e-9&&local(a,xx))route0=2;}}
  if(!route0&&n==60){
   auto&b=analog[a][s];constexpr int cols[T]={1,2,3,4,5,6,11,12,18,19,20,21,23,24,26,45,46,50,51,55,56};double z[T];
   for(int j=0;j<T;j++)z[j]=(x[cols[j]]-b.c[j])/b.sc[j];int k=min(256,b.n);priority_queue<Analog::Pair>heap;b.query(z,0,b.n,0,k,heap);
   int32_t ix[256];double ds[256];for(int j=k-1;j>=0;j--){auto v=heap.top();heap.pop();ix[j]=v.second;ds[j]=sqrt(v.first)/sqrt(double(T));}
   double v[23]{};transport(ix,ds,k,b.g.data(),b.day.data(),b.y.data(),32,x[7],v);
   bool valid=v[20]>=16&&v[21]>=4&&v[22]<=2,risk=v[5]<=1e-9&&v[6]<=1e-9&&v[4]>=0&&v[8]<=1e-9;
   if(valid&&risk&&((v[2]>0&&v[3]>=0&&v[9]>=0)||(v[9]>0&&v[3]>0&&v[7]>0)))route0=3;
  }
  int res=route0?a+1:0;if(res){++accept[a];++route[route0-1];}int64_t meta[]={a+1,res,route0,n};trace.write((char*)meta,sizeof meta);trace.write((char*)x,n*sizeof(double));return res;
 }
 static int callback(const double*x,int n,int stage){if(!current)throw runtime_error("release context");return current->select(x,n);}
};
