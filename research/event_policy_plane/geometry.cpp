// Shared R1/R2 chronological bid/ask feature state. Original 228 coordinate
// order and arithmetic. Only bounded rolling tape statistics are retained.
// Legacy 4h compatibility mode used exclusively for parity qualification.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <cstring>
#include <limits>
#include <stdexcept>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int W=12,F=16,K=10,L=4,N=228;
constexpr int64_t win[W]={500,1000,5000,15000,30000,45000,180000,420000,900000,1800000,3600000,14400000};
struct Row{int i;Q q;array<double,K> p;};
struct DC{int side=0,ext=0,pivot=0,turns=0;int64_t when=0;};
struct Label{float y[2][12];int complete=0,gap=0;};
static Label label(const Q*q,int n,int f){
 Label r{};auto t=q[f].t+30000;int j=f+1,gap=0;for(auto &s:r.y)for(auto &v:s)v=numeric_limits<float>::quiet_NaN();
 for(;j<n&&q[j].t<=t;j++){gap=max(gap,int(min<int64_t>(INT32_MAX,q[j].t-q[j-1].t)));for(int k=0;k<2;k++){auto*y=r.y[k];float mark=k?q[f].b-q[j].a-2:q[j].b-q[f].a-2;if(j==f+1){y[0]=y[3]=mark;y[1]=float(j);y[2]=q[j].t-q[f].t;y[4]=min(float(q[f].b-q[f].a-2),mark);y[5]=-1;y[6]=y[7]=y[8]=y[9]=y[11]=0;}if(mark>y[0]){y[0]=mark;y[1]=float(j);y[2]=q[j].t-q[f].t;y[4]=min(float(q[f].b-q[f].a-2),min(y[3],mark));}y[3]=min(y[3],mark);y[11]=max(y[11],y[0]-mark);if(mark>0){if(y[5]<0)y[5]=q[j].t-q[f].t;y[7]++;int64_t dwell=max<int64_t>(0,min(t,j+1<n?q[j+1].t:q[j].t)-q[j].t);y[6]+=dwell;float last=j==f+1?-1:y[10];if(last<=0)y[8]++;}y[10]=mark;}}
 r.complete=j<n&&j>f+1;r.gap=gap;if(j<n)r.gap=max(gap,int(min<int64_t>(INT32_MAX,q[j].t-q[j-1].t)));
 for(int k=0;k<2;k++){float run=0;for(int i=f+1;i<j;i++){int mark=k?q[f].b-q[i].a-2:q[i].b-q[f].a-2;if(mark>0){run+=max<int64_t>(0,min(t,i+1<n?q[i+1].t:q[i].t)-q[i].t);r.y[k][9]=max(r.y[k][9],run);}else run=0;}}
 return r;
}
extern "C" int rolling_label(const Q*q,int n,int f,float*out,int32_t*meta){if(!q||!out||!meta||f<0||f>=n)return 0;auto r=label(q,n,f);copy_n(&r.y[0][0],24,out);meta[0]=r.complete;meta[1]=r.gap;return 1;}
struct Window{int left=0;deque<pair<int,int>> lo[2],hi[2];
 void feed(int i,Q q){int v[]={q.b,q.a};for(int s=0;s<2;s++){auto&l=lo[s];auto&h=hi[s];while(!l.empty()&&l.back().second>=v[s])l.pop_back();while(!h.empty()&&h.back().second<=v[s])h.pop_back();l.emplace_back(i,v[s]);h.emplace_back(i,v[s]);}}
 void expire(int l){left=l;for(int s=0;s<2;s++){while(lo[s].front().first<l)lo[s].pop_front();while(hi[s].front().first<l)hi[s].pop_front();}}
};
struct Evidence{int64_t t;array<double,11> x{};};
struct Engine{
 deque<Row> tape;array<Window,W> windows;array<DC,L> dc{};deque<int> pending;deque<Evidence> evidence;array<double,11> sums{};
 int done=0,b0=0,a0=0;int64_t bucket=-1;bool cap=false;uint64_t hits=0,updates=0,labels=0,peak=0,old_queries=0;
 int ci[3]{-1,-1,-1};float cache[3][N]{};
 int64_t horizon(int k)const{return cap?min<int64_t>(win[k],3600000):win[k];}
 const Row& at(int i)const{if(tape.empty()||i<tape.front().i||i>tape.back().i)throw runtime_error("rolling tape index");return tape[i-tape.front().i];}
 void maturity(const Q*q,int i){
  auto now=q[i].t;while(!pending.empty()&&q[pending.front()].t+30000<now){int f=pending.front();pending.pop_front();auto r=label(q,i+1,f);labels++;if(r.complete&&r.gap<=2000){Evidence e{};e.t=q[f].t;e.x[0]=1;for(int k=0;k<2;k++){int j=1+5*k;e.x[j]=r.y[k][0];e.x[j+1]=r.y[k][0]>0;e.x[j+2]=r.y[k][5]>=0&&r.y[k][5]<=5000;e.x[j+3]=r.y[k][6];e.x[j+4]=r.y[k][0]>0&&r.y[1-k][0]<=0;}if(e.t>=now-120000){evidence.push_back(e);for(int j=0;j<11;j++)sums[j]+=e.x[j];}}}
  while(!evidence.empty()&&evidence.front().t<now-120000){for(int j=0;j<11;j++)sums[j]-=evidence.front().x[j];evidence.pop_front();}
  if(i){int64_t b=q[i-1].t/30000;if(b!=bucket){pending.push_back(i);bucket=b;}}
 }
 void step(const Q*q,int i){
  Q z=q[i];Row r{i,z,{}};if(!i){b0=z.b;a0=z.a;}else{auto&prev=tape.back();r.p=prev.p;double db=z.b-prev.q.b,da=z.a-prev.q.a;r.p[db>=0?0:1]+=db*db;r.p[da>=0?2:3]+=da*da;r.p[4]+=abs(db);r.p[5]+=abs(da);r.p[6]+=double(prev.q.b-b0)*da-double(prev.q.a-a0)*db;r.p[8]+=db*da;r.p[9]+=db-da;}r.p[7]+=z.a-z.b;tape.push_back(r);
  for(int k=0;k<W;k++){auto&w=windows[k];w.feed(i,z);int l=w.left;while(l<i&&at(l).q.t<z.t-horizon(k))l++;w.expire(l);}
  // Directional changes are stateful market events, not old quote replays.
  constexpr int th[L]={20,50,100,200};int m=(z.a+z.b)/2;for(int k=0;k<L;k++){auto&s=dc[k];if(!s.side){if(!s.ext)s.ext=m,s.pivot=m,s.when=z.t;if(m-s.pivot>=th[k])s.side=1,s.ext=m;else if(s.pivot-m>=th[k])s.side=-1,s.ext=m;}else if(s.side==1){if(m>s.ext)s.ext=m;else if(s.ext-m>=th[k])s.side=-1,s.pivot=s.ext,s.ext=m,s.when=z.t,s.turns++;}else{if(m<s.ext)s.ext=m;else if(m-s.ext>=th[k])s.side=1,s.pivot=s.ext,s.ext=m,s.when=z.t,s.turns++;}}
  maturity(q,i);
  while(tape.front().i<windows[W-1].left)tape.pop_front();peak=max<uint64_t>(peak,tape.size());updates++;done=i+1;
 }
 void compute(const Q*q,int d,float*hist){
  auto&z=tape.back();for(int k=0;k<W;k++){auto&w=windows[k];auto&l=at(w.left);array<double,K>v{};for(int j=0;j<K;j++)v[j]=z.p[j]-l.p[j];double db=z.q.b-l.q.b,da=z.q.a-l.q.a;double area=v[6]-double(l.q.b-b0)*da+double(l.q.a-a0)*db;double den=1+sqrt(v[0]+v[1]+v[2]+v[3]);float*h=hist+16*k;
   h[0]=db;h[1]=da;h[2]=log1p(v[0]);h[3]=log1p(v[1]);h[4]=log1p(v[2]);h[5]=log1p(v[3]);h[6]=db/(1+v[4]);h[7]=da/(1+v[5]);h[8]=float(z.q.b-w.lo[0].front().second)/max(1,w.hi[0].front().second-w.lo[0].front().second);h[9]=float(z.q.a-w.lo[1].front().second)/max(1,w.hi[1].front().second-w.lo[1].front().second);h[10]=log1p(d-l.i);h[11]=(v[7]+l.q.a-l.q.b)/(d-l.i+1);h[12]=area/(den*den);h[13]=v[8]/(den*den);h[14]=log1p(w.hi[0].front().second-w.lo[0].front().second);h[15]=double(z.q.t-l.q.t)/win[k];
  }
  int o=W*F;for(auto&s:dc){hist[o++]=s.side;hist[o++]=(z.q.a+z.q.b)/2-s.pivot;hist[o++]=(z.q.a+z.q.b)/2-s.ext;hist[o++]=log1p(max<int64_t>(0,z.q.t-s.when));hist[o++]=log1p(s.turns);}
  hist[o++]=sums[0];for(int j=1;j<11;j++)hist[o++]=sums[j]/max(1.,sums[0]);double angle=6.283185307179586*(z.q.t%86400000)/86400000.;hist[o++]=sin(angle);hist[o++]=cos(angle);hist[o++]=z.q.a-z.q.b;hist[o++]=log1p(max<int64_t>(0,z.q.t-q[max(0,d-1)].t));hist[o++]=double((z.q.t/86400000+4)%7);
  if(o!=N)throw runtime_error("geometry width");
 }
 int read(const Q*q,int n,float*out,int width){if(n<1||!q||!out)return 0;int d=n-1;for(int k=0;k<3;k++)if(ci[k]==d){copy_n(cache[k],width,out);hits++;return 1;}if(d<done-1){old_queries++;return 0;}
  while(done<n){int i=done;step(q,i);if(i>=n-3){int k=i%3;compute(q,i,cache[k]);ci[k]=i;}}
  if(ci[d%3]!=d){compute(q,d,cache[d%3]);ci[d%3]=d;}copy_n(cache[d%3],width,out);return 1;}
};
static Engine engine;
extern "C" void rolling_config(int cap){engine=Engine{};engine.cap=cap;}
extern "C" int rolling_r1(const Q*q,int n,float*out){try{return n>=2&&engine.read(q,n,out,128);}catch(const exception&e){fprintf(stderr,"rolling R1 %s\n",e.what());return 0;}}
extern "C" int rolling_r2(const Q*q,int n,float*out){try{return engine.read(q,n,out,228);}catch(const exception&e){fprintf(stderr,"rolling R2 %s\n",e.what());return 0;}}
extern "C" uint64_t rolling_work(int k){switch(k){case 0:return engine.updates;case 1:return engine.hits;case 2:return engine.labels;case 3:return engine.peak;case 4:return engine.old_queries;default:return 0;}}
