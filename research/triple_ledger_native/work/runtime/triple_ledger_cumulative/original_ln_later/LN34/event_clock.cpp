// Event-driven challenger: the fixed-entry virtual ledger is unchanged.
#define main lifecycle_main
#include "lifecycle.cpp"
#undef main
struct Track{I ordinal;int side=0;unsigned seen=0;bool exhausted[2]{};};
#pragma pack(push,1)
struct Event{I t,f;float x[76];float y[16];};
#pragma pack(pop)
int main(int argc,char**argv){try{if(argc!=4)return 2;auto q=load<Quote>(argv[1]);auto a=load<Anchor>(argv[2]);ofstream out(argv[3],ios::binary);if(!out)return 3;Engine e;deque<Track> tracks;size_t k=0,j=0,n=0;I emitted=-1000000;
while(j<q.size()){I t=q[j].t;do{e.observe(q[j]);while(!tracks.empty()&& (e.r.empty()||tracks.front().ordinal<e.r.front().ordinal))tracks.pop_front();while(k<a.size()&&a[k].t==q[j].t){e.add(a[k].side);tracks.push_back(Track{e.ordinal});++k;}if(k<a.size()&&a[k].t<q[j].t)throw runtime_error("anchor missing");++j;}while(j<q.size()&&q[j].t==t);if(e.r.size()!=tracks.size())throw runtime_error("track alignment");if(j==q.size())break;
float best=0,bu=0,sel_age=0,sel_margin=0,sel_gap=0;int kind=-1,direction=0,events[8]{};for(size_t i=0;i<e.r.size();++i){const auto&v=e.r[i];auto&tr=tracks[i];I age=t-v.t;if(!v.valid||age<500||age>=WINDOW||v.exit_ord[0]<0||tr.ordinal!=v.ordinal)continue;float buy=v.optimal(1),sell=v.optimal(-1),margin=abs(buy-sell);int d=buy>=sell?1:-1;float u=max(buy,sell),gap=d==1?float(v.exit_price[0]-e.now.b):float(e.now.a-v.exit_price[1]);int s=d==1?0:1;auto signal=[&](int ty,int dr,float strength){unsigned flag=1u<<(ty*2+(dr<0));if(tr.seen&flag)return;tr.seen|=flag;events[ty*2+(dr<0)]++;float score=strength/(20.f+float(e.now.a-e.now.b));if(score>best){best=score;kind=ty;direction=dr;bu=u;sel_age=float(age)*.001f;sel_margin=margin;sel_gap=gap;}};
if(margin>=25&&u>=20){if(tr.side==0){signal(0,d,margin);tr.side=d;}else if(tr.side!=d){signal(1,d,margin);tr.side=d;}}
if(u>=50&&margin>=20){float cut=max(25.f,.35f*u);if(!tr.exhausted[s]&&gap>=cut){signal(2,-d,gap);tr.exhausted[s]=true;}else if(tr.exhausted[s]&&gap<=max(10.f,.15f*u)){signal(3,d,u-gap);tr.exhausted[s]=false;}}
}
if(kind<0||t-emitted<250){continue;}emitted=t;Event ev{};ev.t=t;ev.f=q[j].t;auto z=state(e);copy(z.begin(),z.end(),ev.x);ev.x[64]=float(direction);ev.x[65]=float(kind);ev.x[66]=best;ev.x[67]=bu;ev.x[68]=sel_age;ev.x[69]=sel_margin;ev.x[70]=sel_gap;ev.x[71]=float(e.now.a-e.now.b);for(int ty=0;ty<4;++ty)ev.x[72+ty]=float(events[ty*2]-events[ty*2+1]);auto y=outcome(q,j);copy(y.begin(),y.end(),ev.y);out.write((char*)&ev,sizeof(ev));++n;
}cerr<<"events="<<n<<" anchors="<<k<<" max_ring="<<e.max_size<<"\n";return out?0:4;}catch(exception&x){cerr<<x.what()<<'\n';return 5;}}
