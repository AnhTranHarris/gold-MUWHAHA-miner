#define PY_SSIZE_T_CLEAN
#include <Python.h>
#define NPY_NO_DEPRECATED_API NPY_1_7_API_VERSION
#include <numpy/arrayobject.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
namespace {
struct Ref {PyObject* p; explicit Ref(PyObject* v=nullptr):p(v){} ~Ref(){Py_XDECREF(p);} Ref(const Ref&)=delete;Ref& operator=(const Ref&)=delete;explicit operator bool()const{return p!=nullptr;}};
PyObject* err(const char* s){if(!PyErr_Occurred())PyErr_SetString(PyExc_RuntimeError,s);return nullptr;}
PyObject* item(PyObject* t,int i){return PyTuple_GET_ITEM(t,i);}
bool tuple(PyObject* t,int n){return PyTuple_CheckExact(t)&&PyTuple_GET_SIZE(t)==n;}
int64_t number(PyObject* t,int i){return PyLong_AsLongLong(item(t,i));}
template<class T> const T* data(PyObject* a,int type,int n){if(!PyArray_CheckExact(a)){err("array type");return nullptr;}auto* x=(PyArrayObject*)a;if(PyArray_TYPE(x)!=type||PyArray_SIZE(x)!=n||!PyArray_ISCARRAY_RO(x)||!PyArray_ISNOTSWAPPED(x)){err("array layout/type/width");return nullptr;}return reinterpret_cast<const T*>(PyArray_DATA(x));}
const float* fp(PyObject* a,int n){return data<float>(a,NPY_FLOAT,n);}
const double* dp(PyObject* a,int n){return data<double>(a,NPY_DOUBLE,n);}
float* writable(PyObject* a,int n){return const_cast<float*>(fp(a,n));}
Ref view(void* p,int n,int type,bool row=true){npy_intp d[]={1,n};return Ref(PyArray_SimpleNewFromData(row?2:1,row?d:d+1,type,p));}
Ref output(int n,int type){npy_intp d[]={1,n};return Ref(PyArray_SimpleNew(2,d,type));}
PyObject *EXPM1=nullptr,*LOG1P=nullptr,*ARCSINH=nullptr,*TANH=nullptr,*EXP=nullptr;
uint64_t r5_calls=0,r5a_calls=0,r5b_calls=0,r5_heads=0,v4_calls=0,v7_calls=0;
PyObject* configure(PyObject*,PyObject* args){if(!tuple(args,5))return err("ufunc arity");PyObject** f[]={&EXPM1,&LOG1P,&ARCSINH,&TANH,&EXP};for(int i=0;i<5;i++){auto* v=item(args,i);if(!PyCallable_Check(v))return err("ufunc");Py_INCREF(v);Py_XDECREF(*f[i]);*f[i]=v;}Py_RETURN_NONE;}
template<class T> bool unary(PyObject* f,T* a,int n,int typ,T* dst){Ref x=view(a,n,typ,false);if(!x)return false;Ref r(PyObject_CallOneArg(f,x.p));if(!r)return false;auto* v=data<T>(r.p,typ,n);if(!v)return false;std::copy_n(v,n,dst);return true;}
template<class T> bool finite(const T* a,int n){for(int i=0;i<n;i++)if(!std::isfinite(a[i]))return false;return true;}
template<class T> T clip(T x,T a,T b){return x<a?a:x>b?b:x;}
float pos(float x){return x>0.f?x:0.f;}
struct Tape {const char* b;const char* a;npy_intp bs,as,n;bool init(PyObject* bo,PyObject* ao){if(!PyArray_CheckExact(bo)||!PyArray_CheckExact(ao))return false;auto* B=(PyArrayObject*)bo;auto* A=(PyArrayObject*)ao;if(PyArray_NDIM(B)!=1||PyArray_NDIM(A)!=1||PyArray_TYPE(B)!=NPY_INT32||PyArray_TYPE(A)!=NPY_INT32||!PyArray_ISNOTSWAPPED(A)||!PyArray_ISNOTSWAPPED(B)||PyArray_SIZE(A)!=PyArray_SIZE(B))return false;b=PyArray_BYTES(B);a=PyArray_BYTES(A);bs=PyArray_STRIDE(B,0);as=PyArray_STRIDE(A,0);n=PyArray_SIZE(B);return n>0;}int32_t bid(int64_t i)const{int32_t v;std::memcpy(&v,b+i*bs,4);return v;}int32_t ask(int64_t i)const{int32_t v;std::memcpy(&v,a+i*as,4);return v;}double mid(int64_t i)const{return (double(float(bid(i)))+double(ask(i)))/2.;}int32_t spread(int64_t i)const{return ask(i)-bid(i);}};
// Original R5 basis, both sides independently. Only identical side-independent
// transforms are shared in this invocation. No late or cached market row.
bool basis5(const float* x,const Tape& q,int64_t d,bool ext,float* dest){
 const int n=ext?12:8, width=ext?180:101;float inp[48],expv[48],up[12],dn[12],scale[12],vol[13],logv[13];float spread=std::max(1.f,x[225]);
 for(int k=0;k<n;k++){auto* z=x+16*k;for(int j=0;j<4;j++)inp[k*4+j]=std::min(j==0?z[2]+0.f:z[2+j],25.f);}
 if(!unary(EXPM1,inp,n*4,NPY_FLOAT,expv))return false;
 for(int k=0;k<n;k++){up[k]=expv[k*4]+expv[k*4+2];dn[k]=expv[k*4+1]+expv[k*4+3];float root=std::sqrt(up[k]+dn[k]);scale[k]=root+spread+2.f;vol[k]=root/(spread+2.f);}
 vol[n]=spread;if(!unary(LOG1P,vol,n+1,NPY_FLOAT,logv))return false;
 float arc[2]{},arcout[2]{};if(ext){for(int k=0;k<2;k++)arc[k]=x[213+5*k]/100.f;if(!unary(ARCSINH,arc,2,NPY_FLOAT,arcout))return false;}
 for(int s=0;s<2;s++){
  float sign=s?-1.f:1.f;float re[12],loc[12];float* out=dest+s*width;float* p=out;auto add=[&](auto a){*p++=float(clip(a,decltype(a)(-6),decltype(a)(6)));};add(1.f);
  for(int k=0;k<n;k++){auto* z=x+16*k;float r=-sign*(z[0]+z[1])/scale[k],eff=-sign*(z[6]+z[7])/2.f,l=(z[8]+z[9])/2.f;if(!s)l=1.f-l;float asym=sign*(up[k]-dn[k])/(up[k]+dn[k]+1.f);re[k]=r;loc[k]=l;add(r);add(eff);add(l);add(asym);add(sign*z[12]);add(logv[k]);add(pos(r)*l);add(r*asym);}
  const int pairs[6][2]={{0,2},{1,4},{2,6},{4,7},{6,9},{8,11}};
  for(int k=0;k<(ext?6:4);k++){int a=pairs[k][0],b=pairs[k][1];add(re[b]-re[a]);add((re[b]-re[a])*loc[b]);add(re[a]*re[b]);add(logv[a]-logv[b]);}
  for(int k=0;k<4;k++){int j=192+5*k;add(sign*x[j]);add(sign*x[j+1]/(spread+20*(1<<k)));add(sign*x[j+2]/(spread+20*(1<<k)));add(x[j+3]/10.f);}
  add(logv[n]/4.f);add(x[223]);add(x[224]);add(x[226]/8.f);
  if(ext){double mid=q.mid(d);int32_t sp=q.spread(d);auto ix=[&](int l){return std::max<int64_t>(0,d-l);};
   for(int lag:{1,2,4,8,16,32,64}){int64_t i=ix(lag);double den=double(spread)+std::sqrt(double(lag))*4.;double u=double(sign)*(mid-q.mid(i))/den;add(u);add(double(sp-q.spread(i))/double(spread+2.f));add(u*double(re[2]));}
   for(int lag:{4,16,64}){double den=double(spread)+std::sqrt(double(lag))*4.;double acc=double(sign)*(mid-2.*q.mid(ix(lag/2))+q.mid(ix(lag)))/den;add(acc);add((acc>0.?acc:0.)*double(pos(re[2])));}
   for(int n0:{8,32}){float B=0,A=0,area=0,turn=0;double last=0.;for(int k=n0;k>0;k--){int64_t j=ix(k),i=ix(k-1);int32_t db=q.bid(i)-q.bid(j),da=q.ask(i)-q.ask(j);area=float(double(area)+(double(B)*double(da)-double(A)*double(db)));B=float(double(B)+db);A=float(double(A)+da);int32_t step=(s?-1:1)*(db+da);turn+=float(step>0&&last<0);if(step)last=step;}
    double den=double(spread)+4.*std::sqrt(double(n0));add(double(sign*area)/(den*den));add(turn/float(n0));add(double(sign*(B+A))/den);}
   for(int k=0;k<2;k++){int j=213+5*k;add(arcout[k]);add(x[j+1]);add(x[j+4]);}
  }
  if(p-out!=width){err("R5 basis width");return false;}
 }
 return true;
}
PyObject* r5(PyObject*,PyObject* args){
 if(!tuple(args,7))return err("R5 arity");auto* x=fp(item(args,0),234);Tape tape;int64_t d=number(args,3);bool ext=PyObject_IsTrue(item(args,4));auto* bank=item(args,5);auto* chosen=item(args,6);if(!x||PyErr_Occurred())return nullptr;if(!tape.init(item(args,1),item(args,2))||d<0||d>=tape.n||!finite(x,228))Py_RETURN_NONE;
 // Bounded predecessor-only quote access. Atypical integer ranges take the original path.
 if(ext){for(int64_t i=std::max<int64_t>(0,d-64);i<=d;i++){if(std::abs(int64_t(tape.bid(i)))>500000000 || std::abs(int64_t(tape.ask(i)))>500000000)Py_RETURN_NONE;}}
 int w=ext?180:101,ow=ext?383:224;if(!tuple(bank,8)||!tuple(chosen,2))return err("R5 bank");Ref out=output(ow,NPY_FLOAT);if(!out)return nullptr;float* dst=writable(out.p,ow);if(!basis5(x,tape,d,ext,dst))return nullptr;if(!finite(dst,2*w))Py_RETURN_NONE;
 float* h=dst+2*w;float* m=h+8;
 for(int s=0;s<2;s++){Ref b=view(dst+s*w,w,NPY_FLOAT);if(!b)return nullptr;for(int k=0;k<4;k++){Ref z(PyNumber_MatrixMultiply(b.p,item(bank,s*4+k)));if(!z)return nullptr;auto* p=fp(z.p,1);if(!p)return nullptr;h[s*4+k]=p[0];}float a=h[4*s],bb=h[4*s+1],c=h[4*s+2],dd=h[4*s+3];auto* v=m+6*s;v[0]=a;v[1]=bb;v[2]=.6f*a+.25f*bb+.15f*c;v[3]=c;v[4]=.55f*c+.45f*(dd+1.f)/2.f;v[5]=.4f*a+.2f*bb+.25f*c+.15f*(dd+1.f)/2.f;}
 dst[2*w+20]=float(m[6]>m[0]);if(ext){dst[2*w+21]=float(m[7]>m[1]);dst[2*w+22]=float(m[9]>m[3]);}else{int a=int(number(chosen,0)),b=int(number(chosen,1));if(a<0||a>=6||b<0||b>=6||PyErr_Occurred())return err("R5 selection");dst[2*w+21]=float(m[6+b]>m[a]);}
 ++r5_calls;r5_heads+=8;ext?++r5b_calls:++r5a_calls;Py_INCREF(out.p);return out.p;
}
// Original V4 feature graph and independent frozen probability heads. Source
// matrix products keep NumPy operand rank/dtype/order; routing is scalar exact.
PyObject* v4(PyObject*,PyObject* args){
 if(!tuple(args,13))return err("V4 arity");auto* x=fp(item(args,0),234);auto* r1=fp(item(args,1),4);auto* r3=fp(item(args,2),6);auto* r4=fp(item(args,3),8);auto* a=fp(item(args,4),224);auto* b=fp(item(args,5),383);auto* e=fp(item(args,6),146);int64_t ord=number(args,7);auto* bi=dp(item(args,9),17);auto* th=dp(item(args,10),84);auto* ct=dp(item(args,11),20);double route_threshold=PyFloat_AsDouble(item(args,12));
 if(!x||!r1||!r3||!r4||!a||!b||!e||!bi||!th||!ct||PyErr_Occurred())return nullptr;
 if(!finite(x,234)||!finite(r1,4)||!finite(r3,6)||!finite(r4,8)||!finite(a,224)||!finite(b,383)||!finite(e,146))Py_RETURN_NONE;
 float sf[11][2]{};double sc[21][2]{};float z[2][2][4];float local[2][2][5];
 for(int s=0;s<2;s++){for(int j=0;j<4;j++){z[0][s][j]=a[202+4*s+j];z[1][s][j]=b[360+4*s+j];}
  for(int j=0;j<2;j++)std::copy_n(e+94+10*s+5*j,5,local[j][s]);
  sf[0][s]=r1[2*s+1]+4.f*r1[2*s];sf[1][s]=x[228+2*s+1]+4.f*x[228+2*s];sf[2][s]=(r3[2*s]>r3[2*s+1]?r3[2*s]:r3[2*s+1])+4.f*sf[1][s];sf[3][s]=sf[0][s]+.125f*(r4[3*s+1]+4.f*r4[3*s]);sf[4][s]=z[0][s][0];sf[5][s]=z[1][s][0];sf[6][s]=z[1][s][1];sf[7][s]=z[1][s][2];
 }
 sf[8][0]=.4f*z[0][0][0]+.2f*z[0][0][1]+.25f*z[0][0][2]+.15f*(z[0][0][3]+1.f)/2.f;sf[8][1]=z[0][1][0];sf[9][0]=z[1][0][0];sf[9][1]=z[1][1][2];float d=.5f*(sf[0][1]-sf[0][0])+float(.5*5.75248384475708)*(sf[9][1]-sf[9][0]);sf[10][0]=-d/2.f;sf[10][1]=d/2.f;
 for(int j=0;j<11;j++)for(int s=0;s<2;s++)sc[j][s]=sf[j][s];
 // Keep exact float32-to-float64 rank-3 @ float64 model operations used by original local path scores.
 double weights[2][5]={{.4,.2,.25,.15,0.},{.15,.1,.15,.1,.5}};npy_intp dims[]={1,2,5};
 for(int k=0;k<2;k++){Ref loc(PyArray_SimpleNewFromData(3,dims,NPY_FLOAT,local[k]));if(!loc)return nullptr;for(int j=0;j<2;j++){Ref w=view(weights[j],5,NPY_DOUBLE,false);if(!w)return nullptr;Ref v(PyNumber_MatrixMultiply(loc.p,w.p));if(!v)return nullptr;auto* p=dp(v.p,2);if(!p)return nullptr;std::copy_n(p,2,sc[11+2*k+j]);}}
 for(int s=0;s<2;s++){sc[15][s]=.4*sc[11][s]+.6*sc[14][s];sc[16][s]=s?sc[13][s]:sc[11][s];sc[17][s]=double(.5f*((sf[0][s]-2.f)/4.f))+.5*sc[15][s];}
 Ref out=output(329,NPY_FLOAT);if(!out)return nullptr;auto* dst=writable(out.p,329);float* p=dst;
 auto add=[&](auto x0){*p++=float(x0);};for(int i=0;i<4;i++)add(r1[i]);for(int i=228;i<232;i++)add(x[i]);for(int i=0;i<4;i++)add(r3[i]);for(int i=0;i<6;i++)add(r4[i]);
 for(int ext=0;ext<2;ext++)for(int j:{3,1,0,2})for(int s=0;s<2;s++)add(z[ext][s][j]);for(int k:{1,0})for(int s=0;s<2;s++)for(int j=0;j<5;j++)add(local[k][s][j]);for(int j=0;j<18;j++)for(int s=0;s<2;s++)add(sc[j][s]);
 const int cols[]={8,9,11,24,25,27,40,41,43,72,73,75,120,121,123,152,153,155,184,185,187,208,209,210,211,212,213,214,215,216,217,218,219,220,221,222,223,224,225,226,227};for(int j:cols)add(x[j]);if(p-dst!=131)return err("V4 feature width");if(!finite(dst,131))Py_RETURN_NONE;
 Ref X=view(dst,131,NPY_FLOAT);if(!X)return nullptr;Ref zprod(PyNumber_MatrixMultiply(X.p,item(args,8)));if(!zprod)return nullptr;auto* zp=dp(zprod.p,17);if(!zp)return nullptr;double logit[17],ex[17],prob[17];for(int j=0;j<17;j++)logit[j]=-clip(zp[j]+bi[j],-60.,60.);if(!unary(EXP,logit,17,NPY_DOUBLE,ex))return nullptr;
 for(int j=0;j<17;j++){prob[j]=1./(1.+ex[j]);add(prob[j]);}
 for(int s=0;s<2;s++){auto* q=prob+7*s;sc[18][s]=.25*q[0]+.25*q[1]+.5*q[2];sc[19][s]=.15*q[0]+.25*q[2]+.35*q[3]+.25*q[4];sc[20][s]=.15*q[0]+.3*q[3]+.3*q[5]+.25*q[6];}
 for(int j=0;j<21;j++)for(int s=0;s<2;s++)add(sc[j][s]);for(int j=0;j<21;j++)add(sc[j][1]>sc[j][0]);
 double direction=.2*prob[14]+.3*prob[15]+.5*prob[16];int side=direction>.5;double* opp=sc[19];int econ=opp[1]>opp[0];double ev=opp[side],confidence=std::abs(direction-.5)*2.;auto ctrl=int(((uint64_t(ord)*uint64_t(2654435761))>>31)&1);double comps[5][2]={{double(econ),opp[econ]},{double(side),ev},{double(side),ev*(.6+.4*confidence)},{double(side),.5*ev+.25*prob[7*side+5]+.25*prob[7*side+6]},{double(ctrl),opp[econ]}};
 for(auto& c:comps)for(double v:c)add(v);for(int j=0;j<21;j++)for(int k=0;k<4;k++){double best=std::max(sc[j][0],sc[j][1]);add(best>=(j<11?double(float(th[4*j+k])):th[4*j+k]));}for(int j=0;j<5;j++)for(int k=0;k<4;k++)add(comps[j][1]>=ct[4*j+k]);add(side);add(ev);add(direction);add(ev>=route_threshold);if(p-dst!=329)return err("V4 packet width");
 ++v4_calls;Py_INCREF(out.p);return out.p;
}

// V7 full source packet. Original independent Ridge.predict, group FastConfig,
// and membership distance/argpartition/weight routine remain the numerical
// kernels. Native packet does the two directional bases, selection, original
// narrow+prototype scores, and transmission without Python per-field arrays.
bool ridge7(float* x,PyObject* entry,int n,int width,float* dst){
 if(!tuple(entry,4)){err("V7 ridge descriptor");return false;}
 const int64_t* cols=nullptr;if(item(entry,0)!=Py_None){cols=data<int64_t>(item(entry,0),NPY_INT64,n);if(!cols)return false;}
 Ref a=output(n,NPY_FLOAT);if(!a)return false;float* v=writable(a.p,n);for(int i=0;i<n;i++){int j=cols?int(cols[i]):i;if(j<0||j>=278){err("V7 column");return false;}v[i]=x[j];}
 Ref b(PyObject_CallFunctionObjArgs(item(entry,1),a.p,item(entry,2),nullptr));if(!b)return false;
 Ref r(PyObject_CallOneArg(item(entry,3),b.p));if(!r)return false;auto* p=fp(r.p,width);if(!p)return false;std::copy_n(p,width,dst);return true;
}
bool tree7(PyObject* group,PyObject* x,float* dst){Ref r(PyObject_CallOneArg(group,x));if(!r)return false;auto* p=dp(r.p,2);if(!p)return false;for(int i=0;i<2;i++)dst[i]=float(p[i]);return true;}
PyObject* v7(PyObject*,PyObject* args){
 if(!tuple(args,11))return err("V7 arity");auto* raw=dp(item(args,0),30);auto* v6=dp(item(args,1),524);auto* geo=fp(item(args,2),192);auto* ridge=item(args,3);auto* trees=item(args,4);auto* masses=dp(item(args,8),96*2*6);auto* glob=dp(item(args,9),12);auto* broadtrees=item(args,10);if(!raw||!v6||!geo||!masses||!glob)return nullptr;
 if(!tuple(ridge,6)||!tuple(trees,2)||!tuple(broadtrees,2))return err("V7 bank");
 float x[278],p[14]{},q[14]{},o[16][4];int j=0;for(int i=443;i<455;i++)x[j++]=float(v6[i]);for(int i=389;i<443;i++)x[j++]=float(v6[i]);for(int i=0;i<192;i++)x[j++]=geo[i];for(int i=21;i<29;i++)x[j++]=float(raw[i]);for(int k=0;k<16;k++)for(int l=0;l<4;l++)o[k][l]=float(v6[460+4*k+l]);for(int k:{10,6,14,11})for(int l=1;l<4;l++)x[j++]=o[k][l];if(j!=278)return err("V7 input width");if(!finite(x,278))Py_RETURN_NONE;for(auto& row:o){if(!finite(row,4))Py_RETURN_NONE;}
 int side=int(o[10][0]>=0.f?o[10][0]:float(o[10][1]>0));int bs=int(o[8][0]>=0.f?o[8][0]:float(o[8][1]>0));
 Ref X=view(x,278,NPY_FLOAT);if(!X)return nullptr;
 for(int s=0;s<2;s++){float z[2],perfect;if(!ridge7(x,item(ridge,s*3),214,2,z)||!ridge7(x,item(ridge,s*3+1),214,1,&perfect))return nullptr;p[s]=clip(z[0],.01f,.99f);p[2+s]=z[1];p[4+s]=clip(perfect,.01f,.99f);if(side==s){if(!ridge7(x,item(ridge,s*3+2),278,2,p+6)||!tree7(item(trees,s),X.p,p+8))return nullptr;}}
 const int a[]={10,6,14,11};for(int k=0;k<4;k++)p[10+k]=o[a[k]][1];
 Ref mem(PyObject_CallFunctionObjArgs(item(args,5),X.p,item(args,6),item(args,7),nullptr));if(!mem||!tuple(mem.p,2))return err("V7 original memberships");auto* id=data<int64_t>(item(mem.p,0),NPY_INT64,4);auto* wt=fp(item(mem.p,1),4);if(!id||!wt)return nullptr;
 for(int s=0;s<2;s++){double z[6]{};for(int k=0;k<4;k++){if(id[k]<0||id[k]>=96)return err("V7 membership ID");auto* m=masses+id[k]*12+6*s;for(int l=0;l<6;l++)z[l]+=m[l]*double(wt[k]);}auto* g=glob+6*s;q[s]=float((z[1]+50.*g[1]/g[0])/(z[0]+50.));q[s+2]=float((z[2]+50.*g[2]/g[0])/(z[0]+50.));q[s+4]=float((z[4]+80.*g[4]/g[3])/(z[3]+80.));if(s==bs&&!tree7(item(broadtrees,s),X.p,q+8))return nullptr;}
 if(bs==0||bs==1){q[6]=q[1-bs]-q[bs];q[7]=q[3-bs]-q[2+bs];}const int b[]={8,10,14,11};for(int k=0;k<4;k++)q[k+10]=o[b[k]][1];int order[]={0,1,2,3};std::sort(order,order+4,[&](int a0,int b0){return id[a0]<id[b0];});
 Ref out=output(314,NPY_DOUBLE);if(!out)return nullptr;double* dest=const_cast<double*>(dp(out.p,314));for(int i=0;i<278;i++)dest[i]=double(x[i]);for(int i=0;i<14;i++){dest[278+i]=double(p[i]);dest[292+i]=double(q[i]);}for(int k=0;k<4;k++){dest[306+k]=double(id[order[k]]);dest[310+k]=double(wt[order[k]]);}if(!finite(dest,314))return err("V7 nonfinite packet");++v7_calls;Py_INCREF(out.p);return out.p;
}

PyObject* stats(PyObject*,PyObject*){return Py_BuildValue("{sK,sK,sK,sK,sK,sK}","r5_calls",r5_calls,"r5a_calls",r5a_calls,"r5b_calls",r5b_calls,"r5_heads",r5_heads,"v4_calls",v4_calls,"v7_calls",v7_calls);}
PyMethodDef methods[]={{"configure",configure,METH_VARARGS,nullptr},{"r5",r5,METH_VARARGS,nullptr},{"v4",v4,METH_VARARGS,nullptr},{"v7",v7,METH_VARARGS,nullptr},{"stats",stats,METH_NOARGS,nullptr},{nullptr,nullptr,0,nullptr}};
PyModuleDef mod={PyModuleDef_HEAD_INIT,"_source_packets",nullptr,-1,methods};
}
PyMODINIT_FUNC PyInit__source_packets(){import_array();return PyModule_Create(&mod);}
