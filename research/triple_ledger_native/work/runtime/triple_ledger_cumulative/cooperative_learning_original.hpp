#pragma once
// Additive learning infrastructure. Original dual_ledger.hpp, specialist.hpp,
// persistence.hpp, sensing.hpp and topology.hpp remain unchanged.
// Include after specialist.hpp and max_loss_ledger.hpp.
#include <array>
#include <vector>
#include <cmath>
#include <limits>
#include <stdexcept>
#include <algorithm>
#include <cstdint>
namespace hg3 {
enum Book : int { ACTUAL=0, PROFIT=1, LOSS=2 };
constexpr int B=3, S=2, H=3; // actual settlement, strict 15s, strict 30s
constexpr int W=17;
constexpr int E=6;
constexpr std::array<std::array<int,2>,E> edges={{{ACTUAL,PROFIT},{PROFIT,ACTUAL},
    {ACTUAL,LOSS},{LOSS,ACTUAL},{PROFIT,LOSS},{LOSS,PROFIT}}};
// Signed monetary observations; never interpret a destructive label as an entry recommendation.
// Separate occurrence and value: unavailable/censored is not a zero-valued trade.
struct Outcome {
    bool available=false;
    int64_t ordinal=-1, cash=0, exit=-1, first=-1, units=0;
    std::array<int32_t,8> persistence{};
    std::array<int64_t,4> latency_ordinal{{-1,-1,-1,-1}};
    std::array<int64_t,4> latency_cash{};
    std::array<bool,4> latency_valid{};
    bool unique=false;
    bool positive=false,negative=false;
};
using Outcomes=std::array<std::array<std::array<Outcome,H>,S>,B>;
// Keep teacher and recipient's original observations, not a synthetic opposite-side label.
inline Outcome actual_outcome(const hg41::Actual&a,int side,int64_t d){
    Outcome o;
    if(a.side!=side||a.settle<0||a.settle>=d)return o;
    o.available=true;o.ordinal=a.settle;o.exit=a.settle;o.cash=a.unit_cash;o.units=a.units;
    o.positive=o.cash>0;o.negative=o.cash<0;return o;
}
inline Outcome virtual_outcome(const hg41::Virtual&v,int side,int horizon,int64_t d,bool loss){
    Outcome o; const int h=horizon-1;
    if(h<0||h>1)throw std::logic_error("invalid virtual horizon");
    int64_t mature=h==0?v.early_mature:v.mature;
    bool covered=h==0?v.early_covered:v.strict_covered;
    if(mature<0||mature>=d||!covered)return o;
    const auto& p=h==0?v.early_peak:v.strict_peak;
    const auto& ex=h==0?v.early_exit:v.strict_exit;
    if(ex[side]<0||ex[side]>=d)throw std::logic_error("invalid mature path");
    const int64_t sign=loss?-1:1;
    o.available=true;o.ordinal=mature;o.exit=ex[side];o.cash=sign*p[side];o.units=v.units;
    o.positive=o.cash>0;o.negative=o.cash<0;
    o.unique=p[side]>0&&p[side]>p[1-side];
    const auto&run=v.persistence[h][side];
    o.persistence=run.receipt();
    const auto&lat=v.executable[h][side];
    // A later observed latency witness is never used at an earlier frontier.
    for(int l=0;l<4;l++)if(lat.settle[l]>=0&&lat.settle[l]<d){
        o.latency_ordinal[l]=lat.settle[l];o.latency_cash[l]=sign*lat.cash[l];o.latency_valid[l]=true;
    }
    if(v.first_positive[side]>=0&&v.first_positive[side]<mature&&v.first_positive[side]<d)
        o.first=v.first_positive[side];
    return o;
}
// Joint empirical learning sufficient statistics, with independent receiver/teacher sign cohorts.
// No learned peer is allowed to replace or vote against the original entry decision.
// Full per-pair raw paths stay in the native books and are available at the learning frontier.
struct Moments {
    double weight=0, teacher_sum=0, receiver_sum=0, teacher_sq=0, receiver_sq=0, cross=0;
    std::array<double,9> signs{}; // negative, zero, positive x negative, zero, positive
    std::array<double,4> unique{}; // neither / source / receiver / both
    std::array<double,4> latency_weight{},latency_teacher{},latency_receiver{},latency_cross{};
    std::array<double,8> persistence_teacher{},persistence_receiver{};
    double teacher_total=0, receiver_total=0;
    int64_t count=0, latest=-1;
    void learn(const Outcome&t,const Outcome&r,double w){
        if(!t.available||!r.available||!(w>0))return;
        const double x=t.cash/100.,y=r.cash/100.;
        weight+=w;teacher_sum+=w*x;receiver_sum+=w*y;
        teacher_sq+=w*x*x;receiver_sq+=w*y*y;cross+=w*x*y;
        const int ts=t.negative?0:t.positive?2:1,rs=r.negative?0:r.positive?2:1;
        signs[3*ts+rs]+=w;unique[(t.unique?1:0)+(r.unique?2:0)]+=w;
        teacher_total+=w*x*t.units;receiver_total+=w*y*r.units;
        for(int i=0;i<8;i++){persistence_teacher[i]+=w*t.persistence[i];persistence_receiver[i]+=w*r.persistence[i];}
        for(int i=0;i<4;i++)if(t.latency_valid[i]&&r.latency_valid[i]){
            const double a=t.latency_cash[i]/100.,b=r.latency_cash[i]/100.;
            latency_weight[i]+=w;latency_teacher[i]+=w*a;latency_receiver[i]+=w*b;latency_cross[i]+=w*a*b;
        }
        count++;latest=std::max({latest,t.ordinal,r.ordinal});
    }
};
// Actual has only settled-side observations; virtual books have independently observed
// BUY and SELL in each of two horizons. Retain every horizon cross-combination, even
// actual-vs-virtual and early-vs-late. No artificial same-side-only coupling.
struct Forecast {
    double w=0, sum=0, square=0;
    int64_t latest=-1;
    void learn(const Outcome&o,double wt){
        if(!o.available||!(wt>0))return;
        const double x=o.cash/100.;w+=wt;sum+=wt*x;square+=wt*x*x;
        latest=std::max(latest,o.ordinal);
    }
    bool known()const{return w>0;}
    double mean()const{return sum/w;}
};
struct Calibration {
    double weight=0, sum_forecast=0,sum_outcome=0,forecast_sq=0,outcome_sq=0,cross=0,squared_error=0;
    int64_t count=0,latest=-1;
    void learn(const Forecast&f,const Outcome&o,double wt){
        if(!f.known()||!o.available||!(wt>0))return;
        double x=f.mean(),y=o.cash/100.;
        weight+=wt;sum_forecast+=wt*x;sum_outcome+=wt*y;
        forecast_sq+=wt*x*x;outcome_sq+=wt*y*y;cross+=wt*x*y;squared_error+=wt*(x-y)*(x-y);
        count++;latest=std::max(latest,o.ordinal);
    }
};
// Each ledger publishes its own and two distinct peer-conditioned forecasts.
// Never mix the three channels into one arbitrary score. Receiver learns how
// each source's earlier intelligence relates to later observed outcomes.
using Signals=std::array<std::array<std::array<Forecast,H>,S>,B>;
struct Relationship {
    int teacher=-1,recipient=-1;
    std::array<Moments,S*S*H*H> pair{};
    std::array<std::array<int64_t,S*S>,W> window_count{};
    int64_t cases=0;
    // Historical teacher publications (own/each peer) evaluated against the
    // recipient's separately realized/matured outcomes. Full directional and
    // horizon combinations are maintained independently.
    std::array<Calibration,B*S*S*H*H> calibration{};
    Calibration& transfer(int origin,int ts,int rs,int th,int rh){
        return calibration[(((origin*S+ts)*S+rs)*H+th)*H+rh];
    }
    const Calibration& transfer(int origin,int ts,int rs,int th,int rh)const{
        return calibration[(((origin*S+ts)*S+rs)*H+th)*H+rh];
    }
    Moments& at(int t,int r,int th,int rh){return pair[((t*S+r)*H+th)*H+rh];}
    const Moments& at(int t,int r,int th,int rh)const{return pair[((t*S+r)*H+th)*H+rh];}
};
struct Recipient {
    int book=-1;
    std::array<Relationship,2> teacher;
    Signals published{}; // [origin of evidence][direction][horizon]
};
struct ContextRecord {
    hg43::Context context; // exact 264-dimensional inherited context and original similarity
    std::array<int64_t,80> clocks{};
    int64_t ordinal=-1,time=-1;
    std::array<Signals,B> published{};
};
class Framework {
    std::vector<ContextRecord> contexts;
    std::array<Recipient,B> students{};
    int64_t frontier=-1,now=-1,processed=0;
    int opportunity=-1;
    bool active_=false;
    static const Relationship& rel(const std::array<Recipient,B>&s,int t,int r){
        for(const auto&x:s[r].teacher)if(x.teacher==t)return x;
        throw std::logic_error("missing reciprocal path");
    }
    static Relationship& rel(std::array<Recipient,B>&s,int t,int r){
        for(auto&x:s[r].teacher)if(x.teacher==t)return x;
        throw std::logic_error("missing reciprocal path");
    }
public:
    bool enabled()const{return active_;}
    void init(size_t n){
        if(active_||!n)throw std::logic_error("framework init");
        contexts.resize(n);
        for(int r=0;r<B;r++){students[r].book=r;int j=0;for(int t=0;t<B;t++)if(t!=r){
            students[r].teacher[j].teacher=t;students[r].teacher[j++].recipient=r;
        }}
        active_=true;
    }
    int64_t decisions()const{return processed;}
    int64_t last_frontier()const{return frontier;}
    const Recipient& learner(int r)const{return students.at(r);}
    const Relationship& pathway(int e)const{return rel(students,edges.at(e)[0],edges.at(e)[1]);}
    // Produce a recipient-owned learned state at each native entry decision. This is
    // the original context similarity, rolling history, matched book identity and
    // actual/virtual maturity, extended with all directed peer relationships.
    void learn(int k,int64_t d,int64_t t,const float*fast,const float*top,
               const std::array<int64_t,80>&clock,const hg41::Ledger&dual,
               const maxloss::Ledger&loss){
        if(!active_)return;
        if(k<0||size_t(k)>=contexts.size()||!fast||!top||
           d<frontier||t<now||
           (dual.last>=0&&(d>dual.last||t>dual.last_ms))||
           (loss.last>=0&&(d>loss.last||t>loss.last_ms))||
           dual.last!=loss.last||(dual.last<0&&dual.size()!=0))
            throw std::logic_error("cooperative frontier");
        if(dual.size()!=loss.size())throw std::logic_error("unmatched books");
        auto& cur=contexts[k];
        if(cur.ordinal>=0)throw std::logic_error("duplicate native opportunity");
        cur.ordinal=d;cur.time=t;cur.clocks=clock;cur.context.valid=true;
        for(int i=0;i<180;i++)cur.context.g[i]=std::tanh(fast[i]);
        for(int i=0;i<84;i++)cur.context.g[180+i]=std::tanh(top[i]);
        for(auto&r:students){
            r.published=Signals{};
            for(auto&x:r.teacher){int a=x.teacher,b=x.recipient;x=Relationship{};x.teacher=a;x.recipient=b;}
        }
        for(size_t i=dual.size();i>0;){
            --i;const auto&a=dual.actual[i];const auto&p=dual.perfect[i];const auto&l=loss.virtual_at(i);
            int64_t age=t-a.ms,ord=d-a.fill;
            if(age>hg41::clocks.back()&&ord>hg41::events.back())break;
            if(ord<=0||age<0)continue;
            if(a.id!=p.id||a.id!=l.id||a.fill!=p.fill||a.fill!=l.fill||a.ms!=p.ms||a.ms!=l.ms||
               a.bid!=p.bid||a.bid!=l.bid||a.ask!=p.ask||a.ask!=l.ask||a.units!=p.units||a.units!=l.units)
                throw std::logic_error("cooperative immutable anchor mismatch");
            const size_t old=size_t(a.id/2);
            if(old>=contexts.size()||contexts[old].ordinal<0||contexts[old].ordinal>=d)continue;
            Outcomes o{};
            for(int s=0;s<S;s++){
                o[ACTUAL][s][0]=actual_outcome(a,s,d);
                for(int h=1;h<H;h++){
                    o[PROFIT][s][h]=virtual_outcome(p,s,h,d,false);
                    o[LOSS][s][h]=virtual_outcome(l,s,h,d,true);
                }
            }
            // Original specialist similarity uses every 180 fast + 84 geometry input.
            // Original source's contextual learning memory is 120 seconds; the complete
            // physical/event observation clocks retain their separate original windows.
            const double wt=age<=120000?hg43::Specialist::similarity(cur.context,contexts[old].context):0.;
            for(int b=0;b<B;b++)for(int s=0;s<S;s++)for(int h=0;h<H;h++)
                students[b].published[b][s][h].learn(o[b][s][h],wt);
            for(const auto&e:edges){
                auto&x=rel(students,e[0],e[1]);bool eligible=false;
                for(int a0=0;a0<S;a0++)for(int b0=0;b0<S;b0++){
                    bool present=false;
                    for(int th=0;th<H;th++)for(int rh=0;rh<H;rh++){
                        const auto&u=o[e[0]][a0][th];const auto&v=o[e[1]][b0][rh];
                        if(!u.available||!v.available)continue;
                        present=true;eligible=true;
                        x.at(a0,b0,th,rh).learn(u,v,wt);
                    }
                    if(present)for(int j=0;j<W;j++)if(j<int(hg41::clocks.size())?
                        age<=hg41::clocks[j]:ord<=hg41::events[j-hg41::clocks.size()])
                        x.window_count[j][a0*S+b0]++;
                }
                if(eligible)x.cases++;
                for(int rs=0;rs<S;rs++)for(int rh=0;rh<H;rh++){
                    const auto&rv=o[e[1]][rs][rh];if(!rv.available)continue;
                    bool teacher_mature=false;
                    for(int ts=0;ts<S;ts++)for(int th=0;th<H;th++)
                        teacher_mature|=o[e[0]][ts][th].available;
                    if(teacher_mature)students[e[1]].published[e[0]][rs][rh].learn(rv,wt);
                    // Learn from teacher's previous published intelligence, not
                    // just the teacher's realized label. All information existed
                    // at the earlier decision, and recipient outcomes have now matured.
                    for(int origin=0;origin<B;origin++)for(int ts=0;ts<S;ts++)for(int th=0;th<H;th++){
                        const auto&f=contexts[old].published[e[0]][origin][ts][th];
                        if(f.known()&&f.latest>=contexts[old].ordinal)
                            throw std::logic_error("future teacher publication");
                        x.transfer(origin,ts,rs,th,rh).learn(f,rv,wt);
                    }
                }
            }
        }
        // Publish simultaneously after all six learning paths finish. No
        // order-dependent intra-decision feedback or circular future labels.
        for(int b=0;b<B;b++)cur.published[b]=students[b].published;
        frontier=d;now=t;opportunity=k;processed++;
    }
};
}
