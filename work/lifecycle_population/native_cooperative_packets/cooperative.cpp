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
int64_t integer(PyObject* t,int i){return PyLong_AsLongLong(item(t,i));}
Ref attr(PyObject* o,const char* n){return Ref(PyObject_GetAttrString(o,n));}
Ref view(void* p,int n,int type,bool row=true){npy_intp d[]={1,n};return Ref(PyArray_SimpleNewFromData(row?2:1,row?d:d+1,type,p));}
Ref out(int n,int type,bool row=true){npy_intp d[]={1,n};return Ref(PyArray_SimpleNew(row?2:1,row?d:d+1,type));}
template<class T> const T* data(PyObject* a,int type,npy_intp n){if(!PyArray_CheckExact(a)){err("packet array type");return nullptr;}auto* x=reinterpret_cast<PyArrayObject*>(a);if(PyArray_TYPE(x)!=type||(n>=0&&PyArray_SIZE(x)!=n)||!PyArray_ISCARRAY_RO(x)||!PyArray_ISNOTSWAPPED(x)){err("packet ndarray layout/type/width");return nullptr;}return reinterpret_cast<const T*>(PyArray_DATA(x));}
const float* fp(PyObject* a,int n){return data<float>(a,NPY_FLOAT,n);}const double* dp(PyObject* a,int n){return data<double>(a,NPY_DOUBLE,n);}
template<class T> bool finite(const T* a,int n){for(int i=0;i<n;i++)if(!std::isfinite(a[i]))return false;return true;}
template<class T> T clip(T x,T a,T b){return x<a?a:x>b?b:x;}
template<class T> bool unary(PyObject* f,T* a,int n,int type,T* dest){Ref x=view(a,n,type,false);if(!x)return false;Ref r(PyObject_CallOneArg(f,x.p));if(!r)return false;auto* v=data<T>(r.p,type,n);if(!v)return false;std::copy_n(v,n,dest);return true;}
PyObject *EXPM1=nullptr,*LOG1P=nullptr,*EXP=nullptr,*TANH=nullptr;
uint64_t cde_calls=0,cde_heads=0,v6_calls=0,v6_heads=0,v18_calls=0,v18_probes=0,v18_cohorts=0,v18_routes=0,v18_warm=0;
PyObject* configure(PyObject*,PyObject* args){if(!tuple(args,4))return err("ufunc arity");PyObject** f[]={&EXPM1,&LOG1P,&EXP,&TANH};for(int i=0;i<4;i++){auto* v=item(args,i);if(!PyCallable_Check(v))return err("ufunc");Py_INCREF(v);Py_XDECREF(*f[i]);*f[i]=v;}Py_RETURN_NONE;}
// R5C/D and E retain separate side/population/context heads, exact folded
// current-row basis and original rank-3 local path reductions.
PyObject* cde(PyObject*,PyObject* args){
 if(!tuple(args,10))return err("R5CDE arity");
 const auto* x=fp(item(args,0),234);const auto* parent=fp(item(args,1),2);const auto* b=fp(item(args,2),383);auto* bank=item(args,3);int buy=int(integer(args,4)),sell=int(integer(args,5));double blend=PyFloat_AsDouble(item(args,6)),scale=PyFloat_AsDouble(item(args,7));auto* thresholds=dp(item(args,8),8);float pivot=float(PyFloat_AsDouble(item(args,9)));
 if(!x||!parent||!b||!thresholds||PyErr_Occurred())return nullptr;
 if(!tuple(bank,16)||buy<0||buy>=6||sell<0||sell>=6)return err("R5CDE descriptor");
 if(!finite(x,228)||!finite(parent,2)||!finite(b,383))Py_RETURN_NONE;
 float z[4],ev[4],logv,vol;
 for(int j=0;j<4;j++)z[j]=std::min(x[34+j],25.f);
 if(!unary(EXPM1,z,4,NPY_FLOAT,ev))return nullptr;
 vol=std::sqrt(((ev[0]+ev[1])+ev[2])+ev[3])/(x[225]+2.f);
 if(!unary(LOG1P,&vol,1,NPY_FLOAT,&logv))return nullptr;
 float ex[3]={-2.f*(logv-pivot),-5.f*(x[102]+x[103]),5.f*(x[102]+x[103])},eg[3];
 if(!unary(EXP,ex,3,NPY_FLOAT,eg))return nullptr;
 float h=1.f/(1.f+eg[0]),g[2][4],local[2][2][4][5],mix[2][2][5];
 for(int s=0;s<2;s++){
  float u=1.f/(1.f+eg[s+1]);g[s][0]=(1.f-h)*(1.f-u);g[s][1]=(1.f-h)*u;g[s][2]=h*(1.f-u);g[s][3]=h*u;
  Ref X=view(const_cast<float*>(b+s*180),180,NPY_FLOAT);if(!X)return nullptr;
  for(int k=0;k<2;k++){
   for(int l=0;l<4;l++){Ref r(PyNumber_MatrixMultiply(X.p,item(bank,s*8+k*4+l)));if(!r)return nullptr;auto* q=fp(r.p,5);if(!q)return nullptr;std::copy_n(q,5,local[s][k][l]);}
   for(int j=0;j<5;j++){float t=0;for(int l=0;l<4;l++)t+=g[s][l]*local[s][k][l][j];mix[s][k][j]=t;}
  }
 }
 float c[2]={b[368+buy],b[374+sell]};float d=float(1.-blend)*(parent[1]-parent[0])+float(blend*scale)*(c[1]-c[0]);
 double sc[8][2]{};for(int s=0;s<2;s++)sc[0][s]=double((parent[s]-2.f)/4.f);
 double w[2][5]={{.4,.2,.25,.15,0.},{.15,.1,.15,.1,.5}};npy_intp dims[]={1,2,5};
 for(int k=0;k<2;k++){float x2[2][5];for(int s=0;s<2;s++)std::copy_n(mix[s][k],5,x2[s]);Ref a(PyArray_SimpleNewFromData(3,dims,NPY_FLOAT,x2));if(!a)return nullptr;
  for(int j=0;j<2;j++){Ref W=view(w[j],5,NPY_DOUBLE,false);if(!W)return nullptr;Ref y(PyNumber_MatrixMultiply(a.p,W.p));if(!y)return nullptr;auto* p=dp(y.p,2);if(!p)return nullptr;std::copy_n(p,2,sc[1+2*k+j]);}}
 for(int s=0;s<2;s++){sc[5][s]=.4*sc[1][s]+.6*sc[4][s];sc[6][s]=s?sc[3][s]:sc[1][s];sc[7][s]=double(.5f*float(sc[0][s]))+.5*sc[5][s];}
 Ref o=out(146,NPY_FLOAT);if(!o)return nullptr;auto* dest=const_cast<float*>(fp(o.p,146));float* p=dest;auto add=[&](auto a){*p++=float(a);};add(c[0]);add(c[1]);add(c[1]>c[0]);add(0.f);add(d);add(d>0.f);
 for(auto& row:g)for(float a:row)add(a);
 for(auto& side:local)for(auto& typ:side)for(auto& context:typ)for(float a:context)add(a);
 for(auto& side:mix)for(auto& typ:side)for(float a:typ)add(a);
 for(auto& row:sc)for(double a:row)add(a);
 for(auto& row:sc)add(row[1]>row[0]);
 for(int j=0;j<8;j++)add(std::max(sc[j][0],sc[j][1])>=(j==0?double(float(thresholds[j])):thresholds[j]));
 if(p-dest!=146)return err("R5CDE width");if(!finite(dest,146))Py_RETURN_NONE;
 ++cde_calls;cde_heads+=16;Py_INCREF(o.p);return o.p;
}
// The V6 frozen scaler basis remains the numerical kernel. The identical
// current-row z slice is reused for clusters instead of running the same
// scaler transform again. All original stream features and directional heads
// are output independently.
PyObject* v6(PyObject*,PyObject* args){
 if(!tuple(args,11))return err("V6 arity");
 auto* raw=dp(item(args,0),30);auto* x=fp(item(args,1),228);auto* q=fp(item(args,2),210);auto* d=fp(item(args,3),180);auto* bank=item(args,6);auto* cuts=dp(item(args,9),2);double trend=PyFloat_AsDouble(item(args,10));
 if(!raw||!x||!q||!d||!cuts||PyErr_Occurred())return nullptr;
 if(!finite(raw,30)||!finite(x,228)||!finite(q,210)||!finite(d,180)||raw[29]<0||raw[29]>=24||!tuple(bank,4))Py_RETURN_NONE;
 Ref features=out(389,NPY_FLOAT);if(!features)return nullptr;auto* f=const_cast<float*>(fp(features.p,389));int j=0;
 for(int k:{5,6,7})f[j++]=float(raw[k]);for(int k=8;k<21;k++)f[j++]=float(raw[k]);for(int k=0;k<5;k++)f[j++]=float(raw[k]);for(int k=21;k<29;k++)f[j++]=float(raw[k]);
 for(int k=0;k<12;k++)for(int l:{0,1,6,8,9,10,11,14})f[j++]=x[16*k+l];for(int k=0;k<6;k++)for(int l:{0,3,5,6,8,9,11,12,13,18,19,20,24,25})f[j++]=q[35*k+l];for(int k=0;k<180;k++)f[j++]=d[k];if(j!=389)return err("V6 feature width");
 float st[54],dd[16],dt[16];double di[7],diout[7],ctx[8],cout[8];j=0;
 auto stream=[&](double a){st[j++]=float(clip(a,-1.,1.));};stream(2.*raw[5]-1.);for(int k=0;k<3;k++)stream(2.*raw[k]-1.);stream(raw[7]-raw[6]);int i=0;for(int k:{0,1,2,6,9,10,11})di[i++]=raw[8+k];double div[]={8,2,1,1,20,1,1,5};for(int k=0;k<8;k++)ctx[k]=raw[21+k]/div[k];i=0;for(int k:{0,1,6,7,12,13,76,77,80,81,130,131,134,135,166,167})dd[i++]=d[k];
 if(!unary(TANH,di,7,NPY_DOUBLE,diout)||!unary(TANH,ctx,8,NPY_DOUBLE,cout)||!unary(TANH,dd,16,NPY_FLOAT,dt))return nullptr;
 for(double v:diout)stream(v);for(double v:cout)stream(v);for(float v:dt)stream(v);for(int k:{0,35,175})for(int l:{0,3,5,6,8,11})stream(q[k+l]);if(j!=54)return err("V6 stream width");
 Ref z(PyObject_CallFunctionObjArgs(item(args,4),features.p,item(args,5),nullptr));if(!z)return nullptr;auto* zp=fp(z.p,1168);if(!zp)return nullptr;
 float p[12]{};p[0]=float(raw[5]);p[1]=float(raw[6]);p[2]=float(raw[7]);
 for(int s=0;s<2;s++){Ref v(PyNumber_MatrixMultiply(z.p,item(bank,s)));if(!v)return nullptr;auto* a=fp(v.p,2);if(!a)return nullptr;p[3+s]=clip(a[0],.01f,.99f);p[5+s]=a[1];Ref w(PyNumber_MatrixMultiply(z.p,item(bank,2+s)));if(!w)return nullptr;auto* b=fp(w.p,1);if(!b)return nullptr;p[7+s]=clip(b[0],.01f,.99f);}
 double B[19];i=0;B[i++]=raw[5];for(int k=8;k<21;k++)B[i++]=raw[k];for(int k=0;k<3;k++)B[i++]=raw[k];B[i++]=raw[4]-raw[3];B[i++]=raw[7]-raw[6];
 Ref ab=view(B,19,NPY_DOUBLE);if(!ab)return nullptr;Ref pr(PyObject_CallOneArg(item(args,7),ab.p));if(!pr)return nullptr;auto* prob=dp(pr.p,2);if(!prob)return nullptr;p[9]=float(prob[1]);p[10]=float(raw[0]);p[11]=float(raw[1]);
 Ref cluster_input=view(const_cast<float*>(zp+1),110,NPY_FLOAT);if(!cluster_input)return nullptr;Ref cl(PyObject_CallOneArg(item(args,8),cluster_input.p));if(!cl)return nullptr;auto* clp=data<int32_t>(cl.p,NPY_INT32,1);if(!clp)return nullptr;
 int vol=int(std::upper_bound(cuts,cuts+2,raw[21])-cuts),tr=raw[22]<-trend?0:raw[22]>trend?2:1,hour=int(raw[29])/4;int group[]={0,1+hour*9+vol*3+tr,55+clp[0],119+vol*16+(p[0]>.5f)*8+(p[9]>.5f)*4+(p[10]>.5f)*2+(p[11]>.5f),167+hour*16+(p[0]>.5f)*8+(p[3]>p[4])*4+(p[5]>p[6])*2+(p[7]>p[8])};
 if(*std::max_element(group,group+5)>=263)return err("V6 group bounds");Ref result=out(460,NPY_DOUBLE);if(!result)return nullptr;auto* dest=const_cast<double*>(dp(result.p,460));j=0;for(int k=0;k<389;k++)dest[j++]=double(f[k]);for(float v:st)dest[j++]=double(v);for(float v:p)dest[j++]=double(v);for(int v:group)dest[j++]=v;if(j!=460)return err("V6 packet width");++v6_calls;v6_heads+=6;Py_INCREF(result.p);return result.p;
}
using Probe=int(*)(void*,int,const int64_t*,const int64_t*,const int32_t*,const int32_t*,float*,int64_t*);
using Cohort=int(*)(void*,int,const int64_t*,const int64_t*,const int8_t*,const int32_t*,const int32_t*,const float*,int,int8_t*,float*,int64_t*);
using Route=int(*)(int64_t,int64_t,int8_t,const float*,const double*,int,int,int64_t*);
int append(PyObject* b,int64_t dt,int64_t t,int p,PyObject* k,float z){
 Ref n(PyObject_CallMethod(b,"append","LLiOd",(long long)dt,(long long)t,p,k,double(z)));if(!n)return -1;return int(PyLong_AsLong(n.p));
}
int apply(int b,float s,const double* th){if(b==1 && double(s)>th[0])return 0;if(b==0 && double(-s)>th[1])return 1;return b;}
// Owns no historical state. Calls precisely the existing original buffer append,
// native cohort/probe/route functions, feature, frozen head and key owners.
PyObject* v18(PyObject*,PyObject* args){
 if(!tuple(args,12))return err("V18 arity");
 auto* owner=item(args,0);int m=int(integer(args,1));auto id=item(args,2);int64_t dt=integer(args,3),t=integer(args,4);int pop=int(integer(args,5));
 auto* p=data<int32_t>(item(args,6),NPY_INT32,2);auto* gg=dp(item(args,7),1340);auto* x=fp(item(args,8),96);auto* methods=item(args,9);auto* cal=item(args,10);auto* addresses=item(args,11);
 if(!p||!gg||!x||PyErr_Occurred())return nullptr;
 if(m<1||m>9||dt<0||t<0||pop<0||pop>3||p[0]<-1||p[0]>1||p[1]<-1||p[1]>1)return err("V18 domain");
 if(!tuple(methods,3)||!tuple(cal,4)||!tuple(addresses,3))return err("V18 descriptor");
 auto* th=dp(item(cal,0),24);auto* pth=dp(item(cal,1),20);auto* cth=dp(item(cal,2),24);auto* fb=data<uint8_t>(item(cal,3),NPY_UINT8,12);
 auto probe_step=reinterpret_cast<Probe>(PyLong_AsVoidPtr(item(addresses,0)));auto cohort_step=reinterpret_cast<Cohort>(PyLong_AsVoidPtr(item(addresses,1)));auto route_step=reinterpret_cast<Route>(PyLong_AsVoidPtr(item(addresses,2)));
 if(!th||!pth||!cth||!fb||!probe_step||!cohort_step||!route_step||PyErr_Occurred())return nullptr;
 Ref slot=attr(owner,"slots"),month=attr(owner,"month");
 if(!slot||!month)return nullptr;auto* slots=const_cast<int64_t*>(data<int64_t>(slot.p,NPY_INT64,36));if(!slots)return nullptr;
 if(PyLong_AsLong(month.p)!=m){if(PyErr_Occurred())return nullptr;Ref mo(PyLong_FromLong(m));if(!mo||PyObject_SetAttrString(owner,"month",mo.p)<0)return nullptr;std::fill_n(slots,36,int64_t(-1));}
 Ref gf=out(1340,NPY_FLOAT),xr=view(const_cast<float*>(x),96,NPY_FLOAT),dd=view(&dt,1,NPY_INT64,false),pp=view(&pop,1,NPY_INT32,false);
 if(!gf||!xr||!dd||!pp)return nullptr;auto* g=const_cast<float*>(fp(gf.p,1340));for(int j=0;j<1340;j++)g[j]=float(gg[j]);
 Ref X(PyObject_CallFunctionObjArgs(item(methods,0),xr.p,gf.p,dd.p,pp.p,nullptr));if(!X)return nullptr;auto* xp=fp(X.p,342);if(!xp)return nullptr;
 Ref mm(PyLong_FromLong(m));if(!mm)return nullptr;Ref frozen(PyObject_CallFunctionObjArgs(item(methods,1),mm.p,X.p,nullptr));if(!frozen||!tuple(frozen.p,3))return err("V18 frozen result");
 auto* z=fp(item(frozen.p,0),48);auto* sc=fp(item(frozen.p,1),5);auto* qual=fp(item(frozen.p,2),2);if(!z||!sc||!qual)return nullptr;
 Ref h=view(g+156,84,NPY_FLOAT);if(!h)return nullptr;Ref kk(PyObject_CallFunctionObjArgs(item(methods,2),xr.p,h.p,dd.p,pp.p,nullptr));if(!kk)return nullptr;auto* keys=data<int32_t>(kk.p,NPY_INT32,6);if(!keys)return nullptr;
 Ref kv=view(const_cast<int32_t*>(keys),6,NPY_INT32,false),all=attr(owner,"all"),ph=attr(owner,"ph"),ch=attr(owner,"ch"),buf=attr(owner,"buff"),ids=attr(owner,"ids");if(!kv||!all||!ph||!ch||!buf||!ids)return nullptr;
 auto* handles=data<uint64_t>(ch.p,NPY_UINT64,10);void* probe_handle=PyLong_AsVoidPtr(ph.p);if(!handles||!probe_handle||PyErr_Occurred())return nullptr;
 int i=append(all.p,dt,t,-1,kv.p,sc[4]);if(i<0)return err("V18 append probe");
 Ref ad=attr(all.p,"dt"),at=attr(all.p,"t"),ay=attr(all.p,"y"),ak=attr(all.p,"keys"),ap=attr(all.p,"pro");if(!ad||!at||!ay||!ak||!ap)return nullptr;
 auto* adp=data<int64_t>(ad.p,NPY_INT64,-1);auto* atp=data<int64_t>(at.p,NPY_INT64,-1);auto* ayp=data<int32_t>(ay.p,NPY_INT32,-1);auto* akp=data<int32_t>(ak.p,NPY_INT32,-1);auto* app=const_cast<float*>(fp(ap.p,-1));if(!adp||!atp||!ayp||!akp||!app)return nullptr;
 int64_t rc[3];if(!probe_step(probe_handle,i,adp,atp,ayp,akp,app,rc))return err("V18 probe step failed");++v18_probes;
 float probe[6],ps[5];std::copy_n(app+i*6,6,probe);std::copy_n(probe,4,ps);ps[4]=.65f*probe[2]+.35f*sc[4];
 int c[]={-1,-1};float ev[2][5][6]{},co[2][3][14];Ref result=out(654,NPY_DOUBLE,false),policy=out(46,NPY_INT32,false);if(!result||!policy)return nullptr;auto* o=const_cast<int32_t*>(data<int32_t>(policy.p,NPY_INT32,46));int j=0;
 const int fixed[]={0,0,1,2,3,4};const int cr[]={0,1,2,2,2,2},um[]={0,0,0,1,0,1};
 for(int mode=0;mode<2;mode++){
  int b=p[mode];for(int k=0;k<6;k++)o[j++]=apply(b,sc[fixed[k]],th+mode*12+2*k);o[j++]=b>=0&&m>1?int(sc[4]<0):b;
  if(b>=0){
   Ref r(PySequence_GetItem(buf.p,mode));if(!r)return nullptr;int k=append(r.p,dt,t,b,kv.p,sc[4]);if(k<0)return err("V18 append cohort");c[mode]=k;
   Ref rd=attr(r.p,"dt"),rt=attr(r.p,"t"),rp=attr(r.p,"p"),ry=attr(r.p,"y"),rk=attr(r.p,"keys"),rz=attr(r.p,"z"),ro=attr(r.p,"o"),re=attr(r.p,"e");if(!rd||!rt||!rp||!ry||!rk||!rz||!ro||!re)return nullptr;
   auto* rdp=data<int64_t>(rd.p,NPY_INT64,-1);auto* rtp=data<int64_t>(rt.p,NPY_INT64,-1);auto* rpp=data<int8_t>(rp.p,NPY_INT8,-1);auto* ryp=data<int32_t>(ry.p,NPY_INT32,-1);auto* rkp=data<int32_t>(rk.p,NPY_INT32,-1);auto* rzp=fp(rz.p,-1);auto* rop=const_cast<int8_t*>(data<int8_t>(ro.p,NPY_INT8,-1));auto* rep=const_cast<float*>(fp(re.p,-1));if(!rdp||!rtp||!rpp||!ryp||!rkp||!rzp||!rop||!rep)return nullptr;
   auto cap=PyArray_SIZE(reinterpret_cast<PyArrayObject*>(rd.p));if(k>=cap)return err("V18 cohort capacity");
   for(int v=0;v<5;v++){
    if(!cohort_step(reinterpret_cast<void*>(uintptr_t(handles[mode*5+v])),k,rdp,rtp,rpp,ryp,rkp,rzp,v,rop+v*cap,rep+v*cap*6,rc))return err("V18 cohort step failed");
    ++v18_cohorts;o[j++]=rop[v*cap+k];std::copy_n(rep+(v*cap+k)*6,6,ev[mode][v]);
   }
  }else for(int k=0;k<5;k++)o[j++]=-1;
  for(int k=0;k<5;k++)o[j++]=apply(b,ps[k],pth+mode*10+2*k);
  auto* direct=g+1202+76*mode;
  for(int k=0;k<14;k++){int s=k%2;co[mode][0][k]=.70f*direct[k]+.30f*qual[s];co[mode][1][k]=.65f*direct[k]+.35f*probe[4+s];co[mode][2][k]=.65f*direct[k]+.20f*qual[s]+.15f*probe[4+s]+.10f*(s?-ps[4]:ps[4]);}
  for(int k=0;k<6;k++){if(fb[mode*6+k])o[j++]=b;else{o[j++]=route_step(dt,t,int8_t(b),co[mode][cr[k]],cth+mode*12+k*2,um[k],3,slots+mode*18+k*3);++v18_routes;}}
 }
 if(j!=46)return err("V18 policy width");Ref idtuple(Py_BuildValue("(iii)",i,c[0],c[1]));if(!idtuple||PyDict_SetItem(ids.p,id,idtuple.p)<0)return nullptr;
 auto* dest=const_cast<double*>(dp(result.p,654));j=0;auto add=[&](const auto* p,int n){for(int k=0;k<n;k++)dest[j++]=double(p[k]);};add(x,96);add(xp,342);add(z,48);add(sc,5);add(qual,2);add(keys,6);add(probe,6);add(ps,5);for(auto& modes:ev)for(auto& row:modes)add(row,6);for(auto& modes:co)for(auto& row:modes)add(row,14);if(j!=654)return err("V18 output width");++v18_calls;if(m>1)++v18_warm;
 return PyTuple_Pack(2,result.p,policy.p);
}
PyObject* stats(PyObject*,PyObject*){return Py_BuildValue("{s:K,s:K,s:K,s:K,s:K,s:K,s:K,s:K,s:K}","cde_calls",cde_calls,"cde_heads",cde_heads,"v6_calls",v6_calls,"v6_heads",v6_heads,"v18_calls",v18_calls,"v18_probe_steps",v18_probes,"v18_cohort_steps",v18_cohorts,"v18_route_steps",v18_routes,"v18_warm",v18_warm);}
PyMethodDef methods[]={{"configure",configure,METH_VARARGS,nullptr},{"cde",cde,METH_VARARGS,nullptr},{"v6",v6,METH_VARARGS,nullptr},{"v18",v18,METH_VARARGS,nullptr},{"stats",stats,METH_NOARGS,nullptr},{nullptr,nullptr,0,nullptr}};
PyModuleDef module={PyModuleDef_HEAD_INIT,"_cooperative",nullptr,-1,methods};
}
PyMODINIT_FUNC PyInit__cooperative(){import_array();return PyModule_Create(&module);}
