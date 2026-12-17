#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
struct Node{int f,l,r,missing;double v;};
struct Forest{vector<vector<Node>> trees;explicit Forest(const string&path){ifstream f(path);int cls,n;f>>cls>>n;if(cls!=1||n<=0)throw runtime_error("model header "+path);trees.resize(n);for(auto&tr:trees){int k;f>>k;tr.resize(k);for(auto&z:tr)f>>z.f>>z.l>>z.r>>z.missing>>z.v;}if(!f)throw runtime_error("model input "+path);}double score(const float*x)const{double s=0;for(auto&tr:trees){int k=0;while(tr[k].f>=0){auto&n=tr[k];float v=x[n.f];k=(isnan(v)?n.missing:v<=n.v)?n.l:n.r;}s+=tr[k].v;}return 1/(1+exp(-s));}};
struct Event{int64_t t,side;array<float,86>x;};static_assert(sizeof(Event)==360);
struct Scored{int64_t t,side;double base,alt,p0,p1;int32_t a0,a1;};static_assert(sizeof(Scored)==56);
struct Admission{int64_t ix,authority;};
template<class T> vector<T> read(const string&p){ifstream f(p,ios::binary|ios::ate);if(!f)throw runtime_error("open "+p);auto bytes=f.tellg();if(bytes<0||bytes%sizeof(T))throw runtime_error("bad file size");vector<T>a(size_t(bytes)/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),bytes))throw runtime_error("read");return a;}
template<class T> void write(const string&p,const vector<T>&v){ofstream f(p,ios::binary);f.write((const char*)v.data(),v.size()*sizeof(T));if(!f)throw runtime_error("write");}
vector<Scored> score(const vector<Event>& a,const string&dir){
 Forest base(dir+"/parent.txt"),pool(dir+"/pooled.txt");vector<Forest> exp,rank;for(int i=0;i<6;i++)exp.emplace_back(dir+"/expert"+to_string(i)+".txt");for(int k=0;k<2;k++)for(int i=-1;i<6;i++)rank.emplace_back(dir+"/rank"+to_string(k)+"_"+to_string(i)+".txt");vector<Scored> v(a.size());
 #pragma omp parallel for schedule(static)
 for(size_t j=0;j<a.size();j++){auto &e=a[j];auto &s=v[j];auto x=e.x.data();s.t=e.t;s.side=e.side;s.base=base.score(x);double p=pool.score(x),best=-1.;for(int i=0;i<6;i++)if(x[i]>0){double u=.65*exp[i].score(x)+.35*p;best=max(best,u);}s.alt=best;for(int k=0;k<2;k++){p=rank[k*7].score(x);best=-1.;int auth=-1;for(int i=0;i<6;i++)if(x[i]>0){double u=.6*rank[k*7+i+1].score(x)+.4*p;if(u>best){best=u;auth=i;}}double q=.55*best+.45*p;if(k==0){s.p0=q;s.a0=auth;}else{s.p1=q;s.a1=auth;}}}
 return v;}
vector<Admission> decode(const vector<Scored>&v,double threshold,double blend,double boost,double rearm,int64_t cd,double pen,double anchor){vector<Admission>o;o.reserve(v.size()/4);int64_t last=-1000000000000000000LL,minute=-1,prevside=0;int count=0;size_t i=0;while(i<v.size()){size_t j=i+1;auto now=v[i].t;if(i&&now<v[i-1].t)throw runtime_error("order");while(j<v.size()&&v[j].t==now)j++;if(now/60000!=minute){minute=now/60000;count=0;}size_t best=i;int ba=-1;double bu=-1e9;for(size_t k=i;k<j;k++){const auto&s=v[k];double p0=(count?rearm:1.)*s.p0, p1=boost*s.p1;int ai=p0>=p1?s.a0:s.a1;double prior=anchor*s.base+(1-anchor)*s.alt,u=(1-blend)*prior+blend*(p0+p1);if(count)u-=pen*exp(-(now-last)/3500.)*(prevside==s.side?1.:.5);if(u>bu){best=k;bu=u;ba=ai;}}if(bu>=threshold&&now-last>=cd){o.push_back({int64_t(best),ba});last=now;prevside=v[best].side;count++;}i=j;}return o;}
int main(int argc,char**argv){try{if(argc==5&&string(argv[1])=="score"){write(argv[4],score(read<Event>(argv[3]),argv[2]));return 0;}if(argc==11&&string(argv[1])=="decode"){write(argv[3],decode(read<Scored>(argv[2]),stod(argv[4]),stod(argv[5]),stod(argv[6]),stod(argv[7]),stoll(argv[8]),stod(argv[9]),stod(argv[10])));return 0;}return 2;}catch(const exception&e){cerr<<e.what()<<'\n';return 3;}}
