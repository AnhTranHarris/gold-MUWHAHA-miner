#pragma once
namespace hgstruct {
using namespace std;using Q=hgstage19::Q;
#include "structural_math.inc"
struct Frame{int64_t ordinal=-1;int32_t mask13=0,mask14=0;float x13[52]{},x14[72]{},x15[84]{},x16[140]{},v1[300]{},score13[40]{},score14[22]{},score15[36]{},score16[172]{};int32_t valid=0,admission16[2]{},pad=0;};
using Predict=int(*)(int,const Q*,Frame*);
class Observer{
 vector<Q> q;V13 v13;V14 v14;vector<int32_t> origins;vector<Frame> rows;size_t cursor=0;int64_t last=-1;bool active=false;Predict predict=nullptr;
public:
 bool enabled()const{return active;}int64_t frontier()const{return last;}
 void init(const int32_t*d,size_t n,Predict cb){if(active||!d||!n)throw invalid_argument("structural init");origins.assign(d,d+n);for(size_t i=0;i<n;i++)if(d[i]<0||(i&&d[i]<=d[i-1]))throw invalid_argument("structural origin order");rows.resize(n);predict=cb;active=true;}
 void receive(int i,int64_t t,int b,int a){if(!active)return;if(i!=last+1||a<b||(i&&t<q.back().t))throw logic_error("structural chronology");q.push_back({t,b,a});float x13[52],x14[72];int m13=v13.step(q,i,x13),m14=v14.step(q,i,x14);
 if(cursor<origins.size()&&origins[cursor]==i){auto&e=rows[cursor];e.ordinal=i;e.mask13=m13;e.mask14=m14;copy_n(x13,52,e.x13);copy_n(x14,72,e.x14);topology(q,i,e.x15);structure(q,i,e.x16);if(predict){e.valid=predict(i,q.data(),&e);if(e.valid<0)throw runtime_error("structural callback");}++cursor;}
 if(cursor<origins.size()&&origins[cursor]<i)throw logic_error("missed structural origin");last=i;}
 bool read(int d,int64_t cutoff,Frame&out)const{if(cutoff>last)return false;auto it=lower_bound(origins.begin(),origins.end(),d);if(it==origins.end()||*it!=d)return false;auto&e=rows[it-origins.begin()];if(e.ordinal<0||e.ordinal>cutoff)return false;out=e;return true;}
};
}
