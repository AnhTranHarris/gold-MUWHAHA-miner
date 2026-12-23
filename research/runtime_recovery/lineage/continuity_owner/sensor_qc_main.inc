using namespace std;
struct Audit{uint64_t n=0,bad=0;double max_abs=0;void test(const float*a,const float*b,int k){for(int i=0;i<k;i++){double d=abs(double(a[i])-b[i]);max_abs=max(max_abs,d);++n;if(!isfinite(b[i])||d>3e-6*(1+abs(a[i])))++bad;}}};
int main(int argc,char**argv){
 ifstream file(argv[1],ios::binary);file.seekg(5015135ll*sizeof(Q));vector<Q>q(45000);file.read((char*)q.data(),q.size()*sizeof(Q));q.resize(file.gcount()/sizeof(Q));assert(!q.empty());
 legacy12::Clock a12;rolling12::Clock b12;legacy13::Clock a13;rolling13::Clock b13;legacy14::Clock a14;rolling14::Clock b14;
 array<legacy19::Bar,5>a19{legacy19::Bar(5000),legacy19::Bar(30000),legacy19::Bar(60000),legacy19::Bar(300000),legacy19::Bar(900000)};
 array<rolling19::Bar,5>b19{rolling19::Bar(5000),rolling19::Bar(30000),rolling19::Bar(60000),rolling19::Bar(300000),rolling19::Bar(900000)};
 array<legacy19::Flow,3>af{legacy19::Flow(8),legacy19::Flow(32),legacy19::Flow(128)};
 array<rolling19::Flow,3>bf{rolling19::Flow(8),rolling19::Flow(32),rolling19::Flow(128)};
 legacy20::Hazard a20;rolling20::Hazard b20;legacy21::Clock a21;rolling21::Clock b21;
 Audit audit[6];uint64_t gate13=0,gate14=0,gate21=0,within=0,later=0;bool saw_boundary=false;int64_t start=q[0].t;
 for(int i=0;i<(int)q.size();i++){
  auto&v=q[i];auto earlier=i?&q[i-1]:nullptr;double mid=(v.b+v.a)/2.;
  float x12[160],y12[160],x13[52],y13[52],x14[72],y14[72],x19[64],y19[64],x20[72],y20[72],x21[60],y21[60];
  a12.observe(q.data(),i);b12.observe(q.data(),i);a12.read(x12);b12.read(y12);
  int u13=a13.observe(q.data(),i,true,x13),v13=b13.observe(q.data(),i,true,y13),u14=a14.observe(q.data(),i,true,x14),v14=b14.observe(q.data(),i,true,y14);
  for(int k=0;k<5;k++){a19[k].add(v.t,mid);b19[k].add(v.t,mid);}
  if(earlier){auto impulse=rolling19::Flow::input(v,*earlier);for(int k=0;k<3;k++){af[k].add(v,*earlier);bf[k].add(v.t,earlier->t,impulse);}a20.add(v,*earlier);b20.add(v,*earlier);}
  float*xx=x19,*yy=y19;for(int k=0;k<5;k++){a19[k].emit(xx,mid);b19[k].emit(yy,mid,v.t);}for(int k=0;k<3;k++){af[k].emit(xx);bf[k].emit(yy);}
  xx=x20;yy=y20;a20.emit(xx,v,af);b20.emit(yy,v,bf);
  a21.add(v,earlier);b21.add(v,earlier);a21.emit(x21);b21.emit(y21,v.t);
  if(v.t-start<3500000){within++;audit[0].test(x12,y12,160);audit[1].test(x13,y13,52);audit[2].test(x14,y14,72);audit[3].test(x19,y19,64);audit[4].test(x20,y20,72);audit[5].test(x21,y21,60);gate13+=u13!=v13;gate14+=u14!=v14;gate21+=a21.state!=b21.state;}
  else{later++;for(auto &a:{make_pair(y12,160),make_pair(y13,52),make_pair(y14,72),make_pair(y19,64),make_pair(y20,72),make_pair(y21,60)})for(int j=0;j<a.second;j++)assert(isfinite(a.first[j]));}
 }
 cout<<"authentic sensor parity before expiry: "<<within<<" quotes; post-boundary finite outputs: "<<later<<" quotes\n";
 int names[]={12,13,14,19,20,21};for(int j=0;j<6;j++)cout<<"V"<<names[j]<<" coordinates="<<audit[j].n<<" outside_tolerance="<<audit[j].bad<<" max_abs="<<audit[j].max_abs<<"\n";
 cout<<"gates V13="<<gate13<<" V14="<<gate14<<" V21="<<gate21<<"\n";
 for(auto&a:audit)assert(a.bad==0);assert(!gate13&&!gate14&&!gate21);assert(later>0);
}
