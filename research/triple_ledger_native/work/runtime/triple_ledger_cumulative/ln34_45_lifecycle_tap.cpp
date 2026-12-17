// Observe original holding, event, competing-risk, and asymmetric entry states.
// A record-specific endpoint caps all observed states and labels.
#include "original_ln_later/LN43/event43.hpp"
#define SEQUENCE_NO_MAIN
#include "original_ln_later/LN45/sequence.cpp"
#define main ln43_scan_main
#include "original_ln_later/LN43/scan.cpp"
#undef main
#pragma pack(push,1)
struct PathKey{I fill,end;int side,book;};
struct TapRow{int path,kind,stage,horizon;I observed,due,exit;float x[58];float delta;int cause,known;};
#pragma pack(pop)
int main(int argc,char**argv){try{if(argc!=5)return 2;auto q=read44<Quote>(argv[1]);auto keys=read44<PathKey>(argv[2]);std::ofstream out(argv[3],std::ios::binary),entry(argv[4],std::ios::binary);for(size_t k=0;k<keys.size();++k){auto a=keys[k];if(a.fill<=0||a.end<a.fill||size_t(a.end)>=q.size()||(a.side!=1&&a.side!=-1))return 3;auto e=q[a.fill];auto v=sequence(q,a.fill-1,a.side);auto p=pre(q,a.fill,a.side);entry.write((char*)v.data(),64*4);entry.write((char*)p.data(),20*4);entry.write((char*)(v.data()+64),200*4);
 State43 s;s.start(e,a.side);Event43 ev;ev.start(e,a.side);size_t h42=0,h43=0,h44=0;bool gap=false;auto emit=[&](int kind,int stage,int horizon,I obs,I due,I ex,const float* x,int n,float delta,int cause,bool known){TapRow r{};r.path=k;r.kind=kind;r.stage=stage;r.horizon=horizon;r.observed=obs;r.due=due;r.exit=ex;std::copy_n(x,n,r.x);r.delta=delta;r.cause=cause;r.known=known;out.write((char*)&r,sizeof(r));};
 for(I j=a.fill+1;j<=a.end&&q[j].t<=e.t+30000;++j){auto cur=q[j];if(cur.t-s.h.last.t>MAX_GAP){gap=true;break;}while(h42<Hold42::S&&e.t+Hold42::clock[h42]<=cur.t){I due=e.t+Hold42::clock[h42];auto x=s.h.features(due);emit(42,h42,0,j-1,due,j,x.data(),17,float(s.h.value(cur))/100,0,true);++h42;}
 while(h43<State43::S&&e.t+State43::clock[h43]<=cur.t){I due=e.t+State43::clock[h43];auto x=s.features(due);emit(43,h43,0,j-1,due,j,x.data(),33,float(s.h.value(cur))/100,0,true);++h43;}
 while(h44<CLOCK44.size()&&e.t+CLOCK44[h44]<=cur.t){I due=e.t+CLOCK44[h44];int immediate=s.h.value(cur),b=barrier44(s);for(int h:{1000,3000}){auto x=features44(s,q,j-1,due,h);I z=j,end=due+h;int cause=0;bool good=cur.t<=due+2000;while(good&&z<=a.end&&q[z].t<end){if(z>j&&q[z].t-q[z-1].t>MAX_GAP){good=false;break;}int d=s.h.value(q[z])-immediate;if(d>=b||d<=-b){cause=d>=b?1:-1;++z;break;}++z;}good=good&&z<=a.end&&q[z].t<=e.t+30000&&q[z].t<=end+2000&&(z==j||q[z].t-q[z-1].t<=MAX_GAP);emit(44,h44,h,j-1,due,good?z:-1,x.data(),58,good?float(s.h.value(q[z])-immediate)/100:0,cause,good); }++h44;}
 s.observe(cur);ev.observe(cur);if(ev.evaluation(cur)){auto x=ev.features();emit(430,0,0,j,cur.t,-1,x.data(),41,0,0,false);}}
 // endpoint-limited, no future state observations even for Actual records.
 }
 return out&&entry?0:4;}catch(std::exception&e){std::cerr<<e.what()<<'\n';return 5;}}
