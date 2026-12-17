#pragma once
#include "dual_ledger.hpp"
namespace maxloss {
// Independent ledger instance. The original actual and perfect books are never modified.
// Internal values are in loss-severity coordinates; all exported cash is signed.
class Ledger final : private hg41::Ledger {
public:
 using hg41::Ledger::init;
 void grow_forward(size_t n){if(!enabled||n<by_id.size())throw std::logic_error("forward loss identity growth");by_id.resize(n,-1);}
 using hg41::Ledger::fill;
 using hg41::Ledger::size;
 using hg41::Ledger::view;
 using hg41::Ledger::last;
 using hg41::Ledger::last_ms;
 using hg41::Ledger::enabled;
 using hg41::Ledger::quote_count;
 using hg41::Ledger::max_pending;
 void settle(int id,int j,int64_t t,int net){hg41::Ledger::settle(id,j,t,-net);}
 // Original specialists consume this private severity-domain ledger; predictions
 // identify dangerous directions, NEVER a real trading instruction.
 const hg41::Ledger& learning_book()const{return *this;}
 const hg41::Virtual& virtual_at(size_t i)const{return perfect.at(i);}
 const hg41::Actual& anchor_at(size_t i)const{return actual.at(i);}
 // Original 23-column layout with actual cash and virtual extrema in signed cents.
 hg41::Row signed_row(size_t i)const{
   auto z=hg41::Ledger::row_at(i);
   if(z[6]>=0){z[8]=-z[8];z[9]=-z[9];}
   for(int s=0;s<2;++s){if(z[15+s]>=0)z[13+s]=-z[13+s];if(z[19+s]>=0)z[17+s]=-z[17+s];}
   return z;
 }
 // A unique negative worst outcome is a destructive teaching example.
 // Equal outcomes retain both witnesses but produce no arbitrary direction label.
 int worst_direction(size_t i,int64_t decision,bool strict=false)const{
   const auto&v=perfect.at(i);if(v.mature<0||v.mature>=decision||!(strict?v.strict_covered:v.covered))return -1;
   const auto&p=strict?v.strict_peak:v.peak;
   if(p[0]==p[1]||std::max(p[0],p[1])<=0)return -1;
   return p[1]>p[0];
 }
 void quote(int j,int64_t t,int64_t b,int64_t a){
  if(!enabled)return;
  if(j<=last||t<last_ms)throw std::logic_error("nonmonotone ledger quote");
  bool gap=last>=0&&t-last_ms>2000;last=j;last_ms=t;++quote_count;
  // Only the virtual book evolves here; the actual book is never revised by a virtual outcome.
  for(auto it=pending.begin();it!=pending.end();){auto&v=perfect[*it];if(gap)v.gap=1;
   if(t>v.ms+15000 && v.early_mature<0){v.early_mature=j;v.early_covered=!v.gap&&v.early_exit[0]>=0&&v.early_exit[1]>=0;}
   if(t>v.ms+30000){v.mature=j;v.mature_ms=t;v.covered=!v.gap&&v.exit[0]>=0&&v.exit[1]>=0;v.strict_covered=!v.gap&&v.strict_exit[0]>=0&&v.strict_exit[1]>=0;it=pending.erase(it);continue;}
   // Evaluate the original executable BUY and SELL paths independently.
   // The inherited peak/persistence learner operates on destructive severity,
   // not on a negated maximum-profit outcome or on swapped price quotes.
   const std::array<int64_t,2> signed_cash={b-v.ask-2,v.bid-a-2};
   std::array<int64_t,2> mark={-signed_cash[0],-signed_cash[1]};
   for(int s=0;s<2;++s){if(mark[s]>v.peak[s]){v.peak[s]=mark[s];v.exit[s]=j;}if(!v.gap&&j>=v.fill+2&&mark[s]>v.strict_peak[s]){v.strict_peak[s]=mark[s];v.strict_exit[s]=j;}if(!v.gap&&j>=v.fill+2){if(t<=v.ms+15000&&mark[s]>v.early_peak[s]){v.early_peak[s]=mark[s];v.early_exit[s]=j;}if(mark[s]>0&&v.first_positive[s]<0)v.first_positive[s]=j; if(t<=v.ms+15000){v.persistence[0][s].observe(int32_t(t-v.ms),int32_t(mark[s]));v.executable[0][s].observe(j,t,int32_t(mark[s]),v.persistence[0][s].first[1]>=0);} v.persistence[1][s].observe(int32_t(t-v.ms),int32_t(mark[s]));v.executable[1][s].observe(j,t,int32_t(mark[s]),v.persistence[1][s].first[1]>=0);}}
   ++it;
  }
 }
};
}
