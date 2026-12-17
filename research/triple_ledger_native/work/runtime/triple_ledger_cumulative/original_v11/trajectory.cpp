#define AOVL8_SCAN_LIBRARY
#include "../AOVL30_v8/scan.cpp"
// 8 clocks x 8 consecutive segments x (bid increment, ask increment, activity).
// 8 clocks x 16 convolution pooling terms, plus 2 x 25 exact transition frequencies.
constexpr int SH=192,CV=128,GR=50,D=SH+CV+GR;
void trajectory(const vector<Q>&q,int d,float*out){
 int clk[8]={16,64,256,1024,500,5000,30000,180000};
 int kernels[4][3]={{-1,0,1},{1,-2,1},{1,1,-2},{-2,1,1}};
 for(int k=0;k<8;k++){
  int ix[9];for(int j=0;j<9;j++){
   if(k<4)ix[j]=max(0,d-clk[k]*(8-j)/8);
   else {int64_t target=q[d].t-int64_t(clk[k])*(8-j)/8; auto it=upper_bound(q.begin(),q.begin()+d+1,target,[](int64_t t,const Q&v){return t<v.t;});ix[j]=max(0,int(it-q.begin())-1);}
  }ix[8]=d;double b[8],a[8],rv=0;for(int j=0;j<8;j++){b[j]=double(q[ix[j+1]].b)-q[ix[j]].b;a[j]=double(q[ix[j+1]].a)-q[ix[j]].a;rv+=b[j]*b[j]+a[j]*a[j];}
  double norm=1+sqrt(rv)+q[d].a-q[d].b;for(int j=0;j<8;j++){b[j]/=norm;a[j]/=norm;int i=k*24+j*3;out[i]=b[j];out[i+1]=a[j];out[i+2]=k<4?log1p(double(q[ix[j+1]].t-q[ix[j]].t))/12:log1p(double(ix[j+1]-ix[j]))/8;}
  int i=SH+k*16;for(int s=0;s<2;s++){auto *v=s?a:b;for(auto &ker:kernels){double mx=-1e9;int pos=0;for(int j=0;j<6;j++){double r=ker[0]*v[j]+ker[1]*v[j+1]+ker[2]*v[j+2];mx=max(mx,r);pos+=r>0;}out[i++]=mx;out[i++]=pos/6.;}}
 }
 auto state=[&](int j){int64_t b=int64_t(q[j].b)-q[j-1].b,a=int64_t(q[j].a)-q[j-1].a,m=b+a,sp=a-b;return m==0?4:(m>0?0:2)+(sp>0);};
 for(int k=0;k<2;k++){int l=max(1,d-(k?256:64)+1);float *p=out+SH+CV+k*25;fill(p,p+25,0.f);for(int j=l+1;j<=d;j++)p[5*state(j-1)+state(j)]++;for(int j=0;j<25;j++)p[j]/=max(1,d-l);}
}
int main(int argc,char**argv){if(argc!=4)return 2;auto r=load<Row>(argv[1]);auto q=load<Q>(argv[2]);ofstream f(argv[3],ios::binary);array<float,D>x{},y{};size_t checks=0,strict=0;for(size_t i=0;i<r.size();i++){auto&z=r[i];int d=z.f-1;if(d<0||z.f>=int(q.size())||q[d].t!=z.dt||q[z.f].t!=z.t)throw runtime_error("alignment");trajectory(q,d,x.data());auto g=peak(q,z.f);if(g.valid!=z.valid||(g.valid&&(g.y[0]!=z.y[0]||g.y[1]!=z.y[1])))throw runtime_error("oracle");strict+=g.valid;if(i%1000==0){auto it=lower_bound(q.begin(),q.begin()+d+1,q[d].t-180000,[](const Q&v,int64_t t){return v.t<t;});int l=max(0,min(d-1024,int(it-q.begin())-1));vector<Q>p(q.begin()+l,q.begin()+d+1);trajectory(p,p.size()-1,y.data());for(int j=0;j<D;j++)if(abs(x[j]-y[j])>1e-6)throw runtime_error("prefix");checks+=D;}f.write((char*)x.data(),sizeof(x));}cout<<r.size()<<","<<strict<<","<<q.size()<<","<<checks<<endl;return !f;}
