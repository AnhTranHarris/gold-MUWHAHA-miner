#pragma once
// HFT07 mode-6 kernel: original fixed V4 thresholds, contextual windows,
// action menu and coefficients. In integrated replay, actual outcomes are
// confirmed V4 closures; corrective contracts use original 3-delay surface.
struct H7Record{int action,mark,age,trend,cash;float success;int64_t t;};
struct H7Pending{int f,s,anchor,action,trend,mark,net;int64_t closed;bool reached;};
struct HoldBook{
 std::array<std::deque<H7Record>,4> actual,correct;
 std::vector<H7Pending> pa,pc;
 int64_t stats[8]{};int mode=0;
 const int*off=nullptr; const int8_t*act=nullptr,*trend=nullptr;const float*pred=nullptr;
 bool enabled()const{return mode&&off&&act&&trend&&pred;}
 void close(const Position&p,int net,const Q*q,int j){if(!enabled()||p.hold_anchor<0)return;H7Pending a{p.f,p.s,p.hold_anchor,p.hold_act,p.hold_trend,p.hold_mark,net,q[j].t,p.hold_reached};if(!p.gap&&q[j].t-q[p.f].t<MAXAGE)pa.push_back(a);if(!p.gap&&q[j].t-q[p.f].t<MAXAGE)pc.push_back(a);}
 static int best(const Q*q,int j,const H7Pending&a,int&value){int64_t t0=q[a.f].t;int end=a.f;while(end+1<=j&&q[end+1].t-t0<MAXAGE&&q[end+1].t-q[end].t<=GAP)++end;if(end+1>j||q[end+1].t-t0<MAXAGE||q[end+1].t-q[end].t>GAP||a.anchor>end)return 0;
  int first[5][2];for(auto&r:first)for(int&v:r)v=-1;
  for(int u=a.anchor;u<=end&&q[u].t-t0<CUT;u++){int v=cash(q,a.f,u,a.s);for(int k=0;k<5;k++)for(int c=0;c<2;c++)if(first[k][c]<0&&v>=T7[k]+15*c)first[k][c]=u;}
  int acbest=0;value=std::max(0,a.net);const int delay[]={0,250,1000};int age=int(q[a.anchor].t-t0);
  for(int ac=1;ac<=70;ac++){int k=(ac-1)/14,c=((ac-1)/7)%2,h=(ac-1)%7;int due=std::min(CUT,age+H7[h]);int r=first[k][c];if(r<0||q[r].t-t0>=due)continue;int worst=INT32_MAX;bool ok=true;for(int d:delay){auto v=std::lower_bound(q+r+1,q+end+1,q[r].t+d,[](const Q&x,int64_t t){return x.t<t;});if(v==q+end+1){ok=false;break;}int c0=cash(q,a.f,int(v-q),a.s);if(c0<T7[k]){ok=false;break;}worst=std::min(worst,c0);}if(ok&&worst>value){value=worst;acbest=ac;}}
  return acbest;
 }
 void observe(const Q*q,int j){if(!enabled()||j==0)return;for(auto&a:pa){int g=2*a.s+(a.mark>0);float hit=a.action>0&&a.reached&&a.net>=t7(a.action);actual[g].push_back({a.action,a.mark,int(q[a.anchor].t-q[a.f].t),a.trend,a.net,hit,a.closed});++stats[0];}pa.clear();for(size_t k=0;k<pc.size();){auto&a=pc[k];if(q[j-1].t-q[a.f].t<MAXAGE){++k;continue;}int val=0,ac=best(q,j-1,a,val);if(ac){correct[2*a.s+(a.mark>0)].push_back({ac,a.mark,int(q[a.anchor].t-q[a.f].t),a.trend,val,1.f,q[j-1].t});++stats[1];}pc[k]=pc.back();pc.pop_back();}}
 int choose(Position&p,int h,int j,const Q*q,int prev,int fixed){int mark=cash(q,p.f,j,p.s),age=int(q[j].t-q[p.f].t),g=2*p.s+(mark>0);auto now=q[j].t;int tr=trend[h];if(p.hold_anchor<0){p.hold_anchor=j;p.hold_mark=mark;p.hold_trend=tr;}if(mark<50||age>=CUT-250)return 0;for(auto*book:{&actual[g],&correct[g]})while(!book->empty()&&now-book->front().t>180000)book->pop_front();
  p.coop_h7ord=j;p.coop_h7score=0;p.coop_h7prob=0;p.coop_h7adj=0;p.coop_h7bonus=0;
  int chosen[4]{};float best[4]={-1e9f,-1e9f,-1e9f,-1e9f};
  for(int r=off[h];r<off[h+1];r++){int a=act[r];if(t7(a)<=prev)continue;float sc=pred[3LL*r+(prev>0)],pr=pred[3LL*r+2];double adj=0,bonus=0;if(sc+.35001f>=.30f){for(int w=0;w<4;w++){double sw=0,sy=0,cw=0,cy=0;for(auto it=actual[g].rbegin();it!=actual[g].rend();++it){if(now-it->t>W[w])break;if(it->action!=a)continue;double wt=std::exp(-std::abs(it->mark-mark)/100.)*(it->trend==tr?1.:.25)*std::exp(-std::abs(it->age-age)/5000.);sw+=wt;sy+=wt*it->success;}if(sw){adj+=WT[w]*(sy-pr*sw)/(sw+8);++stats[2];}for(auto it=correct[g].rbegin();it!=correct[g].rend();++it){if(now-it->t>W[w])break;if(it->action!=a)continue;double wt=std::exp(-std::abs(it->mark-mark)/100.)*(it->trend==tr?1.:.25)*std::exp(-std::abs(it->age-age)/5000.);cw+=wt;cy+=wt*std::min(1.,it->cash/500.);}if(cw){bonus+=WT[w]*.10*cy/(cw+8);++stats[3];}}}
   for(int m=0;m<4;m++){float p0=std::clamp(float(pr+((m&1)?adj:0)),0.f,1.f),s0=sc+.25f*float((m&1)?adj:0)+float((m&2)?bonus:0);if(p0>=.35f&&s0>=.30f&&s0>best[m]){best[m]=s0;chosen[m]=a;if(m==mode){p.coop_h7score=s0;p.coop_h7prob=p0;p.coop_h7adj=adj;p.coop_h7bonus=bonus;}}}
  }
  ++stats[4];stats[5]+=chosen[3]!=chosen[2];stats[6]+=chosen[3]!=chosen[1];stats[7]+=chosen[0]!=fixed;
  int a=chosen[mode];if(a){p.hold_anchor=j;p.hold_act=a;p.hold_reached=false;p.hold_trend=tr;p.hold_mark=mark;}return a;
 }
};
