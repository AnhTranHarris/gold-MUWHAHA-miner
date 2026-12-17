#pragma once
// H3: two complete native policies, not individual hypothetical corridor labels.
// Policy 0 = inherited R03; policy 1 = existing G2 (all subsequent decisions).
// Separate actual and corrective heads predict matched complete-path contrasts.
namespace policy_lifecycle {
using Feature=trajectory::Feature;using Value=trajectory::Value;
static std::array<trajectory::Forest,4> heads;static bool ready=false;
struct Pair {hgtrail::Episode base,active;};
static const Pair* pairs=nullptr;static int pair_n=0;static int64_t counters[12]{};
extern "C" int hg_policy_load(const char*path){ready=false;FILE*f=fopen(path,"rb");if(!f)return 0;char magic[8];bool ok=fread(magic,1,8,f)==8&&std::memcmp(magic,"HGF20261",8)==0;for(auto&m:heads)if(ok)ok=m.read(f);if(ok)ok=fgetc(f)==EOF;fclose(f);return ready=ok;}
extern "C" int hg_policy_configure(const void*p,int n){if(n<0||(!p&&n))return 0;pairs=static_cast<const Pair*>(p);pair_n=n;std::fill(std::begin(counters),std::end(counters),0);return 1;}
extern "C" int hg_policy_pair_size(){return sizeof(Pair);}
extern "C" int64_t hg_policy_stat(int k){return k>=0&&k<12?counters[k]:-1;}
extern "C" int hg_policy_predict(int book,int side,const float*x,float*y){if(!ready||book<0||book>1||side<0||side>1)return 0;Feature f;std::copy(x,x+46,f.begin());auto v=heads[2*book+side].predict(f);std::copy(v.begin(),v.end(),y);return 1;}
static Feature feature(const Q*q,const hgtrail::Episode&e){return trajectory::features(e.ctx,e.mark,hgtrail::scale_at(q,e.anchor,e.s),q[e.anchor].a-q[e.anchor].b,int(q[e.anchor].t-q[e.f].t),e.units);}
extern "C" void hg_policy_features(const Q*q,const hgtrail::Episode*e,int n,float*x){for(int i=0;i<n;++i){auto f=feature(q,e[i]);std::copy(f.begin(),f.end(),x+46LL*i);}}
static std::array<double,3> terms(int base,int active){return {double(active-base),double(std::max(0,-base)-std::max(0,-active)),double((active>0)-(base>0))};}
static std::array<double,3> forecast(int book,int side,const Feature&f){auto y=heads[book*2+side].predict(f);return {double(y[0]-y[1]),double(y[2]-y[3]),double(y[4]-y[5])};}
// Each position contributes one full-lifecycle observation. Independent books
// update only after actual and comparison exits are both strictly prior.
struct Moment{double n=0,sum=0,sq=0;int64_t t=-1;void decay(int64_t now,double tau){if(t>=0){double a=std::exp(-double(std::max<int64_t>(0,now-t))/tau);n*=a;sum*=a;sq*=a;}t=now;}void add(double x,int64_t now,double tau,double w=1){decay(now,tau);n+=w;sum+=w*x;sq+=w*x*x;}double adj()const{return sum/(n+32.);}};
struct Book{std::array<std::array<std::array<std::array<Moment,3>,3>,hgtrail::K>,2> cells{};static constexpr double tau[3]={120000.,1800000.,21600000.};void add(int side,int group,const std::array<double,3>&error,int64_t now,double w=1){for(int a=0;a<3;++a)for(int h=0;h<3;++h)cells[side][group][a][h].add(error[a],now,tau[h],w);}std::array<double,3> adjust(int side,int group,int64_t now){std::array<double,3> z{};for(int a=0;a<3;++a)for(int h=0;h<3;++h){auto&m=cells[side][group][a][h];m.decay(now,tau[h]);z[a]+=m.adj()/3.;}return z;}};
struct Pending{hgtrail::Episode actual;int route;};
struct Learner{
 Book actual,corrective;std::vector<int> order;std::vector<double> episode_weight;size_t cursor=0;bool init=false;std::vector<Pending> pending;
 static int64_t key(const Pair&p){return int64_t(p.base.i)*hgtrail::K+p.base.group;}
 const Pair* find(int i,int group)const{if(!pairs||!pair_n)return nullptr;int64_t k=int64_t(i)*hgtrail::K+group;auto p=std::lower_bound(pairs,pairs+pair_n,k,[](const Pair&a,int64_t k){return key(a)<k;});return p!=pairs+pair_n&&key(*p)==k?p:nullptr;}
 static int end(const Pair&p){return std::max(p.base.end,p.active.end);}
 void mature(const Q*q,int j){if(!ready||j<=0)return;if(!init){init=true;order.reserve(pair_n);episode_weight.resize(pair_n);for(int k=0;k<pair_n;){int l=k+1;while(l<pair_n&&pairs[l].base.i==pairs[k].base.i)++l;for(int h=k;h<l;++h){order.push_back(h);episode_weight[h]=1./(l-k);}k=l;}std::sort(order.begin(),order.end(),[](int a,int b){return end(pairs[a])<end(pairs[b]);});}while(cursor<order.size()){auto&p=pairs[order[cursor]];if(end(p)>=j)break;auto v=terms(p.base.net,p.active.net);auto pred=forecast(1,p.base.s,feature(q,p.base));for(int k=0;k<3;++k)v[k]-=pred[k];corrective.add(p.base.s,p.base.group,v,q[j].t,episode_weight[order[cursor]]);++cursor;++counters[2];}for(size_t k=0;k<pending.size();){auto&r=pending[k];auto*p=find(r.actual.i,r.actual.group);if(!p){pending[k]=pending.back();pending.pop_back();continue;}if(std::max(r.actual.end,end(*p))>=j){++k;continue;}auto&e=r.actual;auto&other=r.route?p->base:p->active;if(e.f==other.f&&e.s==other.s&&e.anchor==other.anchor&&e.units==other.units){auto v=r.route?terms(other.net,e.net):terms(e.net,other.net);auto pred=forecast(0,e.s,feature(q,e));for(int a=0;a<3;++a)v[a]-=pred[a];actual.add(e.s,e.group,v,q[j].t);++counters[3];}pending[k]=pending.back();pending.pop_back();}}
 int choose(const Q*q,const hgtrail::Episode&e,int variant,int64_t now){if(!ready)return 0;auto f=feature(q,e);auto a=forecast(0,e.s,f),c=forecast(1,e.s,f);if(variant==12||variant==13||variant>=15){auto x=actual.adjust(e.s,e.group,now),y=corrective.adjust(e.s,e.group,now);for(int k=0;k<3;++k){a[k]+=x[k];c[k]+=y[k];}}double n=.5*(a[0]+c[0]),l=.5*(a[1]+c[1]),p=.5*(a[2]+c[2]);int take= n>0&&l>=0&&p>=0; // research action eligibility, not an owner grading threshold
 // H3-C: pessimistic book agreement instead of pooled advantage.
 if(variant==13||variant==16)take=take&&std::min(a[0],c[0])>0&&std::min(a[1],c[1])>=0;
 ++counters[take?1:0];++counters[4+2*e.s+take];return take;}
};
}
