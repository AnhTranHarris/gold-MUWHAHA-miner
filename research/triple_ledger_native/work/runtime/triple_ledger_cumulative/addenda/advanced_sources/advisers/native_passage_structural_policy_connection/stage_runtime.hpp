#pragma once
// Original V19 feature arithmetic is included verbatim by build.py. This
// observer receives actual quotes, not future label or fill-eligibility arrays.
namespace hgstage19 {
#include "stage_math.inc"
#include "event_math.inc"
struct Origin {int32_t decision,pop,parent0,parent1;};
struct Event {int64_t ordinal=-1, confirmed=-1; int32_t eligible=-1, reserved=0; float x[72]{}; float forecast[24]{}; uint8_t valid[24]{}; float hazard[72]{},duration[60]{}; int32_t renewal=-1,duration_valid=0; float renewal_forecast[28]{}; int32_t renewal_valid=0,pad=0; float regime[84]{},v20_forecast[12]{}; uint8_t v20_valid[12]{}; int32_t regime_valid=0; float morph[96]{},v21_forecast[8]{}; int32_t v21_valid=0,pad21=0;};
using Predict=int(*)(int,int,int64_t,int64_t,int,int,int,const float*,const float*,float*,uint8_t*,const float*,const float*,float*,uint8_t*,const float*,const float*,float*,int32_t*);
struct PolicyEvent {int64_t ordinal=-1;int8_t side[2][34]{};uint8_t valid[2][34]{};float priority[2][2]{},renewal_gate[2]{},renewal_score[3][2]{};};
static_assert(sizeof(PolicyEvent)==192);
using Action=int(*)(int,int,int64_t,int64_t,int64_t,int,int,const Event*,PolicyEvent*);
struct Candidate {Origin origin{};Q first{};int gap_epoch=0;std::array<Event,3> event{};std::array<PolicyEvent,3> policy{};};
class Observer {
 std::array<Bar,5> bar{Bar(5000),Bar(30000),Bar(60000),Bar(300000),Bar(900000)};
 std::array<Flow,3> flow{Flow(8),Flow(32),Flow(128)};
 Hazard hazard; Duration duration; Renewal renewal; std::vector<Q> quotes; std::array<W,6> regime{W(30000),W(180000),W(900000),W(1800000),W(3600000),W(14400000)}; std::vector<float> table; int current_renewal=-1;
 std::vector<Candidate> rows; std::array<std::deque<size_t>,2> pending;std::vector<std::pair<size_t,int>> confirm;
 size_t cursor=0;int64_t last=-1;int epoch=0;Q prev{};Predict predict=nullptr;bool active=false;Action action=nullptr;
 void emit(size_t row,int k,int i,const Q&v,double mid){auto&c=rows.at(row);auto&e=c.event[k];if(e.ordinal>=0)throw std::logic_error("duplicate V19 stage");e.ordinal=i;float *p=e.x;auto &q0=c.first;auto &qp=prev;
#include "stage_emit.inc"
 if(p!=e.x+72)throw std::logic_error("V19 width");
 p=e.hazard;hazard.emit(p,v);if(p!=e.hazard+72)throw std::logic_error("V20 width");
 if(k==0){p=e.duration;duration.emit(p);if(p!=e.duration+60)throw std::logic_error("V21 width");e.duration_valid=1;}if(k<=1){e.renewal=current_renewal;if(!table.empty()){for(int l=0;l<2;l++)std::copy_n(table.data()+(l*972+e.renewal)*14,14,e.renewal_forecast+l*14);e.renewal_valid=1;}}
 if(k==0){p=e.regime;for(auto&w:regime)w.feat(quotes,i,p);if(p!=e.regime+84)throw std::logic_error("V17 regime width");e.regime_valid=1;p=e.morph;morphology(quotes,i,p);if(p!=e.morph+96)throw std::logic_error("V18 morphology width");}
 if(predict&&!predict(int(row),k,i,c.first.t,c.origin.pop,c.origin.parent0,c.origin.parent1,e.x,c.event[0].x,e.forecast,e.valid,e.hazard,c.event[0].regime,e.v20_forecast,e.v20_valid,e.duration,e.morph,e.v21_forecast,&e.v21_valid))throw std::runtime_error("V19 original forecast callback");
 if(e.v21_valid)for(float f:e.v21_forecast)if(!std::isfinite(f))throw std::runtime_error("invalid V21 distribution forecast");
 for(int f=0;f<12;f++)if(e.v20_valid[f]&&!std::isfinite(e.v20_forecast[f]))throw std::runtime_error("invalid V20 forecast");
 for(int f=0;f<24;f++)if(e.valid[f]&&!std::isfinite(e.forecast[f]))throw std::runtime_error("invalid V19 forecast");
 // The next quote is never seen by the forecast. Fill eligibility is separate.
 e.eligible=-1;confirm.emplace_back(row,k);
 if(action&&!action(int(row),k,c.origin.decision,v.t,c.first.t,c.origin.parent0,c.origin.parent1,&e,&c.policy[k]))throw std::runtime_error("original policy callback");
 }
public:
 void bind_action(Action cb){if(active||!cb||action)throw std::logic_error("action bind");action=cb;}
 bool read_policy(int r,int k,int64_t cutoff,PolicyEvent&out)const{if(!action||r<0||size_t(r)>=rows.size()||k<0||k>2||cutoff>last)return false;const auto&e=rows[r].policy[k];if(e.ordinal<0||e.ordinal>cutoff)return false;out=e;return true;}
 bool enabled()const{return active;}int64_t frontier()const{return last;}size_t size()const{return rows.size();}
 void init(const Origin*o,size_t n,Predict cb,const float*prior=nullptr){if(active||!o||!n)throw std::invalid_argument("V19 init");rows.resize(n);for(size_t i=0;i<n;i++){if(o[i].decision<0||(i&&o[i].decision<=o[i-1].decision)||o[i].pop<0||o[i].pop>3||o[i].parent0<-1||o[i].parent0>1||o[i].parent1<-1||o[i].parent1>1)throw std::invalid_argument("V19 origin identity");rows[i].origin=o[i];}if(prior){table.assign(prior,prior+2*972*14);for(auto f:table)if(!std::isfinite(f))throw std::invalid_argument("V21 frozen prior");}predict=cb;active=true;}
 void receive(int i,int64_t t,int b,int a){if(!active)return;if(i!=last+1||a<b||(i&&t<prev.t))throw std::logic_error("V19 quote chronology");Q v{t,b,a};bool gap=i&&t-prev.t>2000;
 // Confirm only after the next quote actually arrives. An invalid confirmation
 // never retroactively changes a previously emitted forecast.
 for(auto [row,k]:confirm){auto&c=rows[row];auto&e=c.event[k];e.confirmed=i;e.eligible=(!gap&&c.gap_epoch==epoch&&prev.t-c.first.t<=2000);}
 confirm.clear();if(gap)++epoch;double mid=(v.b+v.a)/2.;for(auto&z:bar)z.add(t,mid);if(i){for(auto&z:flow)z.add(v,prev);hazard.add(v,prev);}duration.add(i,v,prev);current_renewal=renewal.add(i,v,prev);quotes.push_back(v);for(auto&w:regime)w.add(quotes,i);
 for(int k=1;k<=2;k++){auto&queue=pending[k-1];while(!queue.empty()){auto r=queue.front();auto&c=rows[r];int d=c.origin.decision;if(i-d<(k==1?4:12)&&t-c.first.t<(k==1?250:1000))break;queue.pop_front();emit(r,k,i,v,mid);}}
 if(cursor<rows.size()&&rows[cursor].origin.decision==i){auto&c=rows[cursor];c.first=v;c.gap_epoch=epoch;emit(cursor,0,i,v,mid);for(auto&queue:pending)queue.push_back(cursor);++cursor;}
 if(cursor<rows.size()&&rows[cursor].origin.decision<i)throw std::logic_error("missed V19 origin");prev=v;last=i;
 }
 bool read(int r,int k,int64_t cutoff,Event&out)const{if(r<0||size_t(r)>=rows.size()||k<0||k>2||cutoff>last)return false;const auto&e=rows[r].event[k];if(e.ordinal<0||e.ordinal>cutoff)return false;out=e;if(out.confirmed>cutoff){out.confirmed=-1;out.eligible=-1;}return true;}
 int origin(int r)const{return rows.at(r).origin.decision;}
 int find(int d)const{auto i=std::lower_bound(rows.begin(),rows.end(),d,[](const Candidate&c,int j){return c.origin.decision<j;});return i!=rows.end()&&i->origin.decision==d?int(i-rows.begin()):-1;}
};
} // namespace hgstage19
