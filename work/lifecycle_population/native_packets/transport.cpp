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
#include "../speed9/stage_routes.cpp" // exact previously qualified complete route
namespace {
struct Ref {
    PyObject* p=nullptr;
    explicit Ref(PyObject* v=nullptr):p(v){}
    ~Ref(){Py_XDECREF(p);}
    Ref(const Ref&)=delete;Ref& operator=(const Ref&)=delete;
    explicit operator bool()const{return p!=nullptr;}
};
PyObject *TANH=nullptr,*COS=nullptr,*SIN=nullptr;
uint64_t direct19=0,direct20=0;
uint64_t v19_calls=0,v20_calls=0,v19_heads=0,v20_heads=0,v19_warm=0,v20_warm=0,v19_gates=0,v20_gates=0;
const float QN=std::numeric_limits<float>::quiet_NaN();
template<class T> bool finite(const T* a,int n){for(int i=0;i<n;i++)if(!std::isfinite(a[i]))return false;return true;}
PyObject* error(const char* s){if(!PyErr_Occurred())PyErr_SetString(PyExc_RuntimeError,s);return nullptr;}
PyObject* item(PyObject* t,int i){return PyTuple_GET_ITEM(t,i);}
int64_t num(PyObject* t,int i){return PyLong_AsLongLong(item(t,i));}
bool tuple(PyObject* t,int n){return PyTuple_CheckExact(t)&&PyTuple_GET_SIZE(t)==n;}
template<class T> const T* data(PyObject* a,int type,int count){
    if(!PyArray_CheckExact(a)){error("packet array type");return nullptr;}
    auto* x=reinterpret_cast<PyArrayObject*>(a);
    if(PyArray_TYPE(x)!=type||PyArray_SIZE(x)!=count||!PyArray_ISCARRAY_RO(x)||!PyArray_ISNOTSWAPPED(x)){error("packet array shape/dtype/layout");return nullptr;}
    return reinterpret_cast<const T*>(PyArray_DATA(x));
}
float* fdata(PyObject* a,int count){return const_cast<float*>(data<float>(a,NPY_FLOAT,count));}
int32_t* idata(PyObject* a,int count){return const_cast<int32_t*>(data<int32_t>(a,NPY_INT32,count));}
const double* ddata(PyObject* a,int count){return data<double>(a,NPY_DOUBLE,count);}
Ref view(float* p,int n,bool row){
    npy_intp dims[]={1,n};return Ref(PyArray_SimpleNewFromData(row?2:1,row?dims:dims+1,NPY_FLOAT,p));
}
Ref output(int n,int type,PyObject* dest=nullptr,int idx=0){
    if(dest&&dest!=Py_None){
        if(!tuple(dest,3)){error("direct output tuple");return Ref();}
        PyObject* obj=item(dest,idx);
        if(!PyArray_CheckExact(obj)){error("direct output array");return Ref();}
        auto* a=reinterpret_cast<PyArrayObject*>(obj);
        if(PyArray_TYPE(a)!=type||PyArray_NDIM(a)!=1||PyArray_DIM(a,0)!=n||
           !PyArray_ISCARRAY(a)||!PyArray_ISNOTSWAPPED(a)){error("direct output shape/dtype/writeability");return Ref();}
        Py_INCREF(obj);return Ref(obj);
    }
    npy_intp d[]={n};return Ref(PyArray_SimpleNew(1,d,type));
}
bool matmul(float* a,int n,bool row,PyObject* w,int width,float* out) {
    Ref x=view(a,n,row);if(!x)return false;
    Ref r(PyNumber_MatrixMultiply(x.p,w));if(!r)return false;
    auto* p=fdata(r.p,width);if(!p)return false;
    std::copy_n(p,width,out);return true;
}
// Use the original NumPy ufunc implementations for transcendental arithmetic,
// and its original matmul operator with exactly the original operand ranks.
// No scalar-libm approximation and no merged dot reductions.
bool activated(const float* x,int n,PyObject* mu,PyObject* sd,PyObject* A,PyObject* ph,
               int nc,float limit,float* u,float* co){
    auto* a=fdata(mu,n);auto* b=fdata(sd,n);auto* p=fdata(ph,nc);
    if(!a||!b||!p)return false;
    alignas(64) float z[216],s[32];
    for(int i=0;i<n;i++){float v=(x[i]-a[i])/b[i];z[i]=v < -limit ? -limit : v>limit ? limit : v;}
    Ref zv=view(z,n,true);if(!zv)return false;
    Ref t(PyObject_CallOneArg(TANH,zv.p));if(!t)return false;
    auto* tp=fdata(t.p,n);if(!tp)return false;std::copy_n(tp,n,u);
    if(!matmul(z,n,true,A,nc,s))return false;
    for(int j=0;j<nc;j++)s[j]=s[j]+p[j];
    Ref sv=view(s,nc,true);if(!sv)return false;
    Ref c(PyObject_CallOneArg(COS,sv.p));if(!c)return false;
    auto* cp=fdata(c.p,nc);if(!cp)return false;std::copy_n(cp,nc,co);
    return true;
}
bool basis19(const float* x,int n,PyObject* mod,float* out){
    alignas(64) float u[216],co[24];if(!activated(x,n,item(mod,0),item(mod,1),item(mod,2),item(mod,3),24,6.f,u,co))return false;
    float* p=out;*p++=1;std::copy_n(u,n,p);p+=n;std::copy_n(co,24,p);p+=24;
    if(n==78){
        const int a[]={0,8,16,24,32,1,9,17,25,33,40,48,56,43,51,59,64,65,66};
        const int b[]={2,10,18,26,34,6,14,22,30,38,41,49,57,44,52,60,40,41,42};
        for(int j=0;j<19;j++)*p++=u[a[j]]*u[b[j]];
        return p-out==122;
    }
    const int cols[]={0,1,2,3,6,8,9,10,14,16,17,18,22,24,25,26,30,32,33,34,38,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71};
    for(int j:cols)*p++=u[j]*u[j+144];
    return p-out==294;
}
bool pred20(const float* x,int n,PyObject* mod,int width,float* out){
    alignas(64) float u[216],co[32],b[465];
    if(!activated(x,n,item(mod,0),item(mod,1),item(mod,2),item(mod,3),32,5.f,u,co))return false;
    b[0]=1;std::copy_n(u,n,b+1);std::copy_n(co,32,b+1+n);
    for(int j=0;j<n;j++)b[33+n+j]=u[j]*u[j];
    return matmul(b,33+2*n,true,item(mod,4),width,out);
}
bool clock_features(int64_t dt,float* out){
    // Same Python scalar expression: dt / 86400000 * 2 * np.pi.
    double angle=double(dt)/86400000.0*2.0*3.14159265358979323846;
    Ref arg(PyFloat_FromDouble(angle));if(!arg)return false;
    Ref si(PyObject_CallOneArg(SIN,arg.p));Ref co(PyObject_CallOneArg(COS,arg.p));
    if(!si||!co)return false;
    out[0]=float(PyFloat_AsDouble(si.p));out[1]=float(PyFloat_AsDouble(co.p));return !PyErr_Occurred();
}
template<class T> void add(double*& out,const T* x,int n){for(int i=0;i<n;i++)*out++=double(x[i]);}
PyObject* configure(PyObject*,PyObject* args){
    PyObject *t,*c,*s;if(!PyArg_ParseTuple(args,"OOO",&t,&c,&s))return nullptr;
    if(!PyCallable_Check(t)||!PyCallable_Check(c)||!PyCallable_Check(s))return error("ufunc identity");
    Py_INCREF(t);Py_INCREF(c);Py_INCREF(s);Py_XDECREF(TANH);Py_XDECREF(COS);Py_XDECREF(SIN);TANH=t;COS=c;SIN=s;Py_RETURN_NONE;
}
PyObject* packet19(PyObject*,PyObject* args){
    // 14 arguments: month,stage,dt,pop,parent,x,x0,gate,main-model,pair-model,gate-models,main-table,pair-table,(delay,present)
    if(!tuple(args,15))return error("V19 packet arity");
    PyObject* dest=item(args,14);
    int m=int(num(args,0)),k=int(num(args,1)),pop=int(num(args,3));int64_t dt=num(args,2);
    if(PyErr_Occurred()||m<1||m>9||k<0||k>2||pop<0||pop>3)return error("V19 packet domain");
    auto* p=idata(item(args,4),2);auto* x=fdata(item(args,5),72);auto* x0=fdata(item(args,6),72);auto* gate=fdata(item(args,7),16);
    auto* cal=ddata(item(args,11),32);auto* pc=ddata(item(args,12),20);
    PyObject* delays=item(args,13);if(!tuple(delays,2))return error("V19 delay ABI");
    auto* delay=ddata(item(delays,0),8);auto* present=idata(item(delays,1),4);
    if(!p||!x||!x0||!gate||!cal||!pc||!delay||!present)return nullptr;
    if(!finite(x,72)||!finite(x0,72))Py_RETURN_NONE; // original path for unusual features
    alignas(64) float raw[78],b[122],hd[24],sc[12],fx[216],pb[294],ph[16],ps[4],gg[16];
    std::copy_n(x,72,raw);for(int j=0;j<4;j++)raw[72+j]=float(pop==j);
    if(!clock_features(dt,raw+76))return nullptr;
    std::fill_n(b,122,QN);std::fill_n(hd,24,QN);std::fill_n(sc,12,QN);std::fill_n(fx,216,QN);
    std::fill_n(pb,294,QN);std::fill_n(ph,16,QN);std::fill_n(ps,4,QN);std::copy_n(gate,16,gg);
    if(k){std::copy_n(x0,72,fx);std::copy_n(x,72,fx+72);for(int j=0;j<72;j++)fx[144+j]=x[j]-x0[j];}
    if(m>=2){
        PyObject* model=item(args,8);if(!tuple(model,12)||!basis19(raw,78,model,b))return error("V19 main basis");
        for(int s=0;s<2;s++){
            float* g=hd+12*s;float* ac=g+8;float* vi=g+10;float* co=g+11;
            if(!matmul(b,122,false,item(model,4+4*s),8,g)||!matmul(b,122,false,item(model,5+4*s),2,ac)||
               !matmul(b,122,false,item(model,6+4*s),1,vi)||!matmul(b,122,false,item(model,7+4*s),1,co))return nullptr;
            sc[s]=g[0]+.12f*g[1];
            sc[2+s]=.5f*g[4]+.3f*g[5]+.2f*(g[6]+g[7]);
            sc[4+s]=.65f*g[2]+.25f*g[3]+.1f*co[0];
            sc[6+s]=.55f*g[0]+.20f*g[3]+.15f*vi[0]+.10f*ac[0];
            sc[8+s]=g[1]+3.f*g[0];sc[10+s]=g[0];
        }v19_heads+=8;
        if(k){
            PyObject* pm=item(args,9);if(!tuple(pm,8)||!basis19(fx,216,pm,pb))return error("V19 paired basis");
            for(int s=0;s<2;s++){
                float* g=ph+8*s;float* u=g+4;
                if(!matmul(pb,294,false,item(pm,4+2*s),4,g)||!matmul(pb,294,false,item(pm,5+2*s),4,u))return nullptr;
                ps[s]=g[0]+.18f*g[1];ps[2+s]=u[2]+.12f*u[3];
            }v19_heads+=4;
        }
        if(k==0&&m>=3){
            PyObject* gates=item(args,10);if(!tuple(gates,8))return error("V19 gate bank");
            alignas(64) float gb[122];
            for(int mode=0;mode<2;mode++)if(p[mode]>=0)
                for(int j=0;j<2;j++)for(int it=0;it<2;it++){
                    int idx=mode*4+j*2+it;PyObject* gm=item(gates,idx);
                    if(!tuple(gm,5)||!basis19(raw,78,gm,gb)||!matmul(gb,122,false,item(gm,4),2,gg+2*idx))return error("V19 gate head");
                    ++v19_gates;
                }
        }
        ++v19_warm;
    }
    Ref a=output(854,NPY_DOUBLE,dest,0),o=output(48,NPY_INT32,dest,1),pr=output(48,NPY_FLOAT,dest,2);
    if(!a||!o||!pr)return nullptr;
    if(!tl_v19_route(m,k,p,sc,ps,gg,cal,pc,delay,present,idata(o.p,48),fdata(pr.p,48)))return error("V19 route");
    double* out=const_cast<double*>(ddata(a.p,854));double* dst=out;
    add(dst,x,72);add(dst,raw,78);add(dst,b,122);add(dst,hd,24);add(dst,sc,12);add(dst,fx,216);add(dst,pb,294);add(dst,ph,16);add(dst,ps,4);add(dst,gg,16);
    if(dst-out!=854)return error("V19 output width");
    std::copy_n(gg,16,gate);++v19_calls;if(dest!=Py_None)++direct19;return PyTuple_Pack(3,a.p,o.p,pr.p);
}
PyObject* packet20(PyObject*,PyObject* args){
    // month,stage,decision ordinal,origin ordinal,decision timestamp,origin timestamp,
    // parent, x,reg,px,state,main bank,pass bank,gate bank,main cal,pair cal
    if(!tuple(args,17))return error("V20 packet arity");
    PyObject* dest=item(args,16);
    int m=int(num(args,0)),k=int(num(args,1));int64_t d=num(args,2),origin=num(args,3),decision=num(args,4),dt=num(args,5);
    if(PyErr_Occurred()||m<1||m>9||k<0||k>2)return error("V20 packet domain");
    auto* p=idata(item(args,6),2);auto* x=fdata(item(args,7),72);auto* reg=fdata(item(args,8),84);auto* px=fdata(item(args,9),104);auto* state=idata(item(args,10),2);
    auto* cal=ddata(item(args,14),24);auto* pc=ddata(item(args,15),16);
    if(!p||!x||!reg||!px||!state||!cal||!pc)return nullptr;
    // The inactive passage packet deliberately contains NaN sentinels on
    // stages 1 and 2. They are transmitted intact, not used by any head.
    if(!finite(x,72)||!finite(reg,84)||(k==0&&m>=2&&!finite(px,104)))Py_RETURN_NONE;
    alignas(64) float raw[156],hd[30],sc[6]{},full[2]{},gate[4],pr_raw[188],ph[30],ps[6],pd[8],ds[4];
    int32_t st[2]={state[0],state[1]};
    std::copy_n(x,72,raw);std::copy_n(reg,84,raw+72);
    std::fill_n(hd,30,QN);std::fill_n(gate,4,QN);std::fill_n(pr_raw,188,QN);
    std::fill_n(ph,30,QN);std::fill_n(ps,6,QN);std::fill_n(pd,8,QN);std::fill_n(ds,4,QN);
    const bool any=p[0]>=0||p[1]>=0,active=k==0&&any;
    if(m>=2){
        PyObject* main=item(args,11);if(!tuple(main,6))return error("V20 main bank");
        for(int c=0;c<3;c++)for(int s=0;s<2;s++){
            int i=c*2+s;float* g=hd+5*i;
            if(!pred20(raw+(c==1?36:0),c==2?156:36,item(main,i),5,g))return nullptr;
            sc[i]=g[0]+.15f*g[1]+.25f*g[2]+.2f*g[4];if(c==2)full[s]=g[1]+3.f*g[0];
        }v20_heads+=6;++v20_warm;
    }
    if(k<2&&any){
        if(m>=3){auto* g=item(args,13);if(!tuple(g,2))return error("V20 gate bank");
            for(int mode=0;mode<2;mode++){if(!pred20(raw,156,item(g,mode),2,gate+2*mode))return nullptr;++v20_gates;}
        }else std::fill_n(gate,4,0.f);
    }
    if(k==0){std::copy_n(px,104,pr_raw);std::copy_n(reg,84,pr_raw+104);}
    if(active){
        std::fill_n(ps,6,0.f);std::fill_n(ds,4,0.f);
        if(m>=2){
            auto* pass=item(args,12);if(!tuple(pass,10))return error("V20 passage bank");
            for(int c=0;c<3;c++)for(int s=0;s<2;s++){
                int i=c*2+s;float* g=ph+5*i;
                if(!pred20(pr_raw+(c==1?72:0),c==0?72:c==1?116:188,item(pass,i),5,g))return nullptr;
                ps[i]=g[0]+.15f*g[1]+.25f*g[2]+.2f*g[4];
            }
            for(int i=0;i<4;i++){float* g=pd+2*i;if(!pred20(pr_raw,188,item(pass,6+i),2,g))return nullptr;ds[i]=g[0]+.3f*g[1];}
            v20_heads+=10;
        }
    }
    Ref a=output(696,NPY_DOUBLE,dest,0),o=output(40,NPY_INT32,dest,1),pr=output(40,NPY_FLOAT,dest,2);
    if(!a||!o||!pr)return nullptr;
    if(!tl_v20_route(m,k,d,origin,decision,dt,p,sc,full,gate,ps,ds,cal,pc,st,idata(o.p,40),fdata(pr.p,40)))return error("V20 route");
    double* out=const_cast<double*>(ddata(a.p,696));double* dst=out;
    add(dst,x,72);add(dst,reg,84);add(dst,raw,156);add(dst,hd,30);add(dst,sc,6);add(dst,full,2);add(dst,gate,4);
    add(dst,px,104);add(dst,pr_raw,188);add(dst,ph,30);add(dst,ps,6);add(dst,pd,8);add(dst,ds,4);add(dst,st,2);
    if(dst-out!=696)return error("V20 output width");
    state[0]=st[0];state[1]=st[1];++v20_calls;if(dest!=Py_None)++direct20;return PyTuple_Pack(3,a.p,o.p,pr.p);
}
PyObject* stats(PyObject*,PyObject*){
    return Py_BuildValue("{sK,sK,sK,sK,sK,sK,sK,sK,sK,sK}","v19_packets",v19_calls,"v20_packets",v20_calls,
      "v19_warm_packets",v19_warm,"v20_warm_packets",v20_warm,"v19_heads",v19_heads,"v20_heads",v20_heads,
      "v19_gate_heads",v19_gates,"v20_gate_heads",v20_gates,"v19_direct",direct19,"v20_direct",direct20);
}
PyMethodDef methods[]={{"configure",configure,METH_VARARGS,nullptr},{"v19",packet19,METH_VARARGS,nullptr},
    {"v20",packet20,METH_VARARGS,nullptr},{"stats",stats,METH_NOARGS,nullptr},{nullptr,nullptr,0,nullptr}};
PyModuleDef module={PyModuleDef_HEAD_INIT,"_transport",nullptr,-1,methods,nullptr,nullptr,nullptr,nullptr};
}
PyMODINIT_FUNC PyInit__transport(){import_array();return PyModule_Create(&module);}
