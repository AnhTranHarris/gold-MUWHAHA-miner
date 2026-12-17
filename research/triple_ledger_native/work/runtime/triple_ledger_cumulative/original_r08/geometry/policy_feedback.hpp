#pragma once
// Included in hgtrail namespace, after Episode, before Learner. Research-only
// full-policy evidence; never fabricates unobserved actual continuation labels.
namespace fullgeo {
struct Pair {Episode a,b;};
static int pmode=0;static const Episode* base=nullptr;static int nb=0;static const Pair* alternatives=nullptr;static int np=0;
static std::array<int64_t,10> ps{};
static bool match(const Episode&a,const Episode&b){return a.i==b.i&&a.f==b.f&&a.s==b.s&&a.group==b.group&&a.anchor==b.anchor&&a.units==b.units&&a.mark==b.mark&&std::equal(a.ctx.x.begin(),a.ctx.x.end(),b.ctx.x.begin());}
extern "C" int hg_fullgeo_config(int m,const void*b,int n,const void*p,int k){pmode=0;base=nullptr;nb=0;alternatives=nullptr;np=0;ps.fill(0);if(m<0||m>2||n<0||k<0||(m&&(!b||!n))||(k&&!p))return 0;base=static_cast<const Episode*>(b);nb=n;alternatives=static_cast<const Pair*>(p);np=k;pmode=m;return 1;}
extern "C" int hg_fullgeo_pair_size(){return sizeof(Pair);}
extern "C" int64_t hg_fullgeo_stat(int k){return k>=0&&k<int(ps.size())?ps[k]:-1;}
static const Episode* baseline(const Episode&e){if(!base||!nb)return nullptr;int64_t key=int64_t(e.i)*K+e.group;auto b=std::lower_bound(base,base+nb,key,[](const Episode&x,int64_t k){return int64_t(x.i)*K+x.group<k;});return b!=base+nb&&match(e,*b)?b:nullptr;}
struct Obs {Episode a;double net,loss;int64_t time;};
struct Mom{double w=0,w2=0,sum=0,sq=0;void add(double wt,double v){w+=wt;w2+=wt*wt;sum+=wt*v;sq+=wt*v*v;}double mean()const{return w?sum/w:0.;}double eff()const{return w2?w*w/w2:0.;}double lower()const{return w?mean()-std::sqrt(std::max(0.,sq/w-mean()*mean())/std::max(1.,eff())):0.;}};
struct Surface{Mom net,loss,utility;};
struct Memory {
 std::array<std::array<std::deque<Obs>,K>,2> actual,correct;std::vector<Pair> pending;int cursor=0;
 static bool matured(const Pair&p,const Q*q,int j){return j>std::max(p.a.end,p.b.end)&&q[j-1].t>=std::max(p.a.time,p.b.time)+1000;}
 static void add(std::array<std::array<std::deque<Obs>,K>,2>&book,const Pair&p){auto&cell=book[p.a.s][p.a.group];cell.push_back({p.a,double(p.a.net-p.b.net),double(std::max(0,-p.b.net)-std::max(0,-p.a.net)),std::max(p.a.time,p.b.time)});if(cell.size()>96)cell.pop_front();}
 void mature(const Q*q,int j){if(!pmode)return;while(cursor<np&&matured(alternatives[cursor],q,j)){auto&p=alternatives[cursor++];if(match(p.a,p.b)){add(correct,p);++ps[1];}else ++ps[3];}for(size_t k=0;k<pending.size();){if(!matured(pending[k],q,j)){++k;continue;}add(actual,pending[k]);++ps[0];pending[k]=pending.back();pending.pop_back();}}
 void settle(const Episode&e){if(!pmode)return;auto*b=baseline(e);if(!b){++ps[2];return;}pending.push_back({e,*b});++ps[4];}
 static Surface forecast(const std::array<std::array<std::deque<Obs>,K>,2>&book,const Context&c,const Q*q,int64_t now,double risk){Surface o;for(auto&r:book[c.side][c.group]){if(r.time>=now)continue;double d=0;for(int k=0;k<F;++k){double v=c.x[k]-r.a.ctx.x[k];d+=std::min(4.,v*v);}double wt=std::exp(-d/8.)*hggeo::similarity(q,r.a.anchor,c.side);double dt=double(now-r.time);wt*=(std::exp(-dt/120000.)+std::exp(-dt/1800000.)+std::exp(-dt/21600000.))/3.;o.net.add(wt,r.net);o.loss.add(wt,r.loss);o.utility.add(wt,r.net+risk*r.loss);}return o;}
 // Incorporate measured complete selected-policy value only before first
 // commitment. Never reinterpret a final settlement as an unexecuted action label.
 // The 8-episode shrinkage is an experimental regularizer, not a safety claim.
 static void blend(const Surface&a,const Surface&b,int m,double&net,double&loss,double&utility){double na=a.net.eff(),nb=b.net.eff(),mass=na+nb;if(mass==0)return;double alpha=mass/(mass+8.);double n=(na*a.net.mean()+nb*b.net.mean())/mass,l=(na*a.loss.mean()+nb*b.loss.mean())/mass,u=(na*a.utility.mean()+nb*b.utility.mean())/mass;if(m==2&&na&&nb){n=std::min(a.net.lower(),b.net.lower());l=std::min(a.loss.lower(),b.loss.lower());u=std::min(a.utility.lower(),b.utility.lower());}net=(1-alpha)*net+alpha*n;loss=(1-alpha)*loss+alpha*l;utility=(1-alpha)*utility+alpha*u;}
};
}
