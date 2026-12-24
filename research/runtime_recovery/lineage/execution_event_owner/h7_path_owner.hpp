#pragma once
// Forward witness of the ORIGINAL ten first-hit thresholds and three executable
// latency alternatives. No chart history, no extrapolated quote, no changed tie rule.
// Q, cash, T7, H7, CUT, MAXAGE and GAP are declared by the inherited engine.
struct H7ForwardPath {
 int f=-1,s=-1,anchor=-1,last=-1;bool invalid=false,complete=false;
 int first[10];int64_t hit_time[10];int settled[10][3];int values[10][3];
 int result=-1,result_value=0,result_net=0;int next_threshold=0;uint16_t pending=0;uint8_t next_latency[10]{};
 void init(const Q*q,int fill,int side,int at){
  f=fill;s=side;anchor=at;last=at-1;invalid=complete=false;result=-1;next_threshold=0;pending=0;std::fill_n(next_latency,10,0);
  std::fill_n(first,10,-1);std::fill_n(hit_time,10,int64_t(-1));
  for(int k=0;k<10;k++){std::fill_n(settled[k],3,-1);std::fill_n(values[k],3,0);}
  receive(q,at);
 }
 void receive(const Q*q,int j){
  if(complete||invalid)return;
  if(j!=last+1||j<anchor)throw std::logic_error("H7 path chronology");
  last=j;
  if(j>f&&q[j].t-q[j-1].t>GAP){invalid=true;return;}
  int64_t age=q[j].t-q[f].t;
  if(age>=MAXAGE){complete=true;return;}
  if(!pending&&next_threshold==10)return;
  const int mark=cash(q,f,j,s);constexpr int latency[]={0,250,1000};
  // Ordered thresholds permit a monotone cursor. Only unresolved latency
  // arms receive each relevant quote; finished arms never poll again.
  unsigned work=pending;
  while(work){
   int k=__builtin_ctz(work);work&=work-1;
   auto&d=next_latency[k];
   while(d<3&&j>first[k]&&q[j].t>=hit_time[k]+latency[d]){settled[k][d]=j;values[k][d]=mark;++d;}
   if(d==3)pending&=~(1u<<k);
  }
  if(age<CUT)while(next_threshold<10&&mark>=T7[next_threshold/2]+15*(next_threshold%2)){
   const int k=next_threshold++;first[k]=j;hit_time[k]=q[j].t;pending|=1u<<k;
  }
 }
 int best(const Q*q,int net,int&value){
  if(invalid)return 0;
  if(!complete)throw std::logic_error("H7 witness delivered before maturity");
  if(result>=0){if(net!=result_net)throw std::logic_error("H7 independent economic witness");value=result_value;return result;}
  result_net=net;value=std::max(0,net);int acbest=0;const int age=int(q[anchor].t-q[f].t);
  for(int ac=1;ac<=70;ac++){
   const int k=(ac-1)/14,c=((ac-1)/7)%2,h=(ac-1)%7,idx=2*k+c,due=std::min(CUT,age+H7[h]);
   if(first[idx]<0||hit_time[idx]-q[f].t>=due)continue;
   int worst=INT32_MAX;bool ok=true;
   for(int d=0;d<3;d++){if(settled[idx][d]<0||values[idx][d]<T7[k]){ok=false;break;}worst=std::min(worst,values[idx][d]);}
   if(ok&&worst>value){value=worst;acbest=ac;}
  }
  result=acbest;result_value=value;return result;
 }
};
