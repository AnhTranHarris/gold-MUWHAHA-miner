// A single native received-quote clock: source -> real execution -> settled
// feedback and independently matured virtual objectives. No training/reweighting.
#include "execution_core.hpp"
#include "../native_cooperation/range_books.hpp"
#include "shared_hft.hpp"
#include "shared_protection.hpp"
#include "../native_protection/release.hpp"
extern "C" void scan(const Q*,int,const int*,const int*,const int8_t*,const int*,int,float*,int*,int*,int*,int*,int);
struct Lifecycle {int64_t id,fill,decision_quote,received_quote,time,side,units,unit_cash,kind;};
struct Issue {int d=-1,side=-1,group=0,ordinal=-1;I issued=0;Pub pub;};
struct Receiver {
 Recip& links;op_sink::ReceiptSink output;Issue pending,live;bool active=false;size_t fills=0,settled=0;I frontier=0;bool publish_actual=true;
 Receiver(Recip&r,const string&out,bool publish=true):links(r),publish_actual(publish),output(out+".lifecycle",ios::binary){}
 static int receive(void*p,const Lifecycle*e){
  auto&r=*static_cast<Receiver*>(p);
  if(e->time!=r.frontier||e->side<0||e->side>1)return 0;
  if(e->kind==1){if(r.active||e->fill!=r.pending.d+1||e->decision_quote!=r.pending.d||e->id/2!=r.pending.ordinal||e->side!=r.pending.side)return 0;r.live=r.pending;r.active=true;++r.fills;}
  else if(e->kind==2){if(!r.active||e->id/2!=r.live.ordinal||e->fill!=r.live.d+1||e->side!=r.live.side)return 0;
   EventEvidence x{r.live.issued,r.live.group,r.live.pub,{}};x.target.ok[ABOOK][e->side][1]=true;x.target.v[ABOOK][e->side][1]=e->unit_cash>0;if(r.publish_actual)r.links.publish(x,e->time,ABOOK);r.active=false;++r.settled;
  }else return 0;
  r.output.write((const char*)e,sizeof *e);return bool(r.output);
 }
};
struct R61Packet {
 const bool enabled=!(getenv("TL_LEAN_REPLAY")&&string(getenv("TL_LEAN_REPLAY"))=="1");void* lib=nullptr;using Infer=int(*)(int,int,const float*,const float*,double*);Infer infer;int month;op_sink::ReceiptSink out;size_t count=0;
 R61Packet(const string&libpath,const string&bank,int m,const string&path):month(m),out(path+".r61",ios::binary){
  if(!enabled)return;lib=dlopen(libpath.c_str(),RTLD_NOW|RTLD_LOCAL);if(!lib)throw runtime_error(dlerror());
  auto load=reinterpret_cast<int(*)(const char*)>(dlsym(lib,"route_load"));infer=reinterpret_cast<Infer>(dlsym(lib,"native_r61_static"));
  if(!load||!infer||!load(bank.c_str())||m!=9)throw runtime_error("source bank availability not verified");
 }
 void publish(int i,int group,const float*dc,const float*g){if(!enabled||!group)return;double frame[631];if(!infer(month,group,dc,g,frame))throw runtime_error("R61 native inference");for(double x:frame)if(!isfinite(x))throw runtime_error("R61 finite");int64_t meta[]={i,group};out.write((char*)meta,sizeof meta);out.write((char*)(frame+542),89*sizeof(double));++count;}
 ~R61Packet(){if(lib)dlclose(lib);}
};
struct HoldFrames {
 const bool diagnostics=!(getenv("TL_LEAN_REPLAY")&&string(getenv("TL_LEAN_REPLAY"))=="1");const Q*q;struct Ticket{int d;uint64_t epoch;};uint64_t epoch=0;deque<Ticket> waiting;op_sink::ReceiptSink out;size_t frames=0,actual=0,invalid=0;
 HoldFrames(const Q*p,const string&path):q(p),out(path+".h06",ios::binary){}
 void add(int d){if(diagnostics)waiting.push_back({d,epoch});}
 void advance(int i,const Receiver&r){
  if(!diagnostics)return;
  if(i&&q[i].t-q[i-1].t>2000)++epoch;
  while(!waiting.empty()){
   auto ticket=waiting.front();int d=ticket.d,f=d+1;
   if(f>=i||q[i].t<q[f].t+5000)break;
   waiting.pop_front();
   if(q[i].t>q[f].t+6500||ticket.epoch!=epoch){++invalid;continue;}
   for(int8_t s=0;s<2;s++){
    float x[18]{};int obs=-1,ref=0,req[13]{},bar[26]{},oracle=0;
    scan(q,i+1,nullptr,&f,&s,&ref,1,x,&obs,req,bar,&oracle,0);
    if(obs!=i-f||oracle!=-1000000000)throw runtime_error("H06 received frontier");
    bool isActual=r.active&&r.live.d==d&&r.live.side==s;
    int64_t meta[]={d,i,s,isActual};out.write((char*)meta,sizeof meta);out.write((char*)x,sizeof x);out.write((char*)bar,sizeof bar);++frames;actual+=isActual;
   }
  }
 }
};
struct Prediction {
 const bool diagnostics=!(getenv("TL_LEAN_REPLAY")&&string(getenv("TL_LEAN_REPLAY"))=="1");DataPlane p;RGeometry geom;InheritedBank heritage;Additive model;SharedDirection&books;Recip&links;int parent_group=0;double pred[2]{};R61Packet&r61;
 Prediction(const Q*q,const string&projection,const string&models,const string&weights,Recip&l,R61Packet&r,SharedDirection&b):p(q),geom(q,projection),heritage(models),model(weights),books(b),links(l),r61(r){}
 bool update(Q q,int&chosen,uint64_t&hash,Pub&pub,Peer&peer){
  geom.advance(diagnostics||r61.enabled);if(!p.next(q))return false;
  bool eligible=q.t>=1780272000000LL;auto f=p.make(&heritage,eligible);float dc[160],geo[60];array<Basis,2>x;if(diagnostics)geom.make(f.sources,f.primary,x,geom.reason,dc,geo,f.x.data()+DG-140);else if(r61.enabled)geom.sensors(dc,geo);auto y=model.predict(f);double score[2];
  for(int s=0;s<2;s++){auto*z=y.data()+s*T;score[s]=z[0]+.7*z[1]+.6*z[2]+.5*z[3]+.9*(z[4]-.5)+.20*z[7];}
  double ld=eligible?.25*(f.legacy[5]-f.legacy[4])+.55*(f.legacy[11]-f.legacy[10])+.20*(f.legacy[17]-f.legacy[16]):0;
  int g=sourceGroup(f.sources,f.primary);double a=score[0]+books.profit(g,0),b=score[1]+.4*clip(ld,-3,3)+books.profit(g,1);chosen=better(a,b);parent_group=g;pred[0]=y[0];pred[1]=y[T];
  hash=diagnostics?1469598103934665603ULL:0;
  if(diagnostics)for(auto&s:x)for(float z:s){uint32_t v;memcpy(&v,&z,4);hash^=v;hash*=1099511628211ULL;}
  if(r61.enabled)r61.publish(geom.idx,geom.reason,dc,geo);
  for(int s=0;s<2;s++){
   auto emp=links.actual(geom.reason,s);pub.ok[ABOOK][s][1]=emp.second;pub.v[ABOOK][s][1]=emp.first;
   // Existing broad frozen bank late targets only. Early heads unavailable:
   // do not manufacture a replacement for missing reciprocal fitted banks.
   pub.ok[PBOOK][s][1]=pub.ok[LBOOK][s][1]=true;pub.v[PBOOK][s][1]=y[s*T+1];pub.v[LBOOK][s][1]=y[s*T+6];
  }
  peer=links.infer(pub,geom.reason);return true;
 }
};
struct SessionWindowNative {int64_t start,entry_end,flatten,end;};
static vector<SessionWindowNative> load_calendar(const string&path,const Q*q,int n){
 ifstream f(path);string line;getline(f,line);vector<SessionWindowNative>v;
 while(getline(f,line)){replace(line.begin(),line.end(),',',' ');istringstream ss(line);SessionWindowNative w;if(!(ss>>w.start>>w.entry_end>>w.flatten>>w.end)||!(w.start<w.entry_end&&w.entry_end<w.flatten&&w.flatten<w.end)||(!v.empty()&&w.start<=v.back().end))throw runtime_error("calendar order");v.push_back(w);}
 if(v.empty()||q[0].t<v.front().start||q[n-1].t>=v.back().end)throw runtime_error("supply the broker session calendar for this quote interval");return v;
}
int main(int argc,char**argv){try{
 if(argc!=20)throw runtime_error("tape offset count engine models weights projection out chunk source-lib source-bank month hft-bank plerci-root lgb-library plerci-bank calendar active");
 Tape t(argv[1]);int offset=stoi(argv[2]),n=stoi(argv[3]),batch=stoi(argv[9]);if(offset<0||n<2||batch<1||size_t(offset)+n>t.n)throw runtime_error("range");const Q*q=t.q+offset;
 string bank=filesystem::path(argv[6]).filename().string();if(bank!="four.bin"||q[0].t<1788220800000LL)throw runtime_error("QC bank not available at frontier (September or later)");
 auto begin=chrono::steady_clock::now();string out=argv[8];Recip links;SharedDirection parent;Receiver sink(links,out);FastVirtual virt(q);HoldFrames hold(q,out);
 R61Packet r61(argv[10],argv[11],stoi(argv[12]),out);Prediction predictor(q,argv[7],argv[5],argv[6],links,r61,parent);
 bool active=true;bool input=stoi(argv[19])!=0;bool paired=stoi(argv[18])!=0;
 unique_ptr<ProtectionBank> pb;unique_ptr<SharedProtection> protection;unique_ptr<ReleasePolicy> release;vector<SessionWindowNative> calendar;
 if(active){pb=make_unique<ProtectionBank>(argv[14],stoi(argv[12]),argv[15],argv[16]);protection=make_unique<SharedProtection>(q,*pb,out);calendar=load_calendar(argv[17],q,n);release=make_unique<ReleasePolicy>(*pb,argv[14],(filesystem::path(argv[16]).parent_path()/("release_"+string(argv[12])+".bin")).string(),out);ReleasePolicy::current=release.get();}
 int cap=paired?4:512;
 // A qualified source frame may influence a live Actual or corrective
 // position, never an earlier expired identity. Identical two-side source
 // frame is published once; borrowed only during the current pair step.
 struct TrailFrames{map<int,array<float,16>> rows;size_t peak=0;
  static const float*lookup(void*p,int i){auto&s=*static_cast<TrailFrames*>(p);auto it=s.rows.find(i/2);return it==s.rows.end()?nullptr:it->second.data();}
  void put(int i,const float*f){auto it=rows.try_emplace(i);if(!it.second)throw runtime_error("duplicate trail source frame");copy_n(f,16,it.first->second.begin());peak=max(peak,rows.size());}
  void retire(int a,int b){for(auto it=rows.begin();it!=rows.end();){if(it->first!=a&&it->first!=b)it=rows.erase(it);else ++it;}}
 } trail_frames;
 array<float,16> trail_frame{};array<uint8_t,1> trail_valid{};
 auto configure=[&](Engine&e){
  if(!active)return;
  if(auto p=getenv("TL_STRESS_CAPITAL_CENTS")){double c=stod(p);if(c<=0)throw runtime_error("stress capital");e.account={c,c,c,0,0,c,1e20,1e20,0,0,0};}
  e.fn<void(*)(int,const void*,int)>("configure_governor")(3,calendar.data(),calendar.size());
  e.fn<void(*)(int)>("configure_watchdog")(1);
  e.fn<void(*)(int,int,int,int,int,int(*)(const double*,int,int))>("configure_release")(-1,-1,-1,0,2,ReleasePolicy::callback);
  e.fn<void(*)(const float*)>("configure_chain")(pb->chain);
  e.fn<void(*)(const float*,const float*,int)>("configure_capital")(nullptr,nullptr,1);
  e.fn<void(*)(const void*,const int*,const int*,int,int)>("configure_cliff")(pb->nodes.data(),pb->roots.data(),pb->ends.data(),6,0);
  e.fn<void(*)(int,double)>("hg_trail_set_variant")(7,pb->weight);
  if(!e.fn<int(*)(int,const float*,int,const void*,int,const char*)>("hg_trail_configure")(1,nullptr,0,nullptr,0,nullptr))throw runtime_error("trail observe bind");
 };
 Engine engine(argv[4],q,n,cap,configure);
 unique_ptr<Engine> observer;
 if(paired)observer=make_unique<Engine>(argv[4],q,n,cap,configure,&engine);
 uint64_t identity_growth=0;
 auto ensure_identity=[&](){
  if(engine.direct_issue||engine.offer_n<int(engine.parent.size()))return;
  if(!paired||!observer)throw runtime_error("paired growth requires shared authority");
  int nextcap=min(n,cap*2);if(nextcap<=cap)throw runtime_error("identity capacity overflow");
  engine.grow(nextcap);observer->grow(nextcap);
  engine.rebind(engine,trail_frame.data(),trail_valid.data());observer->rebind(engine,trail_frame.data(),trail_valid.data());
  cap=nextcap;++identity_growth;
 };
 Receiver correction(links,out+".corrective",false);
 auto observer_protection=make_unique<SharedProtection>(q,*pb,out+".corrective",protection.get());
 auto observer_release=make_unique<ReleasePolicy>(*pb,argv[14],(filesystem::path(argv[16]).parent_path()/("release_"+string(argv[12])+".bin")).string(),out+".corrective");
 if(paired){
  auto bindtrail=engine.fn<int(*)(void*,int,const float*,const uint8_t*,int)>("hg_native_trail_bind");
  string prior=(filesystem::path(argv[14])/"trail_trajectory_prior.bin").string();
  if(!engine.fn<int(*)(const char*)>("hg_trail_load_prior")(prior.c_str())||!bindtrail(engine.handle,4,trail_frame.data(),trail_valid.data(),2*cap)||!bindtrail(observer->handle,1,trail_frame.data(),trail_valid.data(),2*cap))throw runtime_error("trail original online bind");
  auto source_bind=engine.fn<int(*)(void*,decltype(&TrailFrames::lookup),void*)>("hg_native_trail_source_bind");
  if(!source_bind(engine.handle,TrailFrames::lookup,&trail_frames)||!source_bind(observer->handle,TrailFrames::lookup,&trail_frames))throw runtime_error("trail active source bind");
 }
 if(active){
  auto capital=[](void* p,int j,int s,float*x)->int{auto&a=*static_cast<SharedProtection*>(p);a.bank.entry_predict(a.q,j,s,x);++a.entry_calls;return 1;};
  if(!engine.fn<int(*)(void*,decltype(&SharedProtection::callback),decltype(+capital),void*,double,double)>("hg_native_protection_bind")(engine.handle,SharedProtection::callback,+capital,protection.get(),pb->weight,pb->buffer))throw runtime_error("native protection bind");
  if(paired&&!observer->fn<int(*)(void*,decltype(&SharedProtection::callback),decltype(+capital),void*,double,double)>("hg_native_protection_bind")(observer->handle,SharedProtection::callback,+capital,observer_protection.get(),pb->weight,pb->buffer))throw runtime_error("corrective protection bind");
 }
 if(!engine.fn<int(*)(void*,int(*)(void*,const Lifecycle*),void*)>("hg_native_lifecycle_bind")(engine.handle,Receiver::receive,&sink))throw runtime_error("lifecycle bind");
 UniqueHft hft(q,argv[13],out);if(!engine.fn<int(*)(void*,int(*)(void*,int,int,int,int,int,HftMenu*),void*)>("hg_native_hft_bind")(engine.handle,UniqueHft::select,&hft))throw runtime_error("HFT bind");
 UniqueHft correction_hft(q,argv[13],out+".corrective",&hft);
 if(paired){
  if(!observer->fn<int(*)(void*,int(*)(void*,const Lifecycle*),void*)>("hg_native_lifecycle_bind")(observer->handle,Receiver::receive,&correction)||
  !observer->fn<int(*)(void*,int(*)(void*,int,int,int,int,int,HftMenu*),void*)>("hg_native_hft_bind")(observer->handle,UniqueHft::select,&correction_hft))throw runtime_error("observer bind");
 }
 if(paired){
  auto pair_bind=engine.fn<int(*)(void*,void*)>("hg_pair_identity_bind");
  if(!pair_bind(observer->handle,engine.handle))throw runtime_error("direct pair identity owner bind");
  engine.direct_issue=engine.fn<Engine::PairIssue>("hg_pair_identity_issue");engine.peer_handle=observer->handle;
 }
 auto identity_stat=engine.fn<int64_t(*)(void*,int)>("hg_pair_active_identity_stat");
 auto step=engine.fn<int(*)(void*,void*,int,void(*)(void*,int),void*,int,int)>("hg_native_pair_step_deliver");
 ReleasePolicy* lanes[]={observer_release.get(),release.get()};
 auto lane=[](void*p,int side){ReleasePolicy::current=static_cast<ReleasePolicy**>(p)[side];};
 using File=unique_ptr<FILE,decltype(&fclose)>;
 File actual_trail(paired&&!op_sink::operational()?fopen((out+".trail").c_str(),"wb"):nullptr,fclose),observer_trail(paired&&!op_sink::operational()?fopen((out+".corrective.trail").c_str(),"wb"):nullptr,fclose);
 if(paired&&!op_sink::operational()&&(!actual_trail||!observer_trail))throw runtime_error("trail stream");
 auto drain=engine.fn<int(*)(void*,void*,FILE*,FILE*)>("hg_native_trail_drain");
 auto drained=engine.fn<uint64_t(*)(void*)>("hg_native_trail_drained");
 auto delivery_stat=engine.fn<int64_t(*)(void*,int)>("hg_pair_delivery_stat");
 auto rolling_stat=engine.fn<int64_t(*)(void*,int)>("hg_rolling_book_stat");
 auto memory_stat2=engine.fn<int64_t(*)(void*,int)>("hg_pair_memory_stat");
 auto report_frontier=[&](int i){
  long long pages=0,rss=0;{ifstream f("/proc/self/statm");long long total=0;if(f>>total>>pages)rss=pages*sysconf(_SC_PAGESIZE);}
  fprintf(stderr,"EXECUTION_FRONTIER quote=%d issued=%d capacity=%d rss_bytes=%lld trail_rows=%zu trail_peak=%zu",i+1,engine.offer_n,cap,rss,trail_frames.rows.size(),trail_frames.peak);
  for(auto*e:{&engine,observer.get()})if(e){
   fprintf(stderr," lane=%s",e==&engine?"actual":"corrective");
   for(int z:{0,1,4,5,6,7})fprintf(stderr," book%d=%lld",z,(long long)rolling_stat(e->handle,z));
   fprintf(stderr," ctx=%lld ctx_peak=%lld",(long long)memory_stat2(e->handle,0),(long long)memory_stat2(e->handle,1));
   for(int z=0;z<24;z++)fprintf(stderr," delivery%d=%lld",z,(long long)delivery_stat(e->handle,z));
  }fprintf(stderr,"\n");
 };
 auto start=chrono::steady_clock::now();op_sink::ReceiptSink trace(out+".pred",ios::binary),peers(out+".peer",ios::binary);uint64_t candidates=0,edges[3][3]{};
 struct Source{int32_t d,chosen;int64_t t;float frame[16];};static_assert(sizeof(Source)==80);
 Source src{};src.d=-1;uint64_t source_rows=0,source_selected=0,source_overlap=0,source_qualified=0;
 double wait_s=0;
 auto read_source=[&](){auto st=chrono::steady_clock::now();if(!cin.read((char*)&src,sizeof src))throw runtime_error("source stream ended before watermark");wait_s+=chrono::duration<double>(chrono::steady_clock::now()-st).count();};
 if(input)read_source();
 for(int base=0;base<n;base+=batch){for(int i=base;i<min(n,base+batch);i++){
  // R99 reservation admission includes the received fill quote's gap.
  // Never make it available to the broad predictor one quote earlier.
  while(input&&src.d==-2&&src.t<i)read_source();
  bool exact=input&&src.d>=0&&src.d+1==i;
  if(input&&src.d>=0&&src.d+1<i)throw runtime_error("late source context");
  if(exact){
   if(src.t!=q[i-1].t||src.chosen<-1||src.chosen>1)throw runtime_error("source clock");
   for(float x:src.frame)if(!isfinite(x))throw runtime_error("source frame");
   ++source_rows;source_selected+=src.chosen>=0;
   if(src.chosen>=0){
    bool overlap=engine.last_issued_fill==i;
    source_overlap+=overlap;
    if(!overlap){
     ensure_identity();int ord=engine.offer_n;sink.pending={i-1,src.chosen,0,ord,q[i-1].t,{}};
     engine.issue(i-1,src.chosen);protection->issue(i);
     if(paired){correction.pending=sink.pending;observer->offer_n=engine.offer_n;observer_protection->issue(i);}
    }
    int ord=engine.offer_n-1;trail_frames.put(ord,src.frame);
    ++source_qualified;
   }
   read_source();
  }
  links.expire(q[i].t);sink.frontier=q[i].t;hft.advance(i,sink.active?sink.live.d+1:-1,sink.active?sink.live.side:-1,sink.active?2*sink.live.ordinal+sink.live.side:-1);if(paired){
   correction.frontier=q[i].t;correction_hft.advance(i,correction.active?correction.live.d+1:-1,correction.active?correction.live.side:-1,correction.active?2*correction.live.ordinal+correction.live.side:-1);
   if(i){if(!step(observer->handle,engine.handle,i+1,+lane,lanes,correction_hft.delivery_mask(),hft.delivery_mask()))throw runtime_error("paired quote advance");engine.frontier=observer->frontier=i+1;}
  }else if(i)engine.advance(i+1);trail_frames.retire(sink.active?sink.live.ordinal:-1,correction.active?correction.live.ordinal:-1);virt.advance(i,links,&parent);hold.advance(i,sink);
  int side;uint64_t hash;Pub pub{};Peer peer{};
  bool broad=predictor.update(q[i],side,hash,pub,peer);
  if(broad){
   int64_t rec[]={i,q[i].t,side,predictor.p.prior.events,predictor.p.heritage.mask,int64_t(hash)};trace.write((char*)rec,sizeof rec);++candidates;
   for(int r=0;r<3;r++)for(int s=0;s<3;s++)if(r!=s&&(peer.ok[r][s][0][1]||peer.ok[r][s][1][1]))++edges[s][r];
   // Fixed width, zero-initialized payload. Independent book/side/horizon
   // publications and six directed estimates: never averaged into a single score.
   peers.write((char*)&rec[0],8);peers.write((char*)&pub,sizeof pub);peers.write((char*)&peer,sizeof peer);
   virt.add(i,q[i].t,predictor.geom.reason,pub,predictor.parent_group,predictor.pred[0],predictor.pred[1]);hold.add(i);
   }
  if(i+1<n&&broad){
   ensure_identity();int ord=engine.offer_n;sink.pending={i,side,predictor.geom.reason,ord,q[i].t,pub};
   engine.issue(i,side);protection->issue(i+1);
   if(paired){correction.pending=sink.pending;observer->offer_n=engine.offer_n;observer_protection->issue(i+1);}
  }
  if((i+1)%50000==0||i+1==n)report_frontier(i);
 }
 if(paired&&!drain(observer->handle,engine.handle,observer_trail.get(),actual_trail.get()))throw runtime_error("trail journal drain");
 }
 while(input&&src.d==-2&&src.t==n-1)read_source();
 if(input&&(src.d!=-3||src.t!=n))throw runtime_error("source stream lacks end marker");
 engine.finish();fprintf(stderr,"PAIR_IDENTITY_CAPACITY issued=%d capacity=%d growths=%llu\n",engine.offer_n,cap,(unsigned long long)identity_growth);if(paired)fprintf(stderr,"PAIR_DIRECT_IDENTITY issued=%lld slots=%lld actual_shadow_live=%lld actual_shadow_peak_sum=%lld actual_shadow_created=%lld corrective_shadow_live=%lld corrective_shadow_peak_sum=%lld corrective_shadow_created=%lld\n",(long long)identity_stat(engine.handle,1),(long long)identity_stat(engine.handle,0),(long long)identity_stat(engine.handle,2),(long long)identity_stat(engine.handle,3),(long long)identity_stat(engine.handle,4),(long long)identity_stat(observer->handle,2),(long long)identity_stat(observer->handle,3),(long long)identity_stat(observer->handle,4));if(paired){observer->finish();if(!op_sink::operational()&&(fflush(actual_trail.get())||fflush(observer_trail.get())))throw runtime_error("trail stream flush");}auto done=chrono::steady_clock::now();engine.export_results(out);
 {ofstream j(out+".hftshare.json");j<<"{\"actual_path_calculations\":"<<hft.path_evals<<",\"corrective_path_calculations\":"<<correction_hft.path_evals<<",\"shared_path_deliveries\":"<<correction_hft.path_reuse<<",\"shared_hft7_geometry\":"<<hft.geometry7_reuse+correction_hft.geometry7_reuse<<",\"shared_hft9_geometry\":"<<hft.geometry9_reuse+correction_hft.geometry9_reuse<<"}\n";}
 if(paired){observer->export_results(out+".corrective");
  auto stat=engine.fn<int64_t(*)(void*,int)>("hg_event_online_stat");
  auto tr=engine.fn<int64_t(*)(void*,int,int)>("hg_event_stat");
  ofstream j(out+".paired.json");
  j<<"{\"source_rows\":"<<source_rows<<",\"source_selected\":"<<source_selected<<",\"source_overlap\":"<<source_overlap<<",\"qualified_offers\":"<<source_qualified<<",\"observer_fills\":"<<correction.fills<<",\"observer_settled\":"<<correction.settled<<",\"ingested\":"<<stat(engine.handle,0)<<",\"published\":"<<stat(engine.handle,1)<<",\"observer_episodes\":"<<drained(observer->handle)<<",\"actual_matured\":"<<tr(engine.handle,0,0)<<",\"eligible_actions\":"<<tr(engine.handle,0,4)<<",\"committed\":"<<tr(engine.handle,0,7)<<",\"triggered\":"<<tr(engine.handle,0,5)<<",\"shared_protection_packets\":"<<protection->reuse+observer_protection->reuse<<",\"input_wait_s\":"<<wait_s<<"}\n";
  if(correction.fills!=size_t(observer->diag[15])||correction.settled!=size_t(observer->diag[1]))throw runtime_error("observer event coverage");
 }
 if(active){
  int episodes=paired?int(drained(engine.handle)):engine.fn<int(*)(void*)>("hg_event_episode_count")(engine.handle);
  if(!paired){int size=engine.fn<int(*)()>("hg_trail_episode_size")();
  vector<char> ep(size_t(episodes)*size);
  if(episodes&&!engine.fn<int(*)(void*,void*,int)>("hg_event_episodes")(engine.handle,ep.data(),episodes))throw runtime_error("episodes read");
  ofstream f(out+".trail",ios::binary);f.write(ep.data(),ep.size());f.close();}
  auto stat=engine.fn<int64_t(*)(void*,int,int)>("hg_event_stat");
  ofstream j(out+".protection.json");
  j<<"{\"early_native_events\":"<<protection->calls<<",\"buy_events\":"<<protection->side_calls[0]<<",\"sell_events\":"<<protection->side_calls[1]<<",\"early_exits\":"<<engine.diag[19]<<",\"seq_reserve_uses\":"<<engine.diag[7]<<",\"entry_capital_calls\":"<<protection->entry_calls<<",\"watchdog_requests\":"<<stat(engine.handle,3,0)<<",\"session_denied\":"<<stat(engine.handle,2,0)<<",\"session_requests\":"<<stat(engine.handle,2,1)<<",\"trailing_observer_episodes\":"<<episodes<<",\"trail_mode\":"<<(paired?4:1)<<",\"max_open\":"<<engine.account.max_open<<",\"stopouts\":"<<engine.diag[11]<<"}\n";
 }
 if(sink.fills!=size_t(engine.diag[15])||sink.settled!=size_t(engine.diag[1]))throw runtime_error("event coverage");
 double setup=chrono::duration<double>(start-begin).count(),elapsed=chrono::duration<double>(done-start).count(),native_elapsed=elapsed-wait_s;
 ofstream receipt(out+".json");receipt<<"{\"quotes\":"<<n<<",\"candidates\":"<<candidates<<",\"issued\":"<<engine.offer_n<<",\"setup_s\":"<<setup<<",\"execution_s\":"<<elapsed<<",\"qps\":"<<n/elapsed<<",\"resident_qps\":"<<n/native_elapsed<<",\"qps_including_setup\":"<<n/(elapsed+setup)<<",\"entries\":"<<sink.fills<<",\"settled\":"<<sink.settled<<",\"end_balance_cents\":"<<engine.account.bal<<",\"maturity\":["<<links.maturity[0]<<","<<links.maturity[1]<<","<<links.maturity[2]<<"],\"r61_packets\":"<<r61.count<<",\"h7_native_events\":"<<hft.h7<<",\"h9_native_events\":"<<hft.h9<<",\"h9_authority_requests\":"<<hft.h9requests<<",\"h7_menu_actions\":"<<hft.h7menus<<",\"h9_menu_actions\":"<<hft.h9menus<<",\"research_h06_and_basis_hash\":"<<(hold.diagnostics?"true":"false")<<",\"h06_side_frames\":"<<hold.frames<<",\"h06_actual_frames\":"<<hold.actual<<",\"h06_censored\":"<<hold.invalid<<",\"expired_evidence\":"<<links.expired<<",\"rolling_peak\":"<<links.peak<<",\"virtual_censored\":"<<virt.censored<<",\"virtual_pending\":"<<virt.pending.size()<<",\"edge_deliveries\":[";
 for(int a=0;a<3;a++){if(a)receipt<<",";receipt<<"[";for(int b=0;b<3;b++){if(b)receipt<<",";receipt<<links.delivered[a][b];}receipt<<"]";}receipt<<"],\"edge_available\":[";
 for(int a=0;a<3;a++){if(a)receipt<<",";receipt<<"[";for(int b=0;b<3;b++){if(b)receipt<<",";receipt<<edges[a][b];}receipt<<"]";}receipt<<"]}\n";
 cerr<<n<<" quotes "<<n/elapsed<<" qps; "<<sink.fills<<" fills, "<<sink.settled<<" settlements\n";return 0;
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
