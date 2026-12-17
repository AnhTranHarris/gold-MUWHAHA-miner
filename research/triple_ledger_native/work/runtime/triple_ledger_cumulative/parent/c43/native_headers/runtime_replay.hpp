#pragma once
// Native full-lifecycle observer integration for historical QA. Not a production
// broker adapter: corrective outcomes are supplied by validated fork receipts and
// read only after their event-time horizons are reached in the original stream.
#include "live_evidence.cpp"
using hg_evidence::hg_new; using hg_evidence::hg_free; using hg_evidence::hg_clock; using hg_evidence::hg_begin; using hg_evidence::hg_record; using hg_evidence::hg_publish; using hg_evidence::hg_pending;
struct RuntimeFeed {
 int64_t i,h,side,token,expected_base,expected_maturity;
 int64_t opp_status,opp_dk,opp_pk,opp_direct,opp_portfolio;
 int64_t ab_status,ab_dk,ab_pk,ab_direct,ab_portfolio;
};
static_assert(sizeof(RuntimeFeed)==16*sizeof(int64_t));
static const RuntimeFeed* rt_feed=nullptr;static int rt_n=0;static int64_t* rt_results=nullptr;static int rt_room=0,rt_written=0,rt_started=0,rt_completed=0,rt_error=0,rt_pending=0;
extern "C" int hg_rt_config(const RuntimeFeed*f,int n,int64_t*out,int room){if(n<0||n>10000||room<n||(n&&(!f||!out)))return 0;rt_feed=f;rt_n=n;rt_results=out;rt_room=room;rt_written=rt_started=rt_completed=rt_error=rt_pending=0;return 1;}
extern "C" int hg_rt_stat(int k){switch(k){case 0:return rt_started;case 1:return rt_completed;case 2:return rt_written;case 3:return rt_error;case 4:return rt_pending;default:return -1;}}
struct RuntimeReplay {
 void* p=nullptr;int cursor=0;std::priority_queue<std::pair<int64_t,int>,std::vector<std::pair<int64_t,int>>,std::greater<std::pair<int64_t,int>>> due;
 RuntimeReplay(){if(rt_n){p=hg_new(std::max(1,rt_n),1);if(!p)rt_error=1;}}
 RuntimeReplay(const RuntimeReplay& x):p(x.p?static_cast<void*>(new hg_evidence::Bridge(*static_cast<hg_evidence::Bridge*>(x.p))):nullptr),cursor(x.cursor),due(x.due){}
 ~RuntimeReplay(){if(p)hg_free(p);}
 void finish_state(){if(p)rt_pending=int(hg_pending(p));}
 bool start_needed(int i)const{return p&&!rt_error&&cursor<rt_n&&rt_feed[cursor].i==i;}
 bool finish_needed(int64_t now)const{return p&&!rt_error&&!due.empty()&&due.top().first<=now;}
 void clock(int j,int64_t now){if(!p||rt_error)return;if(!hg_clock(p,int64_t(j)+1,j,now)){rt_error=2;return;}if(rt_written<rt_room){int n=hg_publish(p,rt_results+12LL*rt_written,rt_room-rt_written);if(n<0){rt_error=3;return;}rt_written+=n;}}
 void begin(int i,int side,int64_t now,int64_t equity){while(start_needed(i)){auto&f=rt_feed[cursor];if(f.side!=side||f.expected_base!=equity||!hg_begin(p,cursor+1,uint64_t(f.token),side,int(f.h))){rt_error=4;return;}due.push({now+(f.h?180000:30000),cursor});++cursor;++rt_started;}}
 template<class Row>void finish(int j,int64_t now,int64_t equity,Row row){while(finish_needed(now)){int k=due.top().second;due.pop();auto&f=rt_feed[k];auto*r=row(int(f.i));if(j!=f.expected_maturity){rt_error=5;return;}int dk=r[14]>0&&r[1]<=j,st=dk?1:r[0]==1?3:2;int64_t d=dk?r[5]:0,v=equity-f.expected_base;auto id=uint64_t(k+1),token=uint64_t(f.token);if(hg_record(p,id,token,int(f.side),st,2,dk,1,d,v)!=1||hg_record(p,id,token,1-int(f.side),int(f.opp_status),3,int(f.opp_dk),int(f.opp_pk),f.opp_direct,f.opp_portfolio)!=1||hg_record(p,id,token,2,int(f.ab_status),3,int(f.ab_dk),int(f.ab_pk),f.ab_direct,f.ab_portfolio)!=1){rt_error=6;return;}++rt_completed;}}
};
