#pragma once
namespace hgearly {
using namespace std;using Q=hgstage19::Q;
#include "early_math.inc"
struct Frame{int64_t ordinal=-1;float x[1368]{};};
struct Event{int64_t ordinal=-1,confirmed=-1;int32_t reason=0,pad=0;float x[220]{};};
static_assert(sizeof(Frame)==5480 && sizeof(Event)==904);
class Observer {
 vector<Q> q;Events events;Directional directional;vector<int32_t> origins;vector<Frame> rows;vector<Event> independent;size_t cursor=0;int64_t last=-1;bool active=false;
public:
 bool enabled()const{return active;}int64_t frontier()const{return last;}
 void init(const int32_t*d,size_t n){if(active||!d||!n)throw invalid_argument("early init");origins.assign(d,d+n);for(size_t i=0;i<n;i++)if(d[i]<0||(i&&d[i]<=d[i-1]))throw invalid_argument("early origin order");rows.resize(n);active=true;}
 void receive(int i,int64_t t,int b,int a){if(!active)return;if(i!=last+1||a<b||(i&&t<q.back().t))throw logic_error("early chronology");if(!independent.empty()&&independent.back().confirmed<0)independent.back().confirmed=i;q.push_back({t,b,a});int reason=events.step(q,i);directional.step(q,i);bool nat=cursor<origins.size()&&origins[cursor]==i;
 if(nat){auto&e=rows[cursor++];e.ordinal=i;sequence(q,i,e.x);decision6(q,i,e.x+210);geometry7(q,i,e.x+390);path(q,i,e.x+582);resilience9(q,i,e.x+654);features10(q,i,e.x+718);events.emit(q,i,e.x+778);trajectory(q,i,e.x+838);directional.emit(q,i,e.x+1208);}
 if(reason&&!nat){Event e{};e.ordinal=i;e.reason=reason;events.emit(q,i,e.x);directional.emit(q,i,e.x+60);independent.push_back(e);}
 if(cursor<origins.size()&&origins[cursor]<i)throw logic_error("missed early origin");last=i;}
 bool read(int d,int64_t cutoff,Frame&out)const{if(cutoff>last)return false;auto it=lower_bound(origins.begin(),origins.end(),d);if(it==origins.end()||*it!=d)return false;auto&e=rows[it-origins.begin()];if(e.ordinal<0||e.ordinal>cutoff)return false;out=e;return true;}
 int event_count(int64_t cutoff)const{if(cutoff>last)return 0;return upper_bound(independent.begin(),independent.end(),cutoff,[](int64_t d,const Event&e){return d<e.ordinal;})-independent.begin();}
 bool read_event(int row,int64_t cutoff,Event&out)const{if(row<0||row>=event_count(cutoff))return false;out=independent[row];if(out.confirmed>cutoff)out.confirmed=-1;return true;}
};
}
