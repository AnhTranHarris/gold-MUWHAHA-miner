"""Generate direct projected-row C++ kernels from the existing exact native route loops."""
from pathlib import Path
import re,subprocess
D=Path(__file__).resolve().parent;A=D.parent.parent/'native_profit_baseline'
src=(A/'native_routes.cpp').read_text().split('extern "C" {')[0]
# Original equations and loop statement order are unchanged. Change the input
# accessors and replace old decision vectors with only unresolved selections.
header='''#include <deque>
#include <stdexcept>
#include <cstring>
struct Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};
struct Event{int64_t dt,t;int32_t f,valid,reason,native,y[2];};
static_assert(sizeof(Row)==112 && sizeof(Event)==40);
struct Inputs{
 const Row*r;const float*p,*a;int mode,kind,k;
 int base(int i)const{if(kind==10){if(k==14)return int8_t(a[244*i+122*mode+120]);auto b=int8_t(p[4*i+2*mode]);return b>=0?b:p[4*i+2*mode+1]>0;}
 auto b=p[10*i+5*mode];return b>=0?int8_t(b):p[10*i+5*mode+1]>0;}
 int parent(int i)const{return int8_t(kind==10?p[4*i+2*mode]:p[10*i+5*mode+4]);}
 const float*score(int i)const{return kind==10?a+244*i+122*mode+8*k:a+32*i+16*mode+5;}
 int dir(int i)const{return int8_t(a[32*i+16*mode+3]);}
 int code(int i,int h)const{return uint16_t(a[32*i+16*mode+12+h]);}
};
'''
pos=src.index('namespace v10');src=src[:pos]+header+src[pos:]
src=src.replace('vector<int8_t>out;','deque<pair<int,int>> pending;')
def replace_fn(src,name,signature,fn):
 start=src.index(name);end=src.index('\n}',start) if name.startswith('int step') else src.index('\n}',start) if name.startswith('int adaptive') else src.index('\n//',start)
 # closing namespace follows step/adaptive; admission precedes comment
 prev=src[start:end]; a=prev.index('{'); body=prev[a:]
 return src[:start]+signature+fn(body)+src[end:]
def map_access(b,kind):
 b=b.replace('auto&out=state->out;','auto&pending=state->pending;int out=-1;').replace('out.push_back(-1);','').replace('out[i]','out').replace('return out.back();','return out;')
 if kind==10:
  b=b.replace('while(j<i&&t[j]+32000<=dt[i]){if(out[j]>=0&&valid[j]){int a=out[j],b=y[2*j+1]>y[2*j];','while(!pending.empty()&&t_placeholder){j=pending.front().first;int a=pending.front().second;pending.pop_front();if(valid[j]){int b=y[2*j+1]>y[2*j];')
  # j is selected row's ordinal, not scan position.
  b=b.replace('t_placeholder','in.r[pending.front().first].t+32000<=in.r[i].dt').replace('}j++;}}','}}}')
  b=b.replace('out=s;count++;','out=s;count++;if(type>=5)pending.emplace_back(i,s);').replace('slots[k0]=t[i]+30000;count++;','slots[k0]=t[i]+30000;count++;if(type>=5)pending.emplace_back(i,s);')
  b=b.replace('x+stride*i','in.score(i)').replace('x[stride*j+2+a]','in.score(j)[2+a]')
 else:
  b=b.replace('while(j<i&&t[j]+32000<=dt[i]){int s=out[j];if(s>=0&&valid[j]){','while(!pending.empty()&&in.r[pending.front().first].t+32000<=in.r[i].dt){j=pending.front().first;int s=pending.front().second;pending.pop_front();if(valid[j]){').replace('}j++;}','}}')
  b=b.replace('out=s;count++;','out=s;count++;pending.emplace_back(i,s);')
  for old,new in [('win[stride*j+s]','in.score(j)[2+s]'),('cash[stride*j+s]','in.score(j)[4+s]'),('adv[stride*i]','in.score(i)[6]'),('score[stride*i+s]','in.score(i)[s]'),('code[4*j+h]','in.code(j,h)'),('code[4*i+h]','in.code(i,h)')]:b=b.replace(old,new)
 for old,new in [('group[5*j+1+h]','in.r[j].g[1+h]'),('group[5*i+1+h]','in.r[i].g[1+h]'),('base[i]','in.base(i)'),('parent[i]','in.parent(i)'),('valid[j]','in.r[j].valid'),('dt[0]','in.r[0].dt'),('dt[i]','in.r[i].dt'),('t[i]','in.r[i].t')]:b=b.replace(old,new)
 b=re.sub(r'y\[2\*j(?:\+([^\]]+))?\]',lambda m:'in.r[j].y['+(m.group(1) or '0')+']',b)
 return b
src=replace_fn(src,'int step(State*state', 'int step(State*state,int n,const Inputs&in,double threshold,int type)',lambda b:map_access(b,10))
src=replace_fn(src,'int admission(Admission*state','int admission(Admission*state,int n,const Inputs&in,double threshold)',lambda b:b.replace('dt[i]','in.r[i].dt').replace('t[i]','in.r[i].t').replace('side[i]','in.dir(i)').replace('score[stride*i+s]','in.score(i)[s]'))
src=replace_fn(src,'int adaptive(State*state','int adaptive(State*state,int n,const Inputs&in,double threshold,double flip,int matched)',lambda b:map_access(b,11))
src+=r'''
struct Merge {
 array<int64_t,3> slot{-1,-1,-1}; double pressure=0;int64_t last=0;
 int step(int64_t dt,int64_t t,int s,float score,double th,bool native,int k,double penalty){
  double sc=score;
  if(k>=5){
   if(last)pressure*=exp(-max(0.,double(dt-last))/30000.);last=dt;
   if(native&&sc>=th)pressure+=1.;
   int j=-1,free=0;for(int u=0;u<3;u++)if(slot[u]<dt){if(j<0)j=u;free++;}
   if(!native)sc-=penalty*(3-free)/2.*min(1.,pressure/3.);
   if(j<0||sc<th)return -1;if(t-dt>2000){slot[j]=dt+2000;return -1;}slot[j]=t+30000;return s;
  }
  int j=0;while(j<3&&slot[j]>=dt)j++;if(j==3||sc<th)return -1;if(t-dt>2000){slot[j]=dt+2000;return -1;}slot[j]=t+30000;return s;
 }
};
struct B10 {array<array<v10::State,15>,2> lanes;};
struct B11 {array<array<v11::Admission,2>,2> admissions;array<array<v11::State,2>,2> adapt;};
struct BUnion {array<array<Merge,7>,2> lanes;int i=0,j=0;};
template<class State,class Call> int evaluate(State&st,int n,int committed,Call call){
 if(st.done>committed||committed>n-1)return -10;
 for(int i=st.done+1;i<=committed;i++){int v=call(st,i);if(v< -1)return v;}
 auto shadow=st;int v=-1;for(int i=committed+1;i<=n;i++){v=call(shadow,i);if(v< -1)return v;}return v;
}
extern "C" {
void* tl_create(int kind){if(kind==10)return new B10();if(kind==11)return new B11();if(kind==12)return new BUnion();return nullptr;}
void tl_free(void*h,int kind){if(kind==10)delete static_cast<B10*>(h);if(kind==11)delete static_cast<B11*>(h);if(kind==12)delete static_cast<BUnion*>(h);}
int tl_route10(void*h,int n,int committed,const Row*r,const float*p,const float*a,const double*th,double*out){
 const int types[15]={0,1,2,3,4,5,6,7,5,0,4,0,5,5,0};
 auto&b=*static_cast<B10*>(h);for(int m=0;m<2;m++){
  const double*t=th+19*m;Inputs in{r,p,a,m,10,0};double*o=out+17*m;
  for(int k=0;k<15;k++){in.k=k;int v=evaluate(b.lanes[m][k],n,committed,[&](auto&s,int q){return v10::step(&s,q,in,t[k==14?18:k],types[k]);});if(v< -1)return 0;o[k==14?16:k]=v;}
  const float*z=a+244*(n-1)+122*m;int parent=in.parent(n-1);o[14]=parent>=0?int8_t(z[120]):-1;o[15]=parent>=0?int8_t(z[121]):-1;
 }return 1;
}
int tl_route11(void*h,int n,int committed,const Row*r,const float*p,const float*a,const double*th,double*out){
 auto&b=*static_cast<B11*>(h);for(int m=0;m<2;m++){
  const double*t=th+16*m;Inputs in{r,p,a,m,11,0};double*o=out+9*m;const float*z=a+32*(n-1)+16*m;
  for(int k=0;k<5;k++)o[k]=in.parent(n-1)>=0?int8_t(z[k]):-1;
  for(int k=0;k<2;k++){int v=evaluate(b.admissions[m][k],n,committed,[&](auto&s,int q){return v11::admission(&s,q,in,t[10+k]);});if(v< -1)return 0;o[5+k]=v;}
  for(int k=0;k<2;k++){int v=evaluate(b.adapt[m][k],n,committed,[&](auto&s,int q){return v11::adaptive(&s,q,in,t[12+k],t[14+k],k==0);});if(v< -1)return 0;o[7+k]=v;}
 }return 1;
}
int tl_union(void*h,int n,int e,int cn,int ce,int kind,const Row*r,const Event*er,const float*p,const float*a,const double*th,const double*nth,int32_t*out){
 auto&b=*static_cast<BUnion*>(h);if(b.i>cn||b.j>ce||cn>n||ce>e||(kind==0?n==0:e==0))return 0;
 auto advance=[&](BUnion&s,int nn,int ne,int32_t*o){
  while(s.i<nn||s.j<ne){bool native=s.j==ne||(s.i<nn&&r[s.i].f<=er[s.j].f);int i=native?s.i++:s.j++;
   auto dt=native?r[i].dt:er[i].dt;auto t=native?r[i].t:er[i].t;
   for(int m=0;m<2;m++)for(int k=0;k<7;k++){int side;float sc;double threshold,penalty=k==6?th[12*m+11]:0;
    if(native){auto*z=p+8*i+4*m;side=int8_t(z[0]);if(side<0||side>1)throw runtime_error("native side");sc=z[2+side];threshold=k==0?INFINITY:nth[m];}
    else{auto*z=a+12*i+6*m;int j=k==3?2:k>=5?4:0;side=int8_t(z[j]);sc=z[j+1];int reason=er[i].reason;if(reason<1||reason>3)throw runtime_error("event reason");threshold=k<5?th[12*m+k]:th[12*m+5+3*(k-5)+reason-1];}
    int v=s.lanes[m][k].step(dt,t,side,sc,threshold,native,k,penalty);
    if(o&&native==(kind==0)&&i==(native?n-1:e-1))o[7*m+k]=v;
   }
  }
 };
 try{advance(b,cn,ce,nullptr);auto shadow=b;advance(shadow,n,e,out);return 1;}catch(...){return 0;}
}
}
'''
(D/'generated.cpp').write_text(src)
subprocess.run(['g++','-O2','-fno-fast-math','-ffp-contract=off','-std=c++17','-shared','-fPIC',str(D/'generated.cpp'),'-o',str(D/'native.so')],check=True)
