"""Extract inherited V9–V11 equations exactly; retain no policy state between calls.
Only the transport and finite evidence horizon are changed. Reference mode
runs the same equations on an arbitrary received prefix for sensitivity tests.
"""
from pathlib import Path
import hashlib,sys
D=Path(__file__).resolve().parent
root=Path(sys.argv[1]);out=Path(sys.argv[2])
graph=root/'native_source_graph/graph.cpp';routes=root/'shared_source_plane/routes.cpp'
for f in (graph,routes):
    expected=dict(line.split() for line in (D/'route_inputs.sha256').read_text().splitlines())
    if hashlib.sha256(f.read_bytes()).hexdigest()!=expected[f.name]:raise RuntimeError(f'input hash mismatch: {f}')
g=graph.read_text();s=routes.read_text()
# Same inherited row, score, route, adaptive decay, and reservation equations.
# V9 and V10/11 isolate types in one new translation unit.
v9=g[g.index('struct Row9{'):g.index('extern "C" int graph9(int')]
v9+=g[g.index('struct Cell9{'):g.index('static Cache9 cache9')]
v9+=g[g.index('static Score9 step_score9'):g.index('extern "C" int graph9_policy')]
base=s[:s.index('template<int N>struct Family')]
out.write_text(base+'\n#include <limits>\nusing Slots17=std::array<int64_t,3>;\n'+v9+'''
static thread_local double t9[10][2][9]{},t10[10][2][19]{},t11[10][2][16]{};
static thread_local bool loaded[3][10][2]{};
static thread_local uint64_t work[3]{},calls[3]{};
static constexpr int types10[]={0,1,2,3,4,5,6,7,5,0,4,0,5,5,0};
extern "C" int finite_threshold(int v,int m,int md,const double*t,int n){
 if(v<9||v>11||m<1||m>9||md<0||md>1||n!=(v==9?9:v==10?19:16))return 0;
 copy_n(t,n,v==9?t9[m][md]:v==10?t10[m][md]:t11[m][md]);loaded[v-9][m][md]=true;return 1;
}
extern "C" uint64_t finite_work(int v,int kind){return v>=9&&v<=11?(kind?calls[v-9]:work[v-9]):0;}
template<class R>static void check_input(int v,int m,int n,const R*r,bool bounded){
 if(m<1||m>9||n<=0||!loaded[v-9][m][0]||!loaded[v-9][m][1])throw runtime_error("source threshold binding");
 // Current proposal uses its received decision time, never an unreceived fill.
 if(r[n-1].dt!=r[n-1].t||r[n-1].valid)throw runtime_error("unsealed current proposal");
 if(bounded&&r[n-1].dt-r[0].dt>120000)throw runtime_error("source window exceeds 120 seconds");
 for(int i=0;i<n-1;i++)if(r[i].f>=r[i+1].f||r[i].dt>r[i+1].dt||r[i].t>r[n-1].dt||r[i].dt>r[i].t)throw runtime_error("source chronology");
 ++calls[v-9];work[v-9]+=n;
}
struct Tx9 {
 Policy9& st; Undo9 journal;
 explicit Tx9(Policy9& x):st(x){}
 ~Tx9(){st.o.clear();st.j=0;st.slots.fill(-1);for(auto it=journal.rbegin();it!=journal.rend();++it)*it->first=it->second;}
};
static int run9(int m,int n,const Row9*r,const int32_t*p,const double*z,const int32_t*path,double*out,bool bounded){
 try{check_input(9,m,n,r,bounded);
 // Evaluate relative scoring once per mode, share across all nine policies.
 static thread_local Cache9 c;
 for(int md=0;md<2;md++){
  c.lastf=-1;c.lastdt=0;c.ema=c.ema2=0.;c.v.clear();
  for(int i=0;i<n;i++)c.v.push_back(step_score9(c,r[i],p+2*i,z+40*i,md,i,true));
  const auto&a=c.v.back();double*q=out+39*md;auto th=t9[m][md];
  copy_n(a.sc,7,q);q+=7;for(int x:a.sd)*q++=x;for(const auto&s:a.p)for(double x:s)*q++=x;*q++=a.s35;
  for(int k=0;k<9;k++){double x=th[k];*q++=isnan(x)?0.:isinf(x)?copysign(numeric_limits<double>::max(),x):x;}
  for(int k=0;k<9;k++){if(m==1){*q++=p[2*(n-1)+md];continue;}auto&st=c.states[k];Tx9 tx(st);
   for(int i=0;i<n;i++)feed9(st,k,i,r,c.v,path,th[k],&tx.journal);
   *q++=st.o.back();
  }
 }
 return 1;}catch(const exception&e){fprintf(stderr,"finite9: %s\\n",e.what());return 0;}
}
static int run10(int m,int n,const Row*r,const float*p,const float*z,double*out,bool bounded){
 try{check_input(10,m,n,r,bounded);static thread_local State state;
 for(int md=0;md<2;md++){auto o=out+17*md;if(m==1){fill_n(o,17,parent10(p,n-1,md));continue;}
  for(int k=0;k<15;k++){Tx tx(state);int decision=-1;for(int i=0;i<n;i++)decision=feed10(state,i,r,p,z,md,k,types10[k],t10[m][md][k==14?18:k],&tx.undo);o[k==14?16:k]=decision;}
  auto x=at10(z,n-1,md,0);o[14]=parent10(p,n-1,md)>=0?int8_t(x[120]):-1;o[15]=parent10(p,n-1,md)>=0?int8_t(x[121]):-1;
 }return 1;}catch(const exception&e){fprintf(stderr,"finite10: %s\\n",e.what());return 0;}
}
static int run11(int m,int n,const Row*r,const float*p,const float*z,double*out,bool bounded){
 try{check_input(11,m,n,r,bounded);static thread_local State state;
 for(int md=0;md<2;md++){auto o=out+9*md;if(m==1){fill_n(o,9,parent11(p,n-1,md));continue;}
  auto x=at11(z,n-1,md);for(int k=0;k<5;k++)o[k]=parent11(p,n-1,md)>=0?int8_t(x[k]):-1;
  for(int k=0;k<4;k++){Tx tx(state);int decision=-1;for(int i=0;i<n;i++)decision=feed11(state,i,r,p,z,md,k,t11[m][md][10+k],k<2?0:t11[m][md][12+k],&tx.undo);o[5+k]=decision;}
 }return 1;}catch(const exception&e){fprintf(stderr,"finite11: %s\\n",e.what());return 0;}
}
extern "C" int finite9(int m,int n,const Row9*r,const int32_t*p,const double*z,const int32_t*path,double*out){return run9(m,n,r,p,z,path,out,true);}
extern "C" int finite10(int m,int n,const Row*r,const float*p,const float*z,double*out){return run10(m,n,r,p,z,out,true);}
extern "C" int finite11(int m,int n,const Row*r,const float*p,const float*z,double*out){return run11(m,n,r,p,z,out,true);}
#ifdef TL_WINDOW_TEST
extern "C" int reference9(int m,int n,const Row9*r,const int32_t*p,const double*z,const int32_t*path,double*out){return run9(m,n,r,p,z,path,out,false);}
extern "C" int reference10(int m,int n,const Row*r,const float*p,const float*z,double*out){return run10(m,n,r,p,z,out,false);}
extern "C" int reference11(int m,int n,const Row*r,const float*p,const float*z,double*out){return run11(m,n,r,p,z,out,false);}
#endif
''')
