#define PY_SSIZE_T_CLEAN
#include <Python.h>
#define NPY_NO_DEPRECATED_API NPY_1_7_API_VERSION
#include <numpy/arrayobject.h>
#include <cstring>
#include <cstdint>
#include <cmath>
#include <utility>
#include <initializer_list>
namespace {
PyObject* tanh_fn=nullptr;
using A=PyArrayObject;
A* array2(int rows,int cols){npy_intp dims[]={rows,cols};return reinterpret_cast<A*>(PyArray_SimpleNew(2,dims,NPY_FLOAT));}
float* data(A* a){return static_cast<float*>(PyArray_DATA(a));}
bool input(PyObject* o,int n){return PyArray_CheckExact(o)&&PyArray_TYPE(reinterpret_cast<A*>(o))==NPY_FLOAT&&PyArray_SIZE(reinterpret_cast<A*>(o))==n&&PyArray_ISCARRAY_RO(reinterpret_cast<A*>(o))&&PyArray_ISNOTSWAPPED(reinterpret_cast<A*>(o));}
A* act(A* x){return reinterpret_cast<A*>(PyObject_CallOneArg(tanh_fn,reinterpret_cast<PyObject*>(x)));}
struct Ref{A* a;explicit Ref(A* p):a(p){}~Ref(){Py_XDECREF(a);}Ref(const Ref&)=delete;Ref& operator=(const Ref&)=delete;};
bool eligible(A* a,int n){return a&&input(reinterpret_cast<PyObject*>(a),n);}
PyObject* configure(PyObject*,PyObject* fn){if(!PyCallable_Check(fn)){PyErr_SetString(PyExc_TypeError,"expected tanh");return nullptr;}Py_INCREF(fn);Py_XDECREF(tanh_fn);tanh_fn=fn;Py_RETURN_NONE;}
PyObject* pair(A* a,A* b){if(!a||!b){Py_XDECREF(a);Py_XDECREF(b);return nullptr;}auto* out=PyTuple_New(2);if(!out){Py_DECREF(a);Py_DECREF(b);return nullptr;}PyTuple_SET_ITEM(out,0,reinterpret_cast<PyObject*>(a));PyTuple_SET_ITEM(out,1,reinterpret_cast<PyObject*>(b));return out;}
// Exact original feature formulas, packed directly into independent fresh output rows.
// NumPy still executes each nonlinear tanh; no C++ libm replacement or reassociation.
PyObject* v12(PyObject*,PyObject* args){
 PyObject *dc,*x;int group;
 if(!PyArg_ParseTuple(args,"OOi",&dc,&x,&group))return nullptr;
 if(!input(dc,160)||!input(x,60)||group<0||group>3)Py_RETURN_NONE;
 const float* d=data(reinterpret_cast<A*>(dc));const float* p=data(reinterpret_cast<A*>(x));
 A* out[2]={nullptr,nullptr};
 for(int s=0;s<2;s++){
  const float* v=d+80*s;float w[60];std::memcpy(w,p,sizeof(w));
  if(s){for(int h=0;h<4;h++){int j=h*12;std::swap(w[j],w[j+1]);float a=w[j+3];w[j+3]=-w[j+4];w[j+4]=-a;std::swap(w[j+8],w[j+9]);w[j+2]=-w[j+2];w[j+10]=-w[j+10];}for(int j:{51,53,54,58,59})w[j]=-w[j];std::swap(w[53],w[54]);}
  Ref va(array2(1,80)),wa(array2(1,60));if(!va.a||!wa.a){Py_XDECREF(out[0]);return nullptr;}
  for(int j=0;j<80;j++)data(va.a)[j]=2*v[j];for(int j=0;j<60;j++)data(wa.a)[j]=2*w[j];
  Ref u(act(va.a)),z(act(wa.a));if(!eligible(u.a,80)||!eligible(z.a,60)){Py_XDECREF(out[0]);if(!PyErr_Occurred())PyErr_SetString(PyExc_RuntimeError,"V12 tanh ABI");return nullptr;}
  out[s]=array2(1,161);if(!out[s]){Py_XDECREF(out[0]);return nullptr;}float* q=data(out[s]);q[0]=1;std::memcpy(q+1,data(u.a),80*4);std::memcpy(q+81,data(z.a),60*4);
  for(int j=0;j<4;j++){q[141+j]=j==group?1.0f:0.0f;float a=v[7*j],b=v[28+7*j];q[145+j]=a*b;q[149+j]=s?v[28+7*j+2]*a:v[7*j+2]*b;q[153+j]=s?(v[7*j+4]-v[28+7*j+4])*b:(v[28+7*j+4]-v[7*j+4])*a;q[157+j]=s?w[12*j+1]*w[12*j+3]:w[12*j]*w[12*j+2];}
 }
 return pair(out[0],out[1]);
}
PyObject* states(PyObject*,PyObject* x){
 if(!input(x,239))Py_RETURN_NONE;
 // Source statefeat: one state indicator and three independent family blocks.
 const float* b=data(reinterpret_cast<A*>(x)); A* out=array2(7,318);if(!out)return nullptr;float* q=data(out);
 const int ix[]={1,2,5,6,8,9,10,12,15,17,22,23,26,27,30,38,40,45,54,72,89,104,121,138};
 for(int st=0;st<7;st++){float* f=q+318*st;std::memcpy(f,b,239*4);for(int j=0;j<7;j++)f[239+j]=st==j?1.0f:0.0f;int nf=st==6?2:st/3;for(int k=0;k<3;k++)for(int j=0;j<24;j++)f[246+24*k+j]=(k==nf?1.0f:0.0f)*b[ix[j]];}
 return reinterpret_cast<PyObject*>(out);
}
// Dispatch each original, separately owned stateful route, in its original order.
// Only synchronous stack inputs are borrowed; no stream handle or market row retained.
using Route13=int(*)(void*,int64_t,int64_t,int,int,int,const float*,const float*,const float*,const double*,int);
bool typed(PyObject* o,int n,int type){return PyArray_CheckExact(o)&&PyArray_TYPE(reinterpret_cast<A*>(o))==type&&PyArray_SIZE(reinterpret_cast<A*>(o))==n&&PyArray_ISCARRAY_RO(reinterpret_cast<A*>(o))&&PyArray_ISNOTSWAPPED(reinterpret_cast<A*>(o));}
PyObject* routes13(PyObject*,PyObject* args){
 unsigned long long addr;long long dt,t;int f,pop,mask;PyObject *handles,*x,*p,*th0,*th1,*ft0,*ft1;
 if(!PyArg_ParseTuple(args,"KOLLiiiOOOOOO",&addr,&handles,&dt,&t,&f,&pop,&mask,&x,&p,&th0,&th1,&ft0,&ft1))return nullptr;
 if(!addr||!PyList_CheckExact(handles)||PyList_GET_SIZE(handles)!=22||!input(x,40)||!typed(p,2,NPY_INT32)||!typed(th0,16,NPY_DOUBLE)||!typed(th1,16,NPY_DOUBLE)||!typed(ft0,18,NPY_DOUBLE)||!typed(ft1,18,NPY_DOUBLE))Py_RETURN_NONE;
 void* h[22];for(int k=0;k<22;k++){h[k]=PyLong_AsVoidPtr(PyList_GET_ITEM(handles,k));if(!h[k]||PyErr_Occurred()){if(!PyErr_Occurred())PyErr_SetString(PyExc_ValueError,"null V13 state");return nullptr;}}
 auto run=reinterpret_cast<Route13>(addr);const float* z=data(reinterpret_cast<A*>(x));const int* parent=static_cast<const int*>(PyArray_DATA(reinterpret_cast<A*>(p)));
 const double* th[]={static_cast<const double*>(PyArray_DATA(reinterpret_cast<A*>(th0))),static_cast<const double*>(PyArray_DATA(reinterpret_cast<A*>(th1)))};
 const double* ft[]={static_cast<const double*>(PyArray_DATA(reinterpret_cast<A*>(ft0))),static_cast<const double*>(PyArray_DATA(reinterpret_cast<A*>(ft1)))};
 npy_intp dims[]={22};auto* out=reinterpret_cast<A*>(PyArray_SimpleNew(1,dims,NPY_INT32));if(!out)return nullptr;int* result=static_cast<int*>(PyArray_DATA(out));
 const int col[]={0,0,1,2,3,2,2,2},allow[]={1,2,3,3,3,3,3,3};const double zero[2]={0,0};
 int form[2];for(int s=0;s<2;s++){unsigned b=(uint32_t(mask)>>(3*s))&7;form[s]=b&1?0:b&2?1:b&4?2:3;}
 int ma=pop==2?mask:0;
 for(int mode=0;mode<2;mode++){
  const float* a=z+20*mode;float w[]={a[4],a[12]},c[]={a[5],a[13]};
  for(int k=0;k<11;k++){
   float sc[2];int i=mode*11+k;
   if(k<8){sc[0]=a[col[k]];sc[1]=a[8+col[k]];result[i]=run(h[i],dt,t,f,parent[mode],ma,sc,w,c,th[mode]+2*k,allow[k]);}
   else{int j=k-8;for(int side=0;side<2;side++){float b=a[16+side*2+(j!=0)];if(form[side]<3)b=static_cast<float>(double(b)-ft[mode][j*6+side*3+form[side]]);sc[side]=std::isnan(b)?0.0f:std::isinf(b)?(b<0?-1e10f:1e10f):b;}result[i]=run(h[i],dt,t,f,parent[mode],ma,sc,sc,sc,zero,3);}
   if(result[i]<-1){Py_DECREF(out);PyErr_SetString(PyExc_RuntimeError,"V13 original route failed; no fallback after mutation");return nullptr;}
  }
 }
 return reinterpret_cast<PyObject*>(out);
}
PyMethodDef methods[]={{"configure",configure,METH_O,nullptr},{"v12",v12,METH_VARARGS,nullptr},{"states",states,METH_O,nullptr},{"routes13",routes13,METH_VARARGS,nullptr},{nullptr,nullptr,0,nullptr}};
PyModuleDef mod={PyModuleDef_HEAD_INIT,"_feature_packet",nullptr,-1,methods,nullptr,nullptr,nullptr,nullptr};
}
PyMODINIT_FUNC PyInit__feature_packet(){import_array();return PyModule_Create(&mod);}
