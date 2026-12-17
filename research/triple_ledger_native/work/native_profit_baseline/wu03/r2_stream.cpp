#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <vector>
#include <deque>
#include <cstring>
using namespace std;
struct Q{int64_t t;int32_t b,a;}; static_assert(sizeof(Q)==16);
struct Anchor{int32_t f,kind;int64_t id;}; static_assert(sizeof(Anchor)==16);
constexpr int W=12,F=16,K=10,BL=32,L=4,EX=16,NF=W*F+EX+L*5;
constexpr int64_t windows[W]={500,1000,5000,15000,30000,45000,180000,420000,900000,1800000,3600000,14400000};
struct Ext{int bl,bh,al,ah;};
Ext combine(Ext x,Ext y){return {min(x.bl,y.bl),max(x.bh,y.bh),min(x.al,y.al),max(x.ah,y.ah)};}
Ext one(Q x){return {x.b,x.b,x.a,x.a};}
struct DC{int side=0,ext=0,pivot=0,turns=0;int64_t when=0;};
struct Row{int64_t id,t,decision_t;int32_t f,kind,complete,gap;float y[2][12],feature[NF];}; static_assert(sizeof(Row)==40+96+NF*4);
template<class T> vector<T> load(const char* p){ifstream in(p,ios::binary|ios::ate);if(!in)throw runtime_error(p);auto n=in.tellg();if(n%sizeof(T))throw runtime_error("size");vector<T> v(size_t(n)/sizeof(T));in.seekg(0);in.read((char*)v.data(),n);if(!in)throw runtime_error("read");return v;}
template<class T> void label(const T&q,int f,Row&r){auto t=q[f].t+30000;int j=f+1;int gap=0;for(int k=0;k<2;k++)for(auto &v:r.y[k])v=std::numeric_limits<float>::quiet_NaN();
 for(;j<(int)q.size()&&q[j].t<=t;j++){gap=max(gap,int(min<int64_t>(INT32_MAX,q[j].t-q[j-1].t)));for(int k=0;k<2;k++){auto*y=r.y[k];float mark=k?q[f].b-q[j].a-2:q[j].b-q[f].a-2; if(j==f+1){y[0]=y[3]=mark;y[1]=float(j);y[2]=q[j].t-q[f].t;y[4]=min(float(q[f].b-q[f].a-2),mark);y[5]=-1;y[6]=y[7]=y[8]=y[9]=y[11]=0;}if(mark>y[0]){y[0]=mark;y[1]=float(j);y[2]=q[j].t-q[f].t;y[4]=min(float(q[f].b-q[f].a-2),min(y[3],mark));}y[3]=min(y[3],mark);y[11]=max(y[11],y[0]-mark);if(mark>0){if(y[5]<0)y[5]=q[j].t-q[f].t;y[7]++;int64_t dwell=max<int64_t>(0,min(t,j+1<(int)q.size()?q[j+1].t:q[j].t)-q[j].t);y[6]+=dwell;float last=j==f+1?-1:y[10];if(last<=0)y[8]++;}y[10]=mark;}}
 r.complete=j<(int)q.size()&&j>f+1;r.gap=gap;if(j<(int)q.size())r.gap=max(gap,int(min<int64_t>(INT32_MAX,q[j].t-q[j-1].t))); // witness strictly after deadline
 // second pass for longest episode (first pass already retained all other path evidence)
 for(int k=0;k<2;k++){float run=0;for(int i=f+1;i<j;i++){int mark=k?q[f].b-q[i].a-2:q[i].b-q[f].a-2;if(mark>0){run+=max<int64_t>(0,min(t,i+1<(int)q.size()?q[i+1].t:q[i].t)-q[i].t);r.y[k][9]=max(r.y[k][9],run);}else run=0;}}
}

struct Span {const Q* p;int n;size_t size()const{return n;}const Q&operator[](size_t i)const{return p[i];}};
struct Stream {
 int previous=-1,base=0;int b0=0,a0=0;int64_t bucket=-1;array<int,W>left{};array<DC,L>dc{};deque<array<double,K>> p;
 vector<vector<Ext>> sparse;Ext partial{INT32_MAX,INT32_MIN,INT32_MAX,INT32_MIN};deque<int>pending;deque<Row>matured;
 float hist[NF]{};
 Ext get_range(const Q*q,int l,int r){
  Ext e{INT32_MAX,INT32_MIN,INT32_MAX,INT32_MIN};
  while(l<=r&&l%BL)e=combine(e,one(q[l++]));
  while(l<=r&&(r+1)%BL)e=combine(e,one(q[r--]));
  if(l<=r){int x=l/BL,y=r/BL,c=y-x+1,k=31-__builtin_clz(unsigned(c));e=combine(e,combine(sparse[k][x],sparse[k][y-(1<<k)+1]));}
  return e;
 }
 void tick(const Q* q,int i){
  if(i==0){b0=q[0].b;a0=q[0].a;}
  array<double,K> v{};if(i)v=p.back();v[7]+=q[i].a-q[i].b;
  if(i){double db=q[i].b-q[i-1].b,da=q[i].a-q[i-1].a;v[db>=0?0:1]+=db*db;v[da>=0?2:3]+=da*da;v[4]+=abs(db);v[5]+=abs(da);v[6]+=(double(q[i-1].b-b0)*da-double(q[i-1].a-a0)*db);v[8]+=db*da;v[9]+=db-da;}
  p.push_back(v);partial=combine(partial,one(q[i]));if((i+1)%BL==0){
   if(sparse.empty())sparse.emplace_back();sparse[0].push_back(partial);partial={INT32_MAX,INT32_MIN,INT32_MAX,INT32_MIN};
   int blocks=sparse[0].size();for(int k=1;(1<<k)<=blocks;k++){if(int(sparse.size())<=k)sparse.emplace_back();int j=blocks-(1<<k),span=1<<(k-1);sparse[k].push_back(combine(sparse[k-1][j],sparse[k-1][j+span]));}
  }
  constexpr int th[L]={20,50,100,200};int m=(q[i].a+q[i].b)/2;
  for(int k=0;k<L;k++){auto &s=dc[k];if(!s.side){if(!s.ext)s.ext=m,s.pivot=m,s.when=q[i].t;if(m-s.pivot>=th[k])s.side=1,s.ext=m;else if(s.pivot-m>=th[k])s.side=-1,s.ext=m;}else if(s.side==1){if(m>s.ext)s.ext=m;else if(s.ext-m>=th[k])s.side=-1,s.pivot=s.ext,s.ext=m,s.when=q[i].t,s.turns++;}else{if(m<s.ext)s.ext=m;else if(m-s.ext>=th[k])s.side=1,s.pivot=s.ext,s.ext=m,s.when=q[i].t,s.turns++;}}
  // Original kind-1 probe schedule: first quote of 30s clock bucket selects
  // next received quote as its fill, never before that quote physically exists.
  if(i){int64_t z=q[i-1].t/30000;if(z!=bucket){pending.push_back(i);bucket=z;}}
  while(!pending.empty()&&q[i].t>q[pending.front()].t+30000){int f=pending.front();pending.pop_front();Row r{};r.f=f;r.t=q[f].t;r.decision_t=q[f-1].t;label(Span{q,i+1},f,r);if(r.complete)matured.push_back(r);}
  while(!matured.empty()&&matured.front().t<q[i].t-120000)matured.pop_front();
 }
 int advance(const Q*q,int n,float*out){
  if(!q||!out||n<1||n-1<previous)return 0;
  int d=n-1;if(d==previous){copy(hist,hist+NF,out);return 1;}
  for(int i=previous+1;i<=d;i++)tick(q,i);previous=d;
  auto range=[&](int l,int r){return get_range(q,l,r);};
for(int k=0;k<W;k++){int &l=left[k];while(l<d&&q[l].t<q[d].t-windows[k])l++;auto e=range(l,d);array<double,K> v{};for(int j=0;j<K;j++)v[j]=p[d-base][j]-p[l-base][j];double db=q[d].b-q[l].b,da=q[d].a-q[l].a;double area=v[6]-double(q[l].b-b0)*da+double(q[l].a-a0)*db;double den=1+sqrt(v[0]+v[1]+v[2]+v[3]);float *h=hist+k*F;h[0]=db;h[1]=da;h[2]=log1p(v[0]);h[3]=log1p(v[1]);h[4]=log1p(v[2]);h[5]=log1p(v[3]);h[6]=db/(1+v[4]);h[7]=da/(1+v[5]);h[8]=float(q[d].b-e.bl)/max(1,e.bh-e.bl);h[9]=float(q[d].a-e.al)/max(1,e.ah-e.al);h[10]=log1p(d-l);h[11]=(v[7]+q[l].a-q[l].b)/(d-l+1);h[12]=area/(den*den);h[13]=v[8]/(den*den);h[14]=log1p(e.bh-e.bl);h[15]=double(q[d].t-q[l].t)/windows[k];}
 int o=W*F;for(int k=0;k<L;k++){auto s=dc[k];hist[o++]=s.side;hist[o++]=(q[d].a+q[d].b)/2-s.pivot;hist[o++]=(q[d].a+q[d].b)/2-s.ext;hist[o++]=log1p(max<int64_t>(0,q[d].t-s.when));hist[o++]=log1p(s.turns);}
 double sum[2]{},win[2]{},fast[2]{},persist[2]{},exclusive[2]{},cnt=0;for(size_t i=0;i<matured.size();i++){auto &z=matured[i];if(!z.complete||z.gap>2000)continue;cnt++;for(int k=0;k<2;k++){sum[k]+=z.y[k][0];win[k]+=z.y[k][0]>0;fast[k]+=z.y[k][5]>=0&&z.y[k][5]<=5000;persist[k]+=z.y[k][6];exclusive[k]+=z.y[k][0]>0&&z.y[1-k][0]<=0;}}hist[o++]=cnt;for(int k=0;k<2;k++){hist[o++]=sum[k]/max(1.,cnt);hist[o++]=win[k]/max(1.,cnt);hist[o++]=fast[k]/max(1.,cnt);hist[o++]=persist[k]/max(1.,cnt);hist[o++]=exclusive[k]/max(1.,cnt);}double angle=6.283185307179586*(q[d].t%86400000)/86400000.;hist[o++]=sin(angle);hist[o++]=cos(angle);hist[o++]=q[d].a-q[d].b;hist[o++]=log1p(max<int64_t>(0,q[d].t-q[max(0,d-1)].t));hist[o++]=double((q[d].t/86400000+4)%7);if(o!=NF)return 9;

  while(base<left[W-1]){p.pop_front();base++;}
  copy(hist,hist+NF,out);return 1;
 }
};
extern "C" void* r2_create(){return new Stream;}
extern "C" void r2_free(void*p){delete static_cast<Stream*>(p);}
extern "C" int r2_next(void*p,const Q*q,int n,float*out){try{return static_cast<Stream*>(p)->advance(q,n,out);}catch(...){return -1;}}
extern "C" int r2_label_view(const Q*q,int n,int f,float*out,int32_t*meta){if(!q||!out||!meta||f<0||f>=n)return 0;Row r{};label(Span{q,n},f,r);copy(&r.y[0][0],&r.y[0][0]+24,out);meta[0]=r.complete;meta[1]=r.gap;return 1;}
