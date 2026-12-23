#pragma once
#include "source_records.hpp"
#include "finite_market.hpp"
#include "rolling_market.hpp"
namespace hgaovl19 {
using namespace std;
// Original five bar clocks, Wilder directional/flow/force intelligence.
// Store only compact weighted indicator sufficient statistics, never old bars.
struct Bar{
 int64_t span,bucket=-1,open_at=-1,previous_at=-1;double h=0,l=0,c=0,prev=0,ph=0,pl=0,pt=0;int n=0;
 tl_continuity::EMA<10> mom;tl_continuity::EMA<1> adx;
 explicit Bar(int64_t ms):span(ms){}
 void expire(int64_t t){mom.expire(t,1./14.);adx.expire(t,1./14.);}
 void add(int64_t t,double m){auto k=t/span;
  if(k==bucket){h=max(h,m);l=min(l,m);c=m;++n;return;}
  expire(t);if(n&&tl_continuity::key(open_at)>=t-tl_continuity::horizon){
   double typ=(h+l+c)/3.;bool valid=previous_at>=0&&tl_continuity::key(previous_at)>=t-tl_continuity::horizon&&mom.weight>1e-14;
   if(valid){double d=c-prev,rr=max({h-l,abs(h-prev),abs(l-prev)}),u=h-ph,v=pl-l,flow=typ*n;
    mom.add(t,1./14.,{max(d,0.),max(-d,0.),typ>pt?flow:0.,typ<pt?flow:0.,u>v&&u>0?u:0.,v>u&&v>0?v:0.,rr,d*n,double(n),c},previous_at);
    double a=mom.get(4),b=mom.get(5);adx.add(t,1./14.,{abs(a-b)/(a+b+1e-9)},previous_at);
   }else{mom.seed(open_at,{0,0,0,0,0,0,h-l,0,double(n),c});adx.seed(open_at,{0});}
   prev=c;ph=h;pl=l;pt=typ;previous_at=open_at;
  }
  bucket=k;open_at=t;h=l=c=m;n=1;
 }
 void emit(float*&p,double m,int64_t t){expire(t);double up=mom.get(0),dn=mom.get(1),mpos=mom.get(2),mneg=mom.get(3),pdm=mom.get(4),ndm=mom.get(5),tr=mom.get(6),force=mom.get(7),vol=mom.get(8),ma=mom.get(9);
  *p++=(up-dn)/(up+dn+1e-6);*p++=(mpos-mneg)/(mpos+mneg+1e-6);*p++=(pdm-ndm)/(tr+1);*p++=adx.get(0);*p++=log1p(tr)/8;*p++=asinh((m-ma)/(tr+1));*p++=asinh(force/((vol+1)*(tr+1)));*p++=log1p(vol)/10;
 }
};
struct Flow{
 using A=array<double,9>;double a;tl_continuity::EMA<9>mom;bool started=false;
 explicit Flow(double n):a(2/(n+1)){}
 static A input(const Q&q,const Q&p){double b=q.b-p.b,c=q.a-p.a;return {b,c,abs(b),abs(c),(b!=0&&c==0)?(b>0?1.:-1.):0.,(c!=0&&b==0)?(c>0?1.:-1.):0.,double((b+c>0)-(b+c<0)),double(q.t-p.t),c-b};}
 void add(int64_t now,int64_t prior,const A&x){if(now-prior>tl_continuity::horizon){mom.expire(now,a);started=false;return;}if(!started){mom.seed(prior,{});started=true;}mom.add(now,a,x);}
 void emit(float*&p){double db=mom.get(0),da=mom.get(1),ab=mom.get(2),aa=mom.get(3);*p++=db/(ab+1);*p++=da/(aa+1);*p++=(db-da)/(ab+aa+1);*p++=mom.get(4);*p++=mom.get(5);*p++=mom.get(6);*p++=log1p(mom.get(7))/10;*p++=mom.get(8)/(ab+aa+1);}
};
constexpr int WIDTH=854,POLICIES=48,TARGETS=5;
using FrameFn=int(*)(int,int,int,int,int64_t,int64_t,int64_t,int,int,const int32_t*,const float*,double*,int32_t*,float*);
struct Record {int origin=-1,d=-1,f=-1,k=0,m=0,pop=-1,mask=0,eligible=0,mature=-1;array<int32_t,2>p{};array<double,WIDTH>x{};array<int32_t,POLICIES>offer{},admit{};array<float,POLICIES>priority{};array<int32_t,TARGETS>y{};};
struct Anchor {int d,pop,mask;array<int32_t,2>p;bool done[2]={false,false};};
class Connection {
 tl_source_records::Sequence<int> gaps;array<Bar,5>bar{Bar(5000),Bar(30000),Bar(60000),Bar(300000),Bar(900000)};array<Flow,3>flow{Flow(8),Flow(32),Flow(128)};
 int start=0,received=-1,month=-1;FrameFn frame=nullptr;array<deque<Anchor>,2>wait;array<float,64> shared_market{};bool market_ready=false;tl_source_records::Sequence<Record> rows;set<int>pending;tl_source_records::Sequence<int> own;int64_t next_selected_prune=0;array<array<int64_t,3>,POLICIES>slots{};array<set<int>,POLICIES>selected;
 void reset_month(int j,int m){start=j;month=m;gaps.clear();for(auto&w:wait)w.clear();pending.clear();bar={Bar(5000),Bar(30000),Bar(60000),Bar(300000),Bar(900000)};flow={Flow(8),Flow(32),Flow(128)};for(auto&s:slots)s.fill(-1);for(auto&s:selected)s.clear();}
 void emit(const Q*q,int j,const Anchor&a,int k){int d=j-1;auto v=q[d];Record r;r.origin=a.d;r.d=d;r.f=j;r.k=k;r.m=month%12+1;r.pop=a.pop;r.mask=a.mask;r.p=a.p;r.eligible=v.t-q[a.d].t<=2000&&gaps[d-start]==gaps[a.d-start]&&q[j].t-v.t<=2000;r.y.fill(-100000);array<float,72>x{};float*p=x.data();double mid=(v.b+v.a)/2.;if(!market_ready){float*base=shared_market.data();for(auto&b:bar)b.emit(base,mid,v.t);for(auto&f:flow)f.emit(base);market_ready=true;}copy(shared_market.begin(),shared_market.end(),p);p+=64;double scale=1+q[a.d].a-q[a.d].b;*p++=asinh((v.b-q[a.d].b)/scale);*p++=asinh((v.a-q[a.d].a)/scale);*p++=asinh((v.a-v.b-q[a.d].a+q[a.d].b)/scale);*p++=log1p(double(v.t-q[a.d].t))/8;*p++=log1p(double(d-a.d))/4;*p++=log1p(double(v.a-v.b))/6;*p++=d>start?asinh((v.b-q[d-1].b)/scale):0;*p++=d>start?asinh((v.a-q[d-1].a)/scale):0;if(p!=x.data()+72)throw logic_error("V19 width");if(!frame(r.m,a.d,d,k,q[a.d].t,v.t,q[j].t,a.pop,r.eligible,a.p.data(),x.data(),r.x.data(),r.offer.data(),r.priority.data()))throw logic_error("V19 frame");for(int i=0;i<POLICIES;i++)r.admit[i]=r.offer[i]==-2?-2:-1;pending.insert(rows.size());rows.push_back(move(r));}
 void settle(const Q*q,int j,hgaovl12::Evidence&evidence){for(auto it=pending.begin();it!=pending.end();){auto&r=rows[*it];if(q[j].t<q[r.f].t+32000){break;}r.y=evidence.packet(SourceQuoteView(q,j+1),r.f,r.f,j).v19;r.mature=j;own.push_back(*it);it=pending.erase(it);}}
public:
 bool enabled()const{return frame!=nullptr;}void bind(FrameFn f){if(!f||frame||received>=0)throw logic_error("V19 bind");frame=f;}
 void observe(const Q*q,int j,const hgaovl17::Connection&parent,hgaovl12::Evidence&evidence,int m,const SourceQuoteView&qmonth){if(!frame)return;if(received>=0&&j!=received+1)throw logic_error("V19 frontier");received=j;market_ready=false;if(m!=month)reset_month(j,m);
 if(!qmonth.empty()){size_t first=rows.size();int d=j-1;auto p=parent.issued_now();if(p){Anchor a{d,p->pop,p->mask,p->p};emit(q,j,a,0);for(auto&w:wait)w.push_back(a);}for(int k=1;k<=2;k++){auto&w=wait[k-1];while(!w.empty()){const auto&a=w.front();if(!(d>a.d&&(d-a.d>=(k==1?4:12)||q[d].t-q[a.d].t>=(k==1?250:1000))))break;emit(q,j,a,k);w.pop_front();}}
 if(first<rows.size())for(int v=0;v<POLICIES;v++){int best=-1;float val=-numeric_limits<float>::infinity();for(size_t i=first;i<rows.size();i++){auto&r=rows[i];if(r.eligible&&r.offer[v]>=0&&!selected[v].count(r.origin)&&r.priority[v]>val){best=i;val=r.priority[v];}}if(best<0)continue;auto&s=slots[v];auto it=min_element(s.begin(),s.end());if(*it>=q[d].t)continue;auto&r=rows[best];r.admit[v]=r.offer[v];selected[v].insert(r.origin);*it=q[j].t+30000;}}
 auto v=q[j];double mid=(v.b+v.a)/2.;for(auto&b:bar)b.add(v.t,mid);gaps.push_back(qmonth.empty()?0:gaps.back()+int(v.t-qmonth.back().t>2000));if(gaps.resident()>16)gaps.pop_front();settle(q,j,evidence);}
 array<Flow,3>& market_flow(){return flow;}
 void commit_flow(const Q&q,const SourceQuoteView&before){if(frame&&!before.empty()){auto &p=before.back();auto x=Flow::input(q,p);for(auto&f:flow)f.add(q.t,p.t,x);}}
 const Record& source_frame(size_t k)const{return rows.at(k);}
 int source_mature(size_t k)const{return own.at(k);}
 void retire(const Q*q,int64_t stable){while(!rows.empty()){const auto&r=rows.front();if(stable-q[r.f].t<=120000)break;if(pending.count(rows.first_index()))throw logic_error("V19 expired pending identity");rows.pop_front();}while(!own.empty()&&!rows.contains(own.front()))own.pop_front();if(stable>=next_selected_prune){next_selected_prune=stable+1000;for(auto&s:selected)while(!s.empty()&&stable-q[*s.begin()].t>120000)s.erase(s.begin());}}
 void report()const{size_t ids=0;for(const auto&s:selected)ids+=s.size();fprintf(stderr,"COOPERATIVE_V19 issued=%zu mature=%zu resident=%zu peak=%zu teachers_resident=%zu selected_resident=%zu row_bytes=%zu\n",rows.size(),own.size(),rows.resident(),rows.peak,own.resident(),ids,sizeof(Record));}
 size_t count(bool m)const{return m?own.size():rows.size();}
 bool read(bool mat,int k,int64_t c,int64_t*m,double*x,int32_t*o,float*pr,int32_t*y,int32_t*p)const{if(!frame||k<0||size_t(k)>=count(mat)||c>received||c<0||!m||!x||!o||!pr||!y||!p)return false;if(mat&&!own.contains(k))return false;size_t id=mat?size_t(own[k]):size_t(k);if(!rows.contains(id))return false;const auto&r=rows[id];if(r.f>c||(mat&&(r.mature<0||r.mature>=c)))return false;m[0]=r.origin;m[1]=r.d;m[2]=r.f;m[3]=r.k;m[4]=r.mature>=0&&r.mature<c?r.mature:-1;m[5]=r.pop;m[6]=r.mask;m[7]=r.m;m[8]=r.eligible;copy(r.x.begin(),r.x.end(),x);copy(r.offer.begin(),r.offer.end(),o);copy(r.admit.begin(),r.admit.end(),o+POLICIES);copy(r.priority.begin(),r.priority.end(),pr);copy(r.p.begin(),r.p.end(),p);if(m[4]>=0)copy(r.y.begin(),r.y.end(),y);else fill(y,y+TARGETS,-100000);return true;}
};
}
