#pragma once
#include <array>
#include <cstdint>
#include <map>
#include <stdexcept>
#include <algorithm>
#include <cmath>
#include <limits>
#include <queue>
#include <vector>
#include <chrono>
#include <cstdio>
#include <cstdlib>
namespace tlevidence {
// Opt-in exclusive stage timings; disabled in throughput qualification.
class Profile {
    using Clock=std::chrono::steady_clock;
    struct Counter{uint64_t calls=0,ns=0;};
    std::array<Counter,26> c_{};
    bool enabled_=std::getenv("TL_UPSTREAM_PROFILE")!=nullptr;
public:
    struct Scope {
        Counter* c;
        Clock::time_point t;
        explicit Scope(Counter*p):c(p),t(p?Clock::now():Clock::time_point{}){}
        Scope(const Scope&)=delete;
        ~Scope(){if(c){++c->calls;c->ns+=uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count());}}
    };
    Scope time(int i){return Scope(enabled_?&c_.at(i):nullptr);}
    void report()const{
        if(!enabled_)return;
        const char* names[]={"R4","V5","V5local","V6","V7","V8","V9","V10","V11","V12","V13","V14","V15","V16","V17","V18","V19","V20","V21","transition","stress","probe_due","V11_maturity","unused23","unused24","unused25"};
        for(size_t k=0;k<c_.size();++k)if(c_[k].calls)std::fprintf(stderr,"UPSTREAM_PROFILE %s calls=%llu ns=%llu\n",names[k],(unsigned long long)c_[k].calls,(unsigned long long)c_[k].ns);
    }
};
// Full immutable 30s quote witness. Separate, source-exact output layouts
// for V9, V10, V12 and V16; no policy fusion or model inference.
struct Witness {
    std::array<int32_t,8> v9{};
    std::array<int32_t,12> v10{};
    std::array<int32_t,15> v12{};
    std::array<int32_t,5> v16{},v19{};
    std::array<float,24> v18{};
};
template<class View> Witness scan_witness(const View&q,int f,int absolute){
    Witness w{};
    int peak[2]={-100000,-100000},lo[2]={},pre[2]={},len[2]={},run[2]={},tm[2]={},
        duration[2]={},margin[2]={},first[2]={30001,30001},first20[2]={30001,30001},
        p5[2]={-100000,-100000},p15[2]={-100000,-100000},
        strict_peak[2]={INT32_MIN,INT32_MIN},peak_ord[2]={-1,-1},strict_pre[2]={},strict_age[2]={},pos_count[2]={};
    double area[2]={},ex[2]={};
    const int64_t h=q[f].t+30000;int j=f+1;int64_t gap=0;
    int h1=f,h5=f,n=0,k=0;const int horizons[]={1000,3000,5000,10000,20000,30000};
    auto snapshot=[&](){for(int s=0;s<2;s++)w.v18[12*s+k]=strict_peak[s]==INT32_MIN?float(q[f].b-q[f].a-2):float(strict_peak[s]);++k;};
    for(;j<int(q.size())&&q[j].t<=h;++j){
        gap=std::max(gap,q[j].t-q[j-1].t);
        const int v[2]={q[j].b-q[f].a-2,q[f].b-q[j].a-2};
        const int age=int(q[j].t-q[f].t);
        while(k<6&&age>horizons[k])snapshot();
        if(age<=1000)h1=j;if(age<=5000)h5=j;++n;
        const int dt=int(std::max<int64_t>(0,std::min(h,q[j+1].t)-q[j].t));
        for(int side=0;side<2;++side){
            const int y=v[side];lo[side]=std::min(lo[side],y);
            if(y>peak[side]){peak[side]=y;pre[side]=lo[side];tm[side]=age;}
            if(y>strict_peak[side]){strict_peak[side]=y;peak_ord[side]=absolute+j-f;strict_pre[side]=lo[side];strict_age[side]=age;}
            if(y>0){++pos_count[side];duration[side]+=dt;first[side]=std::min(first[side],age);}
            if(y>20){margin[side]+=dt;first20[side]=std::min(first20[side],age);}
            if(age<=5000)p5[side]=std::max(p5[side],y);
            if(age<=15000)p15[side]=std::max(p15[side],y);
            run[side]=y>0?run[side]+dt:0;len[side]=std::max(len[side],run[side]);
            area[side]+=double(std::max(0,y))*dt;ex[side]+=double(std::max(0,y-20))*dt;
        }
    }
    while(k<6)snapshot();
    const int valid=j>f+1&&j<int(q.size())&&std::max(gap,q[j].t-q[j-1].t)<=2000;
    w.v12[0]=valid;w.v12[1]=peak[0];w.v12[2]=peak[1];
    w.v19={valid,strict_peak[0]==INT32_MIN?-100000:strict_peak[0],strict_peak[1]==INT32_MIN?-100000:strict_peak[1],q[h1].b+q[h1].a-q[f].b-q[f].a,q[h5].b+q[h5].a-q[f].b-q[f].a};
    w.v16={valid,valid?strict_peak[0]:INT32_MIN,valid?strict_peak[1]:INT32_MIN,valid?peak_ord[0]:-1,valid?peak_ord[1]:-1};
    for(int s=0;s<2;++s){
        int v9[]={peak[s],duration[s],margin[s],first[s]};
        int v10[]={peak[s],pre[s],len[s],int(std::round(area[s]/30000)),int(std::round(ex[s]/30000)),tm[s]};
        int v12[]={first[s],first20[s],pre[s],p5[s],p15[s],duration[s]};
        std::copy_n(v9,4,w.v9.begin()+4*s);std::copy_n(v10,6,w.v10.begin()+6*s);std::copy_n(v12,6,w.v12.begin()+3+6*s);
    }
    if(!valid)w.v18.fill(0);
    else for(int s=0;s<2;s++){
        w.v18[12*s+6]=(first[s]==30001?31000:first[s])/31000.;
        w.v18[12*s+7]=(first20[s]==30001?31000:first20[s])/31000.;
        w.v18[12*s+8]=strict_age[s]/30000.;w.v18[12*s+9]=strict_pre[s];
        w.v18[12*s+10]=double(pos_count[s])/std::max(1,n);w.v18[12*s+11]=lo[s];
    }
    return w;
}
// Probe schedules are time-only; true path-sensitive transitions remain on
// each quote. Fill identities are still kept in their original ordinal order.
class ProbeAgenda {
    using E=std::pair<int64_t,int>;
    std::priority_queue<E,std::vector<E>,std::greater<E>> deadlines_;
    std::vector<int> fills_,due_;
public:
    void expect_fill(size_t id){
        if(id>size_t(INT32_MAX))throw std::overflow_error("probe identity capacity");
        fills_.push_back(int(id));
    }
    void filled(int id,int64_t t,bool v4){
        if(v4)deadlines_.emplace(t+15001,id);
        deadlines_.emplace(t+30001,id);
    }
    const std::vector<int>& ready(int64_t t){
        due_.clear();due_.insert(due_.end(),fills_.begin(),fills_.end());fills_.clear();
        while(!deadlines_.empty()&&deadlines_.top().first<=t){due_.push_back(deadlines_.top().second);deadlines_.pop();}
        if(due_.size()>1){std::sort(due_.begin(),due_.end());due_.erase(std::unique(due_.begin(),due_.end()),due_.end());}
        return due_;
    }
};
// Per replay instance. Only immutable, source-exact market evidence shared;
// specialist identity, policy, learned state and economic ledger are not here.
template<class View,class Grade> class Plane {
    struct Path {int64_t t; int frontier; Witness witness;};
    template<size_t W>struct Geometry {int d=-1,origin=-1; std::array<float,W> data{};};
    std::map<int,Path> paths_;
    std::array<Geometry<84>,2> top_{};
    std::array<Geometry<96>,2> morph_{};
    int frontier_=-1;
    int64_t now_=0;
public:
    uint64_t path_hits=0,path_scans=0,partial_scans=0,expired=0,max_resident=0,
             topology_hits=0,topology_scans=0,morphology_hits=0,morphology_scans=0,rewinds[3]{};
    void begin(int j,int64_t t){
        if(frontier_>=0&&(j!=frontier_+1||t<now_))throw std::logic_error("shared evidence frontier");
        frontier_=j;now_=t;
        while(!paths_.empty()&&paths_.begin()->second.t<t-120000){
            paths_.erase(paths_.begin());++expired;
        }
    }
    Witness packet(const View&v,int f,int absolute,int j){
        if(j!=frontier_||f<1||f>=int(v.size())||absolute<0||
           j-absolute!=int(v.size())-1-f||v.back().t!=now_||v.back().t<=v[f].t+30000)
            throw std::logic_error("shared sealed path identity");
        const int64_t t=v[f].t;
        auto it=paths_.find(absolute);
        if(it!=paths_.end()){
            if(it->second.t!=t||it->second.frontier>j)throw std::logic_error("shared path identity");
            ++path_hits;return it->second.witness;
        }
        Witness result=scan_witness(v,f,absolute);++path_scans;
        if(t>=now_-120000){paths_.emplace(absolute,Path{t,j,result});max_resident=std::max<uint64_t>(max_resident,paths_.size());}
        return result;
    }
    template<class Scan> Grade path(const View&v,int f,int absolute,int j,Scan scan){
        if(j!=frontier_)throw std::logic_error("shared path frontier");
        if(f<1||f>=int(v.size())||v.back().t<=v[f].t+30000){++partial_scans;return scan(v,f);}
        const auto w=packet(v,f,absolute,j);
        return Grade{w.v12[0],{w.v12[1],w.v12[2]}};
    }
    template<size_t W,class Scan> void geometry(const View&v,int d,int absolute,float*out,Scan scan,std::array<Geometry<W>,2>&cache,uint64_t& hits,uint64_t& scans){
        if(d<0||d>=int(v.size())||absolute<0||absolute>frontier_||absolute<frontier_-1||
           d!=int(v.size())-1)throw std::logic_error("shared geometry frontier");
        auto& slot=cache[absolute%2];const int origin=absolute-d;
        if(slot.d==absolute&&slot.origin==origin){++hits;}
        else{auto beg=std::lower_bound(v.begin(),v.begin()+d+1,v[d].t-3600000,[](const auto& q,int64_t t){return q.t<t;});View bounded(beg,v.begin()+d+1-beg);scan(bounded,int(bounded.size())-1,slot.data.data());slot.d=absolute;slot.origin=origin;++scans;}
        std::copy(slot.data.begin(),slot.data.end(),out);
    }
    template<class Scan> void topology(const View&v,int d,int absolute,float*out,Scan scan){
        geometry(v,d,absolute,out,scan,top_,topology_hits,topology_scans);
    }
    template<class Scan> void morphology(const View&v,int d,int absolute,float*out,Scan scan){
        geometry(v,d,absolute,out,scan,morph_,morphology_hits,morphology_scans);
    }
    size_t resident()const{return paths_.size();}
};
}
