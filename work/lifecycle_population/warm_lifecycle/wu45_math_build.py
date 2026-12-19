"""Build a shared native math transport from the protected whole-stage V19/V20 kernel."""
from pathlib import Path
import hashlib,subprocess,sysconfig,numpy
W=Path(__file__).resolve().parent;D=W.parent/'native_packets';p=D/'transport.cpp'
s=p.read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError(('unqualified',a,s.count(a)))
 s=s.replace(a,b,1)
one('#include <numpy/arrayobject.h>','#include <numpy/arrayobject.h>\n#include <numpy/ufuncobject.h>')
one('#include "../speed9/stage_routes.cpp"','#include "../speed9/stage_routes.cpp"') if False else None
one('uint64_t direct19=0,direct20=0;','''uint64_t direct19=0,direct20=0, blas_calls=0, ufunc_calls=0, generic_calls=0, generic_fallback=0;
using Gemv=void(*)(int,int,int64_t,int64_t,float,const float*,int64_t,const float*,int64_t,float,float*,int64_t);
using Dot=float(*)(int64_t,const float*,int64_t,const float*,int64_t);
Gemv GEMV=nullptr;Dot DOT=nullptr;
struct Loop {
 PyUFuncGenericFunction f=nullptr;void* data=nullptr;
 bool bind(PyObject* o,int typ){
  if(!PyObject_TypeCheck(o,&PyUFunc_Type))return false;
  auto* u=reinterpret_cast<PyUFuncObject*>(o);
  if(u->nin!=1||u->nout!=1)return false;
  for(int i=0;i<u->ntypes;i++)if(u->types[2*i]==typ&&u->types[2*i+1]==typ){f=u->functions[i];data=u->data[i];return f!=nullptr;}
  return false;
 }
 template<class T>bool apply(T* a,int n,T*b) const {
  if(!f)return false;char* p[]={reinterpret_cast<char*>(a),reinterpret_cast<char*>(b)};
  npy_intp dims[]={n},steps[]={sizeof(T),sizeof(T)};f(p,dims,steps,data);++ufunc_calls;return !PyErr_Occurred();
 }
};
Loop TANH32,COS32,SIN64,COS64;
bool verify_generic=false;
bool product(const float*a,int n,const float*b,int w,float*out,bool fortran=false){
 if(!GEMV||!DOT||n<=0||w<=0)return false;
 if(w==1)out[0]=DOT(n,a,1,b,1);
 else GEMV(fortran?102:101,112,n,w,1.f,b,fortran?n:w,a,1,0.f,out,1);
 ++blas_calls;return true;
}''')
old='''    Ref x=view(a,n,row);if(!x)return false;
    Ref r(PyNumber_MatrixMultiply(x.p,w));if(!r)return false;
    auto* p=fdata(r.p,width);if(!p)return false;
    std::copy_n(p,width,out);return true;'''
new='''    const float* p=fdata(w,n*width);if(!p)return false;
    return product(a,n,p,width,out);'''
one(old,new)
one('''    Ref zv=view(z,n,true);if(!zv)return false;
    Ref t(PyObject_CallOneArg(TANH,zv.p));if(!t)return false;
    auto* tp=fdata(t.p,n);if(!tp)return false;std::copy_n(tp,n,u);''','''    if(!TANH32.apply(z,n,u))return false;''')
one('''    Ref sv=view(s,nc,true);if(!sv)return false;
    Ref c(PyObject_CallOneArg(COS,sv.p));if(!c)return false;
    auto* cp=fdata(c.p,nc);if(!cp)return false;std::copy_n(cp,nc,co);
    return true;''','''    return COS32.apply(s,nc,co);''')
one('''    Ref arg(PyFloat_FromDouble(angle));if(!arg)return false;
    Ref si(PyObject_CallOneArg(SIN,arg.p));Ref co(PyObject_CallOneArg(COS,arg.p));
    if(!si||!co)return false;
    out[0]=float(PyFloat_AsDouble(si.p));out[1]=float(PyFloat_AsDouble(co.p));return !PyErr_Occurred();''','''    double si=0,co=0;if(!SIN64.apply(&angle,1,&si)||!COS64.apply(&angle,1,&co))return false;
    out[0]=float(si);out[1]=float(co);return true;''')
one('PyObject* packet19(PyObject*,PyObject* args){','''PyObject* bind_math(PyObject*,PyObject* args){
 unsigned long long gemv,dot;int verify=0;
 if(!PyArg_ParseTuple(args,"KK|p",&gemv,&dot,&verify))return nullptr;
 GEMV=reinterpret_cast<Gemv>(uintptr_t(gemv));DOT=reinterpret_cast<Dot>(uintptr_t(dot));verify_generic=bool(verify);
 if(!GEMV||!DOT||!TANH32.bind(TANH,NPY_FLOAT)||!COS32.bind(COS,NPY_FLOAT)||!SIN64.bind(SIN,NPY_DOUBLE)||!COS64.bind(COS,NPY_DOUBLE))return error("native NumPy loop ABI");
 Py_RETURN_NONE;
}
// Native singleton and independent-row bank multiplication. No merged
// reductions, modified coefficients or fallback omissions.
PyObject* product_array(PyObject*,PyObject* args){
 PyObject *a,*b;if(!PyArg_ParseTuple(args,"OO",&a,&b))return nullptr;
 auto fallback=[&](){++generic_fallback;return PyNumber_MatrixMultiply(a,b);};
 if(!PyArray_CheckExact(a)||!PyArray_CheckExact(b))return fallback();
 auto*x=reinterpret_cast<PyArrayObject*>(a),*y=reinterpret_cast<PyArrayObject*>(b);
 if(PyArray_TYPE(x)!=NPY_FLOAT||PyArray_TYPE(y)!=NPY_FLOAT||!PyArray_ISCARRAY_RO(x)||!PyArray_ISNOTSWAPPED(x)||!PyArray_ISNOTSWAPPED(y)||!PyArray_ISALIGNED(y))return fallback();
 int ax=PyArray_NDIM(x),ay=PyArray_NDIM(y);if(ax<1||ax>3||ay<1||ay>2)return fallback();
 if((ax==2&&PyArray_DIM(x,0)!=1)||(ax==3&&PyArray_DIM(x,1)!=1))return fallback();
 auto n=PyArray_DIM(x,ax-1),w=ay==1?1:PyArray_DIM(y,1);
 if(n!=PyArray_DIM(y,0)||n<=0||w<=0||n>2147483647||w>2147483647)return fallback();
 // The original NumPy GEMV preserves row-major and column-major input
 // layout. F-only layouts are independently verified before deployment.
 bool fc=PyArray_IS_F_CONTIGUOUS(y)&&!PyArray_IS_C_CONTIGUOUS(y);
 if(!fc&&!PyArray_IS_C_CONTIGUOUS(y))return fallback();
 if(fc)return fallback(); // avoid unqualified alternative reduction ordering
 int nd=ax-(ay==1);npy_intp dims[3]{};
 for(int i=0;i<ax-1;i++)dims[i]=PyArray_DIM(x,i);
 if(ay==2)dims[ax-1]=w;
 Ref out(PyArray_SimpleNew(nd,dims,NPY_FLOAT));if(!out)return nullptr;
 const auto* xp=reinterpret_cast<const float*>(PyArray_DATA(x));const auto* yp=reinterpret_cast<const float*>(PyArray_DATA(y));
 auto* dst=reinterpret_cast<float*>(PyArray_DATA(reinterpret_cast<PyArrayObject*>(out.p)));
 // For scalar 1-D@1-D NumPy returns a scalar, not a zero-dimensional ndarray.
 if(nd==0)return fallback();
 npy_intp batch=ax==3?PyArray_DIM(x,0):1;
 for(npy_intp i=0;i<batch;i++)if(!product(xp+i*n,int(n),yp,int(w),dst+i*w))return error("direct product ABI");
 if(verify_generic){
  Ref check(PyNumber_MatrixMultiply(a,b));if(!check)return nullptr;
  const auto*p=data<float>(check.p,NPY_FLOAT,int(batch*w));if(!p||std::memcmp(p,dst,size_t(batch*w)*sizeof(float)))return error("direct product differs from NumPy");
 }
 ++generic_calls;Py_INCREF(out.p);return out.p;
}
PyObject* math_stats(PyObject*,PyObject*){return Py_BuildValue("{sK,sK,sK,sK}","blas_products",blas_calls,"ufunc_loops",ufunc_calls,"generic_products",generic_calls,"generic_fallback",generic_fallback);}
PyObject* packet19(PyObject*,PyObject* args){''')
one('{"configure",configure,METH_VARARGS,nullptr},{"v19",packet19', '{"configure",configure,METH_VARARGS,nullptr},{"bind_math",bind_math,METH_VARARGS,nullptr},{"matmul",product_array,METH_VARARGS,nullptr},{"math_stats",math_stats,METH_NOARGS,nullptr},{"v19",packet19')
one('PyModuleDef_HEAD_INIT,"_transport"','PyModuleDef_HEAD_INIT,"_wu45_math"')
one('PyInit__transport(){import_array();return PyModule_Create(&module);}','PyInit__wu45_math(){import_array();import_umath();return PyModule_Create(&module);}')
# Source stays in native_packets relative to the prior included route.
out=D/'wu45_math.generated.cpp';out.write_text(s)
subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off','-I'+sysconfig.get_paths()['include'],'-I'+numpy.get_include(),str(out),'-o',str(W/'_wu45_math.so')],check=True)
