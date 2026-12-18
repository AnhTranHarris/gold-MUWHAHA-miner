// Optical scope: read-only 4A/4B observed grid; no labels, order, or model authority.
#include "@ORIGINAL@"
#include <array>
#include <cstring>
#include <memory>
#include <unordered_map>
#include <queue>
#include <limits>
#include <utility>
#include <functional>
static_assert(sizeof(Q)==16 && F==40 && S==64);
namespace {
using Key=uint64_t;
struct State {
 int u,side,sg,cost,hi,lo,old,peak,lastj,lastband=0,laststate=-1,k=0,count=0,scanned;
 int64_t t;
 double fast=0,slow=0,af=0,as=0,sum=0;
 bool ever=false;
 std::array<float,F*S> x{};
 std::array<int32_t,S> off;
 std::array<int8_t,S> g;
 State(const Q*q,int f,int s):u(f),side(s),sg(s?-1:1),cost(max(10,q[f].a-q[f].b+2)),
 hi(q[f].b-q[f].a-2),lo(hi),old(hi),peak(f),lastj(f),scanned(f),t(q[f].t) {
    off.fill(-1);g.fill(-1);
 }
 void draw(const Engine&e,int j,int v,int age,double mid,float*z) const {
    const Q*q=e.q;
    @FEATURES@
    (void)scale;
 }
 // Scan each new quote once. A forced endpoint is ephemeral: it never
 // advances the natural event clock in the next original prefix.
 bool advance(const Engine&e,int frontier,float*out,int32_t*offs,int8_t*groups,
               uint64_t&visits,uint64_t&emits,uint64_t&original_visits,uint64_t&original_emits) {
    const Q*q=e.q;
    if(frontier<=scanned || frontier>=e.n) return false;
    auto mark=[&](int j){return side?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};
    bool forced=false;
    std::array<float,F> ephemeral{};
    int8_t forced_group=-1;
    for(int j=scanned+1;j<=frontier;++j) {
        if(q[j].t>t+30000 || q[j].t-q[j-1].t>2000) return false;
        @RECURRENCE@
        bool event=(age>=250&&((q[j].t-q[lastj].t>=1500)||(q[j].t-q[lastj].t>=500&&(band!=lastband||st!=laststate))));
        ++visits;
        if(event&&k<S){
            lastj=j;lastband=band;laststate=st;
            off[k]=j-u;g[k]=side*3+st;
            draw(e,j,v,age,mid,x.data()+k*F);
            ++k;++emits;
        }else if(j==frontier&&k<S){
            draw(e,j,v,age,mid,ephemeral.data());
            forced_group=side*3+st;forced=true;++emits;
        }
    }
    scanned=frontier;
    if(!forced && (k==0 || off[k-1]!=frontier-u))return false;
    std::memcpy(out,x.data(),sizeof(x));
    std::memcpy(offs,off.data(),sizeof(off));
    std::memcpy(groups,g.data(),sizeof(g));
    if(forced){
        std::memcpy(out+k*F,ephemeral.data(),sizeof(ephemeral));offs[k]=frontier-u;groups[k]=forced_group;
    }
    // Original scan visits all eligible quotes once to find end, then
    // once for recurrence. Original emits all natural + terminal rows.
    original_visits+=uint64_t(frontier-u)*2;
    original_emits+=k+int(forced);
    return true;
 }
};
struct Owner {
 const Engine*e;
 std::unordered_map<Key,std::unique_ptr<State>> states;
 using Exp=std::pair<int64_t,Key>;
 std::priority_queue<Exp,std::vector<Exp>,std::greater<Exp>> expiry;
 int last=-1;
 uint64_t calls=0,visits=0,emits=0,original_visits=0,original_emits=0,expired=0,peak=0,peakage=0;
 explicit Owner(const Engine*p):e(p){}
};
int absolute_bar_start(const Q*q,int end,int width){
    int64_t boundary=(q[end].t/width)*width;
    return int(std::lower_bound(q,q+end+1,boundary,[](const Q&a,int64_t b){return a.t<b;})-q);
}
}
extern "C" void* tl_grid_create(const void*p) noexcept {
    if(!p)return nullptr;
    try{return new Owner(static_cast<const Engine*>(p));}catch(...){return nullptr;}
}
extern "C" void tl_grid_destroy(void*p) noexcept {delete static_cast<Owner*>(p);}
extern "C" int tl_grid_observe(void*p,int trade,int fill,int side,int frontier,float*x,int32_t*off,int8_t*g) noexcept {
    if(!p||!x||!off||!g||trade<0||(side!=0&&side!=1))return 0;
    auto&o=*static_cast<Owner*>(p);auto&e=*o.e;const Q*q=e.q;
    if(fill<0||frontier<=fill||frontier>=e.n||frontier<o.last||q[frontier].t-q[fill].t>30000)return 0;
    try{
        int64_t now=q[frontier].t;
        while(!o.expiry.empty()&&o.expiry.top().first<now){
            auto key=o.expiry.top().second;o.expiry.pop();o.expired+=o.states.erase(key);
        }
        Key key=(uint64_t(uint32_t(trade))<<1)|side;
        auto it=o.states.find(key);
        if(it==o.states.end()){
            auto v=std::make_unique<State>(q,fill,side);
            it=o.states.emplace(key,std::move(v)).first;o.expiry.emplace(q[fill].t+30000,key);
        }
        if(it->second->u!=fill||it->second->side!=side)return 0;
        if(!it->second->advance(e,frontier,x,off,g,o.visits,o.emits,o.original_visits,o.original_emits))return 0;
        o.last=frontier;++o.calls;o.peak=std::max(o.peak,uint64_t(o.states.size()));
        o.peakage=std::max(o.peakage,uint64_t(now-q[fill].t));
        return 1;
    }catch(...){return 0;}
}
extern "C" int tl_grid_stats(const void*p,uint64_t*out) noexcept {
    if(!p||!out)return 0;auto&o=*static_cast<const Owner*>(p);
    uint64_t a[]={o.calls,o.visits,o.emits,o.original_visits,o.original_emits,o.expired,o.peak,o.peakage,uint64_t(o.states.size())};
    std::memcpy(out,a,sizeof(a));return 1;
}
// Preserve the original eight completed bars and each first-bar
// predecessor (9 observed bars), for every original timeframe, including
// sparse sessions and gaps. Slice starts at/before complete bucket starts.
extern "C" int tl_grid_witness_start(const Q*q,int n,int fill) noexcept {
    if(!q||fill<0||fill>=n)return -1;
    int base=fill;
    for(int w:{1000,5000,15000,60000}){
        int k=absolute_bar_start(q,fill,w);
        for(int j=0;j<9 && k>0;++j)k=absolute_bar_start(q,k-1,w);
        base=std::min(base,k);
    }
    return base;
}
