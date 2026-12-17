#pragma once
#include <map>
namespace hgplerci {
// Source records only, with independent execution and availability ordinals.
// Kinds: 0 early policy decision, 1 settlement, 2 gap request, 3 cliff decision,
// 4 actual cliff error, 5 positive corrective cliff witness, 6 release callback, 7 transport forecast, 8 admission utility.
struct Record {std::array<int64_t,12> m{};std::array<double,60> v{};};
struct TransportCapture {std::array<double,23> values{};bool present=false;};
inline thread_local TransportCapture* transport_capture=nullptr;
struct CaptureScope {TransportCapture* old;explicit CaptureScope(TransportCapture* p):old(transport_capture){transport_capture=p;}~CaptureScope(){transport_capture=old;}};
struct Journal {
 bool enabled=false;std::vector<Record> rows;std::map<std::pair<int,int>,std::pair<int,int>> opened;
 void add(int kind,int id,int f,int s,int j,int ev,int mark,int act,int units,int64_t ready,int64_t ms,std::initializer_list<double> data){if(!enabled)return;Record r;r.m={kind,id,f,s,j,ev,mark,act,units,ready,ms,int64_t(data.size())};std::copy(data.begin(),data.end(),r.v.begin());rows.push_back(r);}
 void add_release(int id,int f,int s,int j,int ev,int mark,int act,int units,int64_t ready,int64_t ms,const double*v,int n){if(!enabled||n!=60)return;Record r;r.m={6,id,f,s,j,ev,mark,act,units,ready,ms,n};std::copy_n(v,n,r.v.begin());rows.push_back(r);}
 void add_transport(int id,int f,int s,int j,int ev,int mark,int act,int units,int64_t ms,const TransportCapture& v){if(!enabled||!v.present)return;Record r;r.m={7,id,f,s,j,ev,mark,act,units,j,ms,23};std::copy(v.values.begin(),v.values.end(),r.v.begin());rows.push_back(r);}
 void remember(int f,int s,int id,int units){if(enabled)opened[{f,s}]={id,units};}
 void add_corrective(int f,int s,int j,int role,int actual,int alt,double reserve,double mark,double age,double regret,int64_t ms){if(!enabled)return;auto it=opened.find({f,s});if(it==opened.end())return;add(5,it->second.first,f,s,j,role,actual,alt,it->second.second,j+1,ms,{reserve,mark,age,regret});}
 bool read(int i,int64_t c,int frontier,int64_t*m,double*v)const{if(!enabled||i<0||size_t(i)>=rows.size()||c<0||c>=frontier||!m||!v)return false;auto&r=rows[i];if(r.m[9]>=c)return false;std::copy(r.m.begin(),r.m.end(),m);std::copy(r.v.begin(),r.v.end(),v);return true;}
};
}
