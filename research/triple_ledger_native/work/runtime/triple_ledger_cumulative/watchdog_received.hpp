#pragma once
// The independent timer is simulated at last observed quote + source GAP. A
// resumed quote witnesses it; no new quote or execution is invented at timer time.
namespace hgwatch {
struct Record {std::array<int64_t,18> m{};std::array<double,8> v{};};
struct Journal {
 bool enabled=false;std::vector<Record> rows;std::map<int,int> requests;
 void timer(const Position&p,const Q*q,int j,int64_t stale,int latency){if(!enabled)return;Record r;r.m={0,p.i,p.f,p.s,j,j,j-1,q[j-1].t,stale,-1,q[j].t,p.due,p.session_flatten,p.units,latency,p.phase,0,0};r.v={double(q[j-1].b),double(q[j-1].a),double(cash(q,p.f,j-1,p.s)),double(p.margin),double(q[j].t-q[j-1].t),0,0,0};if(!requests.emplace(p.i,int(rows.size())).second)throw std::logic_error("duplicate watchdog request");rows.push_back(r);}
 void settle(const Position&p,const Q*q,int j,int net,double before,double after){if(!enabled)return;auto it=requests.find(p.i);if(it==requests.end())return;const auto&req=rows[it->second];if(p.order.ord!=-1||p.order.t!=req.m[8])throw std::logic_error("watchdog order overwritten");Record r=req;r.m[0]=1;r.m[4]=j;r.m[5]=j+1;r.m[9]=j;r.m[10]=q[j].t;r.m[15]=p.phase;r.m[16]=p.gap;r.m[17]=q[j].t-q[p.f].t>=MAXAGE;r.v[5]=net;r.v[6]=before;r.v[7]=after;rows.push_back(r);requests.erase(it);}
 bool read(int i,int64_t c,int frontier,int64_t*m,double*v)const{if(!enabled||i<0||size_t(i)>=rows.size()||c<0||c>=frontier||!m||!v)return false;auto&r=rows[i];if(r.m[5]>=c)return false;std::copy(r.m.begin(),r.m.end(),m);std::copy(r.v.begin(),r.v.end(),v);return true;}
};}
