#include "../operational_retirement/receipt_sink.hpp"
#pragma once
#include "../native_protection/protection.hpp"
// Preserve the parent immutable mathematical bank; the new lane owns only event state.
struct SharedProtection {
 struct Memo{int i=-1,f=-1,s=-1,j=-1,ev=-1;float x[125]{},out[65]{};};Memo memo;SharedProtection* primary;size_t reuse=0;

 const Q*q;ProtectionBank&bank;op_sink::ReceiptSink trace;deque<int> fills;int id=-1,prev=0,peak=0,first=-1,relmark=0,last=-1;bool reclaimed=false,dead=false;unsigned used=0;float pre[18]{};
 size_t calls=0,side_calls[2]{},entry_calls=0;int kind_count[8]{};
 SharedProtection(const Q*q,ProtectionBank&b,const string&o,SharedProtection* owner=nullptr):primary(owner),q(q),bank(b),trace(o+".plerci",ios::binary){}
 static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
 void issue(int f){while(!fills.empty()&&q[f-1].t-q[fills.front()].t>30000)fills.pop_front();fills.push_back(f);}
 static int callback(void*ctx,int i,int f,int s,int j,int*kind,float*out){return static_cast<SharedProtection*>(ctx)->update(i,f,s,j,kind,out);}
 int update(int i,int f,int s,int j,int*kind,float*out){
  if(j<=f)return 0;
  if(id!=i){id=i;last=f;prev=peak=cash(q,f,f,s);first=-1;relmark=0;reclaimed=dead=false;used=0;bank.pre(q,&f,1,pre);}
  if(dead||j<=last)return 0;
  int ev=-1;
  for(int k=last+1;k<=j;k++){
   if(q[k].t>=q[f].t+26500||q[k].t-q[k-1].t>2000){dead=true;return 0;}
   int v=cash(q,f,k,s);peak=max(peak,v);if(first>=0&&k>first&&v>=0)reclaimed=true;auto age=q[k].t-q[f].t;ev=-1;
   if(!(used&1)&&peak<25&&v<0&&age>=3000)ev=0;
   if(!(used&2)&&peak>=25&&v>=0&&peak-v>=max(10,int(ceil(.382*peak))))ev=1;
   if(!(used&4)&&peak>=25&&v<0){ev=2;first=k;relmark=v;}
   if(!(used&8)&&first>=0&&k>first&&v<0&&(v<=relmark-50||q[k].t-q[first].t>=2000))ev=3;
   if(!(used&16)&&first>=0&&reclaimed&&v<0&&k>first)ev=4;
   if(!(used&32)&&peak<25&&v<0&&age>=7000)ev=5;
   if(ev<0&&!(used&64)&&age>=500)ev=6;
   if(ev<0&&!(used&128)&&age>=1000)ev=7;
   if(ev>=0)used|=1u<<ev;
  }
  last=j;if(ev<0)return 0;
  // Original source produces the exact event feature row from the received prefix.
  auto&m=primary?primary->memo:memo;
  if(m.i==i&&m.f==f&&m.s==s&&m.j==j&&m.ev==ev){
   copy_n(m.out,65,out);int64_t meta[]={i,f,s,j,ev};trace.write((char*)meta,sizeof meta);trace.write((char*)m.x,125*sizeof(float));trace.write((char*)out,65*sizeof(float));++calls;++side_calls[s];++kind_count[ev];++reuse;*kind=ev;return 1;
  }
  int ord[8];fill_n(ord,8,-1);int8_t typ[8]{},sd=s;float raw[8*36]{},x[141]{};
  bank.events(q,j+1,&f,&sd,1,ord,typ,raw);int idx=0;while(idx<8&&ord[idx]!=j)idx++;
  if(idx==8||typ[idx]!=ev)throw runtime_error("native shock landmark disagreement");
  copy_n(raw+idx*36,36,x);int off[2]={0,1};bank.geometry(q,j+1,&f,&sd,1,off,&j,x+36);
  auto end=lower_bound(fills.begin(),fills.end(),j);for(int k=0;k<4;k++){int w[]={1000,3000,7000,14000};auto b=lower_bound(fills.begin(),end,q[j].t-w[k],[&](int i,int64_t t){return q[i].t<t;});x[60+k]=end-b;}
  x[64]=end==fills.begin()?30.f:float(min(30.,(q[j].t-q[*(end-1)].t)*.001));
  copy_n(pre,18,x+65);bank.sequence(q,&f,&sd,1,off,&j,x+83);bank.forecast(x,ev,s,out);m.i=i;m.f=f;m.s=s;m.j=j;m.ev=ev;copy_n(x,125,m.x);copy_n(out,65,m.out);
  int64_t meta[]={i,f,s,j,ev};trace.write((char*)meta,sizeof meta);trace.write((char*)x,125*sizeof(float));trace.write((char*)out,65*sizeof(float));++calls;++side_calls[s];++kind_count[ev];*kind=ev;return 1;
 }
};
