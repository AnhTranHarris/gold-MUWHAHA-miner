"""Join the original active HoldBook and choose9 to a received native menu.
No new exit rule. Original input-array path retained as protected reference.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def sub(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError(a)
 s=s.replace(a,b)
sub('struct ReplayState {','''struct NativeHftMenu {
 int count,trend;int8_t fixed[4],action[70];float pred[210],score9[13],pred9[13];uint8_t mask9[13];
};
using NativeHftSource=int(*)(void*,int,int,int,int,int,NativeHftMenu*);
struct ReplayState {
 NativeHftSource hft_source=nullptr;void*hft_context=nullptr;
 int hft_off[2]{},hft_trend_placeholder=0;int8_t hft_actions[70]{},hft_trend[1]{};float hft_prediction[210]{};
''')
sub('int i=p.i;auto lo=j9+off9[i],hi=j9+off9[i+1];auto it=std::lower_bound(lo,hi,j);if(it==hi||*it!=j){diag[8]++;return 0;}int h=it-j9;diag[9]++;',
'''int i=p.i;NativeHftMenu live{};int h=0;const float *s9=score9,*p9=pred9;const uint8_t*m9=mask9;
 if(hft_source){int v=hft_source(hft_context,9,i,p.f,p.s,j,&live);if(v<0)throw std::logic_error("HFT09 source failure");if(!v){diag[8]++;return 0;}s9=live.score9;p9=live.pred9;m9=live.mask9;}
 else{auto lo=j9+off9[i],hi=j9+off9[i+1];auto it=std::lower_bound(lo,hi,j);if(it==hi||*it!=j){diag[8]++;return 0;}h=it-j9;}diag[9]++;''')
sub('if(!mask9[h*13+a])continue;double score=score9[h*13+a];','if(!m9[h*13+a])continue;double score=s9[h*13+a];')
sub('p.pred=pred9[h*13+ac];','p.pred=p9[h*13+ac];')
sub('while(p.row7<off7[i+1]&&j7[p.row7]<j)++p.row7;bool anchor=p.row7<off7[i+1]&&j7[p.row7]==j;',
'''bool anchor=false;int hrow=p.row7;const int8_t*fixed7=ch7;
   NativeHftMenu menu{};
   if(hft_source){int v=hft_source(hft_context,7,i,p.f,p.s,j,&menu);if(v<0)throw std::logic_error("HFT07 source failure");anchor=v>0;if(anchor){if(menu.count<0||menu.count>70)throw std::logic_error("HFT07 count");hft_off[0]=0;hft_off[1]=menu.count;hft_trend[0]=menu.trend;std::copy_n(menu.action,menu.count,hft_actions);std::copy_n(menu.pred,menu.count*3,hft_prediction);hrow=0;fixed7=menu.fixed;}}
   else{while(p.row7<off7[i+1]&&j7[p.row7]<j)++p.row7;anchor=p.row7<off7[i+1]&&j7[p.row7]==j;hrow=p.row7;}''')
sub('hold.choose(p,p.row7,j,q,old,ch7[p.row7*4+idx]):ch7[p.row7*4+idx]','hold.choose(p,hrow,j,q,old,fixed7[hrow*4+idx]):fixed7[hrow*4+idx]')
sub('hold.choose(p,p.row7,j,q,0,ch7[p.row7*4]):ch7[p.row7*4]','hold.choose(p,hrow,j,q,0,fixed7[hrow*4]):fixed7[hrow*4]')
# Retain original market sensing horizons; actual and corrective operational
# ledger state expire after 120s in the new live mode (legacy reference untouched).
# Original 180s window can only draw from present 120s evidence.
sub('extern "C" int hg_native_lifecycle_bind(','''extern "C" int hg_native_hft_bind(void*p,NativeHftSource source,void*context){
 if(!p||!source)return 0;std::lock_guard<std::mutex>lk(event_mutex);auto&v=*static_cast<ReplayState*>(p);
 if(v.next!=v.start_j||v.finalized||v.failed||v.hft_source)return 0;
 v.hft_source=source;v.hft_context=context;v.mode=2;v.hold.mode=3;v.hold.off=v.hft_off;v.hold.act=v.hft_actions;v.hold.trend=v.hft_trend;v.hold.pred=v.hft_prediction;return 1;
}
extern "C" int hg_native_lifecycle_bind(''')
sub('if(native_lifecycle_sink', 'if(native_lifecycle_sink') if False else None
# Clone is not supported for callback-bound native state.
sub('||static_cast<ReplayState*>(p)->native_lifecycle_sink)return nullptr;', '||static_cast<ReplayState*>(p)->native_lifecycle_sink||static_cast<ReplayState*>(p)->hft_source)return nullptr;')
# Expire operative H7 / H9 records even when no anchors arrive, but retain original 180s quote sensor.
sub('for(int j=next;j<limit;j++){','''for(int j=next;j<limit;j++){
  if(hft_source){auto now=q[j].t;for(auto*bs:{&hold.actual,&hold.correct})for(auto&b:*bs)while(!b.empty()&&now-b.front().t>120000)b.pop_front();for(auto*bs:{&actual,&correct})for(auto&b:*bs)while(!b.empty()&&now-b.front().t>120000)b.pop_front();}
''')
p.write_text(s)
