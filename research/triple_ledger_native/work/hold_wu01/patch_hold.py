"""Add received-quote HFT forecast port to C42 without editing original decision procedures."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def put(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
put('struct ReplayState {','''// Caller supplies forecasts from the strictly received prefix through j.
using ForwardHft = int(*)(int,int,int,int,int,int8_t*,float*,int8_t*,int8_t*,float*,float*,uint8_t*);
struct ReplayState {
 ForwardHft forward_hft=nullptr;
 int64_t fh_count[4]{};
 int fh_off[2]{0,0}; int8_t fh_act[71]{},fh_trend[1]{},fh_fixed[4]{};
 float fh_pred[213]{},fh_score9[13]{},fh_pred9[13]{};uint8_t fh_mask9[13]{};
 int fn_h7(Position&p,int j,int prev,int fixed){ 
   if(!forward_hft)return hold.enabled()?hold.choose(p,p.row7,j,q,prev,fixed):fixed;
   const int *off=hold.off;const int8_t* act=hold.act,*trend=hold.trend;const float*pred=hold.pred;
   hold.off=fh_off;hold.act=fh_act;hold.trend=fh_trend;hold.pred=fh_pred;
   int a=hold.choose(p,0,j,q,prev,fixed);
   hold.off=off;hold.act=act;hold.trend=trend;hold.pred=pred;
   ++fh_count[2];return a;
 }
 int fn_menu(Position&p,int j,int family){
   int n=forward_hft(family,p.i,p.f,p.s,j,fh_act,fh_pred,fh_trend,fh_fixed,fh_score9,fh_pred9,fh_mask9);
   if(n< -1||n>71)throw std::runtime_error("received HFT source rejected event");
   if(n<0)return 0;
   if(family==7)fh_off[1]=n;
   ++fh_count[family==7?0:1];return 1;
 }
''')
put('auto choose9=[&](Position&p,int j,int mark){int i=p.i;auto lo=j9+off9[i],hi=j9+off9[i+1];auto it=std::lower_bound(lo,hi,j);if(it==hi||*it!=j){diag[8]++;return 0;}int h=it-j9;diag[9]++;',
'''auto choose9=[&](Position&p,int j,int mark){int i=p.i;int h=0;
  if(forward_hft){if(!fn_menu(p,j,9)){diag[8]++;return 0;}++fh_count[3];}
  else{auto lo=j9+off9[i],hi=j9+off9[i+1];auto it=std::lower_bound(lo,hi,j);if(it==hi||*it!=j){diag[8]++;return 0;}h=it-j9;}
  const auto* pscore=forward_hft?fh_score9:score9+13LL*h;
  const auto* ppred=forward_hft?fh_pred9:pred9+13LL*h;
  const auto* pmask=forward_hft?fh_mask9:mask9+13LL*h;diag[9]++;''')
put('if(!mask9[h*13+a])continue;double score=score9[h*13+a];','if(!pmask[a])continue;double score=pscore[a];')
put('p.pred=pred9[h*13+ac];','p.pred=ppred[ac];')
put('while(p.row7<off7[i+1]&&j7[p.row7]<j)++p.row7;bool anchor=p.row7<off7[i+1]&&j7[p.row7]==j;',
'''bool anchor=false;
   if(forward_hft){
     // Original HFT07 candidates: first observed quote, time bucket change, positive tier crossings.
     int age=int(now-q[p.f].t),prevage=int(q[j-1].t-q[p.f].t),prevmark=cash(q,p.f,j-1,p.s);
     auto bucket=[](int a){return a<4000?a/250:16+(a-4000)/500;};
     bool crossed=false;for(int v:{0,100,200,300,500})crossed|=(mark>=v&&prevmark<v);
     if(!p.gap&&mark>=49&&age<26250&&(j==p.f+1||bucket(age)!=bucket(prevage)||crossed))anchor=fn_menu(p,j,7);
   }else{while(p.row7<off7[i+1]&&j7[p.row7]<j)++p.row7;anchor=p.row7<off7[i+1]&&j7[p.row7]==j;}''')
put('(hold.enabled()?hold.choose(p,p.row7,j,q,old,ch7[p.row7*4+idx]):ch7[p.row7*4+idx])','fn_h7(p,j,old,forward_hft?fh_fixed[idx]:ch7[p.row7*4+idx])')
put('hold.enabled()?hold.choose(p,p.row7,j,q,0,ch7[p.row7*4]):ch7[p.row7*4]','fn_h7(p,j,0,forward_hft?fh_fixed[0]:ch7[p.row7*4])')
s+='''
extern "C" int hg_forward_hft_bind(void*p,ForwardHft cb){
 if(!p||!cb)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||!r.native_forward_schedule||r.forward_hft||!r.hold.enabled()||r.mode!=2)return 0;
 r.forward_hft=cb;return 1;
}
extern "C" int64_t hg_forward_hft_count(void*p,int k){
 return p&&k>=0&&k<4?static_cast<ReplayState*>(p)->fh_count[k]:-1;
}
'''
p.write_text(s)
