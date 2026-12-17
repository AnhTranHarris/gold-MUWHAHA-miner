#pragma once
namespace hgpass {
using namespace std; using Q=hgstage19::Q;
#include "passage_math.inc"
struct Prefix {vector<int64_t> sg,ab,sp;void add(const Q&v,const Q&old){int d=v.b+v.a-old.b-old.a;sg.push_back(sg.empty()?0:sg.back()+(d>0)-(d<0));ab.push_back(ab.empty()?0:ab.back()+abs(d));sp.push_back((sp.empty()?0:sp.back())+v.a-v.b);}};
struct Event {int64_t ordinal=-1,confirmed=-1;int32_t eligible=-1,valid=0;float x[104]{},regime[84]{},score[10]{};};
using Predict=int(*)(int,const float*,const float*,float*);
struct Pending {int d,c,f;Q base;bool gap=false;int y[2]{};float duration[2]{1,1};};
class Observer {
 vector<Q> q;Prefix pre;array<Horizon,6> h;array<deque<Pending>,3> pending;vector<int32_t> origins;vector<Event> rows;array<hgstage19::W,6> regime{hgstage19::W(30000),hgstage19::W(180000),hgstage19::W(900000),hgstage19::W(1800000),hgstage19::W(3600000),hgstage19::W(14400000)};size_t cursor=0;int64_t last=-1;bool active=false;Predict predict=nullptr;
 pair<int,int> features(int d,array<float,104>&x){
#include "passage_emit.inc"
 }
public:
 bool enabled()const{return active;}int64_t frontier()const{return last;}
 void init(const int32_t*d,size_t n,Predict cb){if(active||!d||!n)throw invalid_argument("passage init");origins.assign(d,d+n);for(size_t i=0;i<n;i++)if(d[i]<0||(i&&d[i]<=d[i-1]))throw invalid_argument("passage origin order");rows.resize(n);predict=cb;active=true;}
 void receive(int i,int64_t t,int b,int a){if(!active)return;if(i!=last+1||a<b||(i&&t<q.back().t))throw logic_error("passage quote chronology");Q v{t,b,a},old=i?q.back():v;bool gap=i&&t-old.t>2000;pre.add(v,old);q.push_back(v);for(auto&w:regime)w.add(q,i);
 if(cursor&&rows[cursor-1].ordinal==i-1){rows[cursor-1].confirmed=i;rows[cursor-1].eligible=!gap;}
 for(int k=0;k<3;k++){int ev=k==0?4:k==1?12:48,ms=k==0?250:k==1?1000:3000;auto&queue=pending[k];for(auto&z:queue){z.gap|=gap;if(t<=z.base.t+ms)for(int m=0;m<2;m++)if(!z.y[m]){int add=m*20;if(v.b-z.base.a-2>add){z.y[m]=1;z.duration[m]=float(t-z.base.t)/ms;}else if(z.base.b-v.a-2>add){z.y[m]=2;z.duration[m]=float(t-z.base.t)/ms;}}}while(!queue.empty()&&(i>=queue.front().d+ev||t>=queue.front().base.t+ms)){auto z=queue.front();queue.pop_front();for(int m=0;m<2;m++)h[2*k+m].q.push_back({i,z.c,z.f,z.gap?-1:z.y[m],z.duration[m]});}}
 if(cursor<origins.size()&&origins[cursor]==i){auto&e=rows[cursor];e.ordinal=i;array<float,104>x{};auto [c,f]=features(i,x);copy(x.begin(),x.end(),e.x);float*p=e.regime;for(auto&w:regime)w.feat(q,i,p);if(p!=e.regime+84)throw logic_error("passage regime width");if(predict){int rc=predict(i,e.x,e.regime,e.score);if(rc<0)throw runtime_error("passage callback");e.valid=rc;for(float z:e.score)if(!isfinite(z))throw runtime_error("nonfinite passage forecast");}for(auto&queue:pending)queue.push_back({i,c,f,v});++cursor;}
 if(cursor<origins.size()&&origins[cursor]<i)throw logic_error("missed passage origin");last=i;
 }
 bool read(int d,int64_t cutoff,Event&out)const{if(cutoff>last)return false;auto it=lower_bound(origins.begin(),origins.end(),d);if(it==origins.end()||*it!=d)return false;auto&e=rows[it-origins.begin()];if(e.ordinal<0||e.ordinal>cutoff)return false;out=e;if(out.confirmed>cutoff){out.confirmed=-1;out.eligible=-1;}return true;}
};
}
