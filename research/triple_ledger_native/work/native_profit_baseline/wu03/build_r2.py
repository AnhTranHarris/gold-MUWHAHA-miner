from pathlib import Path
import hashlib
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
p=W/'scan_r2_received.cpp';s=p.read_text()
# Keep the actual scanner's original definitions, label arithmetic and output
# expressions. Only change the collection lifetime and prefix traversal.
header=s[:s.index('extern "C" int aovl_r2_feature')]
header=header.replace('#include <vector>','#include <vector>\n#include <deque>\n#include <cstring>')
header=header.replace('void label(const vector<Q>&q,int f,Row&r)', 'template<class T> void label(const T&q,int f,Row&r)')
a=s.index('for(int k=0;k<W;k++){int &l=left[k]');b=s.index(' prev=Row{};',a)
emit=s[a:b]
emit=emit.replace('p[d][j]-p[l][j]','p[d-base][j]-p[l-base][j]').replace('for(size_t i=old;i<matured.size();i++)','for(size_t i=0;i<matured.size();i++)')
# original feature expressions are retained verbatim apart from prefix base
# and bounded matured-deque index; output is checked for exact parity.
body=r'''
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
'''
tail=r'''
  while(base<left[W-1]){p.pop_front();base++;}
  copy(hist,hist+NF,out);return 1;
 }
};
extern "C" void* r2_create(){return new Stream;}
extern "C" void r2_free(void*p){delete static_cast<Stream*>(p);}
extern "C" int r2_next(void*p,const Q*q,int n,float*out){try{return static_cast<Stream*>(p)->advance(q,n,out);}catch(...){return -1;}}
extern "C" int r2_label_view(const Q*q,int n,int f,float*out,int32_t*meta){if(!q||!out||!meta||f<0||f>=n)return 0;Row r{};label(Span{q,n},f,r);copy(&r.y[0][0],&r.y[0][0]+24,out);meta[0]=r.complete;meta[1]=r.gap;return 1;}
'''
(D/'r2_stream.cpp').write_text(header+body+emit+tail)
(D/'r2_source_pin.txt').write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  scan_r2_received.cpp\n')
