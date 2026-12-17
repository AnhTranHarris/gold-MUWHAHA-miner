#pragma once
// Full source-native training evidence. This is a stable serialization of the
// ORIGINAL learner Outcome, not a replacement target, score or fitted policy.
// Includes original maturity, path extrema, persistence, execution witnesses,
// selected-side and unique-positive/negative semantics, separately for 3 books.
namespace hgtrain {
using Evidence=std::array<int64_t,36>;
struct PairClock {int64_t decision=-1,fill=-1,source=-1,cutoff=-1;int64_t entry_time=0,before_both_outcomes=0,before_both_exits=0;};
inline Evidence pack(const hg3::Outcome&o,int book,int side,int horizon,const hg41::Actual&a,int64_t cutoff){
 Evidence r{};r[0]=a.id;r[1]=a.fill;r[2]=a.ms;r[3]=cutoff;r[4]=book;r[5]=side;r[6]=horizon;r[7]=o.available;r[8]=o.ordinal;r[9]=o.cash;r[10]=o.exit;r[11]=o.first;r[12]=o.units;r[13]=o.unique;r[14]=o.positive;r[15]=o.negative;
 for(int i=0;i<8;i++)r[16+i]=o.persistence[i];for(int i=0;i<4;i++){r[24+i]=o.latency_ordinal[i];r[28+i]=o.latency_cash[i];r[32+i]=o.latency_valid[i];}return r;
}
inline bool aligned(const hg41::Ledger&d,const maxloss::Ledger&l,size_t i){if(i>=d.size()||i>=l.size())return false;const auto&a=d.actual[i];const auto&b=l.anchor_at(i);return a.id==b.id&&a.fill==b.fill&&a.ms==b.ms&&a.side==b.side&&a.units==b.units&&a.bid==b.bid&&a.ask==b.ask;}
inline Evidence get(const hg41::Ledger&d,const maxloss::Ledger&l,size_t i,int book,int side,int horizon,int64_t cutoff){
 if(!aligned(d,l,i)||book<0||book>=3||side<0||side>=2||horizon<0||horizon>=3||cutoff>d.last||cutoff>l.last)throw std::invalid_argument("training evidence frontier or identity");
 const auto&a=d.actual[i];hg3::Outcome o;
 if(book==hg3::ACTUAL&&horizon==0)o=hg3::actual_outcome(a,side,cutoff);
 if(book==hg3::PROFIT&&horizon>0)o=hg3::virtual_outcome(d.perfect[i],side,horizon,cutoff,false);
 if(book==hg3::LOSS&&horizon>0)o=hg3::virtual_outcome(l.virtual_at(i),side,horizon,cutoff,true);
 return pack(o,book,side,horizon,a,cutoff);
}
}
