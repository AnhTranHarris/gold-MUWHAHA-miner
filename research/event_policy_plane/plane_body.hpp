// One pending source event, shared among the 16 V6, 24 V7 and 16 adaptive
// V8 policies. Every policy retains its own independent state and outputs.
struct Input {
 Row row{};Feature f{};seven::Heads h[2]{};Out par7[2]{};
 eight::Pred p8[2]{};eight::Feature geo{};Out par8[2][4]{};
 double robust[2][2]{},score[2][2]{},threshold[2][2]{},side[2][2]{};
 size_t id=0;
};
struct Pending {
 Input x;array<int8_t,16> s6{};array<int8_t,24> s7{};array<int8_t,12> s8{};
 eight::Feedback fdb[2][2]{};
};
struct Month {
 int id;Book books[9]{};StreamBook streams[7]{};seven::Memory m7[2][12]{};
 int64_t base[3]{-1,-1,-1},slots6[16][3],slots7[2][12][3],slots8[2][2][3];
 explicit Month(int m):id(m){for(auto&s:slots6)fill_n(s,3,-1);for(auto&m:slots7)for(auto&s:m)fill_n(s,3,-1);for(auto&m:slots8)for(auto&s:m)fill_n(s,3,-1);}
};
struct Plane {
 unique_ptr<Month> month[2];eight::Engine e8[2][6]{};eight::Experts x8[2][2]{};
 vector<Pending> queue;size_t head=0,cursor=0,preview_size=0;int lastfill=-1,frontier=-1;
 Journal journal;bool preview=false;uint64_t commits=0,previews=0,matures=0,rewinds=0,maxpending=0;
 Month& bank(int64_t t){int id=aovl_source_month(t);for(auto&m:month)if(m&&m->id==id)return *m;int k=!month[0]?0:!month[1]?1:month[0]->id<month[1]->id?0:1;month[k]=make_unique<Month>(id);return *month[k];}
 void base_select(Month&m,Row&z,double threshold){
  z.sel=0;if(z.p[1+z.base_side]<threshold)return;touch(m.base);
  for(auto&s:m.base)if(s<z.dt){if(z.t-z.dt>2000)s=z.dt+2000;else{z.sel=1;s=z.t+30000;}break;}
 }
 static void put(float*out,int k,Out o){out[4*k]=o.side;out[4*k+1]=o.score;out[4*k+2]=o.actual;out[4*k+3]=o.virt;}
 void stage6(Input&x,double threshold,float*out,Pending*pending=nullptr){
  auto&m=bank(x.row.dt);auto&z=x.row;base_select(m,z,threshold);
  for(int k=0;k<16;k++){Out a=k<9?fixed_step(m.books[k],m.slots6[k],z,policies[k]):stream_step(m.streams[k-9],m.slots6[k],z,x.f,k-9);put(out,k,a);if(pending)pending->s6[k]=a.side;}
 }
 void stage7(Input&x,float*out,Pending*pending=nullptr){
  auto&m=bank(x.row.dt);for(int md=0;md<2;md++)for(int k=0;k<12;k++){Out a=seven::policy_step(m.m7[md][k],m.slots7[md][k],x.row,x.h[md],x.par7[md],x.par7[1],seven::pol[k]);put(out,12*md+k,a);if(pending)pending->s7[12*md+k]=a.side;}
 }
 void stage8(Input&x,float*out,Pending*pending=nullptr){
  auto&m=bank(x.row.dt);int mo=m.id%12+1;auto&z=x.row;
  for(int md=0;md<2;md++){
   auto b=x.par8[md];auto o=out+48*md;
   for(int k=0;k<6;k++){auto a=eight::route_step(e8[md][k],z,x.p8[md],b[0],mo,k);put(o,k,a);if(pending)pending->s8[6*md+k]=a.side;}
   for(int k=0;k<2;k++){eight::Feedback f{};f.side=-1;auto a=eight::expert_step(x8[md][k],z,x.p8[md],x.geo,b,mo,k,f);put(o,6+k,a);if(pending)pending->fdb[md][k]=f;}
   for(int k=0;k<2;k++){double sc=x.robust[md][k];put(o,8+k,{b[0].side<0?-1:sc>0?1-b[0].side:b[0].side,b[0].side<0?0.f:float(sc),0,0});
    Out v=b[0];if(mo>1){double sc=x.score[md][k];v={-1,float(sc),0,0};if(sc>=x.threshold[md][k]){auto&s=m.slots8[md][k];touch(s);for(auto&slot:s)if(slot<z.dt){if(z.t-z.dt>2000)slot=z.dt+2000;else{v.side=int(x.side[md][k]);slot=z.t+30000;}break;}}}put(o,10+k,v);
   }
  }
 }
 template<class Label>void mature(int64_t t,Label label){
  touch(head);while(head<queue.size()&&queue[head].x.row.t+32000<=t){
   auto&p=queue[head++];Row r=p.x.row;label(p.x.id,r);
   if(r.valid){auto&m=bank(t);if(aovl_source_month(r.dt)==m.id){
    for(int k=3;k<9;k++)if(p.s6[k]>=0)learn(m.books[k],r,p.s6[k],t);
    for(int k=0;k<7;k++)if(p.s6[k+9]>=0)update(m.streams[k],r,p.x.f,p.s6[k+9],t);
    for(int md=0;md<2;md++)for(int k=5;k<12;k++)if(p.s7[12*md+k]>=0)seven::learn(m.m7[md][k],r,p.x.h[md],p.s7[12*md+k],t);
   }
   for(int md=0;md<2;md++){for(int k=4;k<6;k++)if(p.s8[6*md+k]>=0)e8[md][k].learn(r,p.s8[6*md+k],t);for(int k=0;k<2;k++){auto f=p.fdb[md][k];if(f.side>=0){f.valid=r.valid;copy_n(r.y,2,f.y);x8[md][k].learn(f,t);}}}
   }
   if(!active)matures++;
  }
 }
 template<class Label>void commit(Input x,double th,Label label){
  mature(x.row.dt,label);Pending p{};p.x=x;float a[96];stage6(x,th,a,&p);stage7(x,a,&p);stage8(x,a,&p);queue.push_back(std::move(p));
  if(!active){commits++;maxpending=max<uint64_t>(maxpending,queue.size()-head);}
 }
 template<class Probes,class Make,class Label>bool begin(int d,int64_t t,const Probes&ps,Make make,Label label,double th){
  if(preview)throw runtime_error("source transaction still open");
  if(lastfill>d){rewinds++;return false;}
  for(;cursor<ps.size();cursor++){
   auto&p=ps[cursor];if(p.fill<0||p.fill>=d)break;if(p.fill==lastfill)continue;lastfill=p.fill;commit(make(cursor),th,label);
  }
  // All complete events expire after their 32-second maturity. Compact only
  // the already-consumed prefix, not the market or opportunity population.
  if(head>=64){queue.erase(queue.begin(),queue.begin()+head);head=0;}
  // One received-quote slack permits a one-tick backwards query without replay.
  preview_size=queue.size();preview=true;active=&journal;previews++;
  int f=lastfill;for(size_t i=cursor;i<ps.size();i++){auto&p=ps[i];if(p.fill<0||p.fill>d)break;if(p.fill==f)continue;f=p.fill;commit(make(i),th,label);}
  mature(t,label);frontier=d;return true;
 }
 void end(){if(!preview)return;journal.restore();queue.resize(preview_size);active=nullptr;preview=false;}
 Plane()=default;
 Plane(const Plane&o):queue(o.queue),head(o.head),cursor(o.cursor),preview_size(o.preview_size),lastfill(o.lastfill),frontier(o.frontier),commits(o.commits),previews(o.previews),matures(o.matures),rewinds(o.rewinds),maxpending(o.maxpending){
  if(o.preview)throw runtime_error("cannot clone provisional source transaction");
  for(int k=0;k<2;k++)if(o.month[k])month[k]=make_unique<Month>(*o.month[k]);
  memcpy(e8,o.e8,sizeof(e8));memcpy(x8,o.x8,sizeof(x8));
 }
 ~Plane(){end();}
};
struct PlaneHolder {
 unique_ptr<Plane> p;PlaneHolder()=default;PlaneHolder(const PlaneHolder&o):p(o.p?make_unique<Plane>(*o.p):nullptr){}
 PlaneHolder&operator=(const PlaneHolder&o){if(this!=&o)p=o.p?make_unique<Plane>(*o.p):nullptr;return *this;}
 explicit operator bool()const{return bool(p);}Plane*operator->(){return p.get();}const Plane*operator->()const{return p.get();}
 PlaneHolder&operator=(unique_ptr<Plane>x){p=move(x);return *this;}
};
} // namespace tl_event_policy
