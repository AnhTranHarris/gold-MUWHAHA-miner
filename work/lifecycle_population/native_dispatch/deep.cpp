#define PY_SSIZE_T_CLEAN
#include <Python.h>
#define NPY_NO_DEPRECATED_API NPY_1_7_API_VERSION
#include <numpy/arrayobject.h>
#include <cstring>
#include <cstdint>
#include <vector>
#include <memory>
#include <limits>
#include <cmath>

namespace {
PyObject* original_stack = nullptr;
PyObject* original_clip = nullptr;
bool parity = false;
uint64_t packed=0, mixed=0, fallback=0, checked=0, banks=0, heads=0, multi=0, strided=0, clip_calls=0, clip_checked=0, clip_fallback=0;
PyObject* old_stack(PyObject* seq) {
    ++fallback;
    if (!original_stack) { PyErr_SetString(PyExc_RuntimeError,"stack not configured"); return nullptr; }
    return PyObject_CallOneArg(original_stack,seq);
}
bool eligible(int t) {
    return t==NPY_BOOL || t==NPY_BYTE || t==NPY_UBYTE || t==NPY_SHORT ||
        t==NPY_USHORT || t==NPY_INT || t==NPY_UINT || t==NPY_LONG ||
        t==NPY_ULONG || t==NPY_LONGLONG || t==NPY_ULONGLONG ||
        t==NPY_FLOAT || t==NPY_DOUBLE;
}
PyObject* set_stack(PyObject*, PyObject* args) {
    PyObject* fn; int verify;
    if (!PyArg_ParseTuple(args,"Op",&fn,&verify) || !PyCallable_Check(fn)) {
        if (!PyErr_Occurred()) PyErr_SetString(PyExc_TypeError,"expected original stack");
        return nullptr;
    }
    Py_XINCREF(fn); Py_XDECREF(original_stack); original_stack=fn; parity=verify;
    Py_RETURN_NONE;
}
PyObject* stack(PyObject*, PyObject* seq) {
    // Exact numeric ndarray inputs with small row counts. Preserve NumPy dtype
    // promotion and use its caster when necessary. Strided single-row inputs
    // are copied in their logical order. Multirow inputs must be C contiguous
    // and at least one must have multiple columns, giving a C-order result.
    if (!PyTuple_CheckExact(seq) && !PyList_CheckExact(seq)) return old_stack(seq);
    const bool is_tuple=PyTuple_CheckExact(seq);
    Py_ssize_t n=is_tuple?PyTuple_GET_SIZE(seq):PyList_GET_SIZE(seq);
    if(n<1 || n>128) return old_stack(seq);
    PyArrayObject* a[128]; npy_intp widths[128]; npy_intp total=0, rows=-1;
    bool homogeneous=true, any_strided=false, wide=false;
    int type=-1;
    for(Py_ssize_t k=0;k<n;k++) {
        PyObject* obj=is_tuple?PyTuple_GET_ITEM(seq,k):PyList_GET_ITEM(seq,k);
        if(!PyArray_CheckExact(obj)) return old_stack(seq);
        a[k]=reinterpret_cast<PyArrayObject*>(obj);
        int nd=PyArray_NDIM(a[k]), typ=PyArray_TYPE(a[k]);
        if ((nd!=1 && nd!=2) || !PyArray_ISALIGNED(a[k]) ||
            !PyArray_ISNOTSWAPPED(a[k]) || !eligible(typ)) return old_stack(seq);
        npy_intp r=PyArray_DIM(a[k],0);
        if(k==0) rows=r;
        if(r!=rows || rows<1 || rows>32 || (rows>1&&!PyArray_IS_C_CONTIGUOUS(a[k]))) return old_stack(seq);
        any_strided|=!PyArray_IS_C_CONTIGUOUS(a[k]);
        widths[k]=nd==1?1:PyArray_DIM(a[k],1);
        wide|=widths[k]>1;
        if (widths[k] > std::numeric_limits<npy_intp>::max()-total) return old_stack(seq);
        total+=widths[k];
        if(k==0) type=typ; else homogeneous&=type==typ;
    }
    if(rows>1 && (!wide || total>16384)) return old_stack(seq);
    // The result type is resolved by NumPy itself; casts use NumPy, not an
    // approximation of promotion or arithmetic. Same-dtype path is pure copy.
    PyArray_Descr* descr=homogeneous?PyArray_DescrFromType(type):PyArray_ResultType(n,a,0,nullptr);
    if(!descr) return nullptr;
    if(!eligible(descr->type_num)) {Py_DECREF(descr); return old_stack(seq);}
    const int out_type=descr->type_num; npy_intp dims[2]={rows,total};
    auto* out=reinterpret_cast<PyArrayObject*>(PyArray_NewFromDescr(&PyArray_Type,descr,2,dims,nullptr,nullptr,0,nullptr));
    if(!out) return nullptr;
    char* dst=PyArray_BYTES(out); npy_intp item=PyArray_ITEMSIZE(out), offset=0;
    for(Py_ssize_t k=0;k<n;k++) {
        PyArrayObject* src=a[k];
        if(PyArray_TYPE(src)!=out_type) {
            src=reinterpret_cast<PyArrayObject*>(PyArray_Cast(src,out_type));
            if(!src) {Py_DECREF(out); return nullptr;}
        }
        for(npy_intp r=0;r<rows;r++) {
            char* d=dst+(r*total+offset)*item;
            const char* v=PyArray_BYTES(src)+r*PyArray_STRIDE(src,0);
            if(PyArray_NDIM(src)==1 || PyArray_STRIDE(src,1)==item)
                std::memcpy(d,v,widths[k]*item);
            else for(npy_intp c=0;c<widths[k];c++)std::memcpy(d+c*item,v+c*PyArray_STRIDE(src,1),item);
        }
        offset+=widths[k];
        if(src!=a[k]) Py_DECREF(src);
    }
    ++packed; if(!homogeneous)++mixed;if(rows>1)++multi;if(any_strided)++strided;
    if(parity) {
        PyObject* ref=PyObject_CallOneArg(original_stack,seq);
        if(!ref) {Py_DECREF(out);return nullptr;}
        bool equal=PyArray_CheckExact(ref);
        if(equal) {
            auto* r=reinterpret_cast<PyArrayObject*>(ref);
            equal=PyArray_NDIM(r)==2 && PyArray_DIM(r,0)==rows &&
                PyArray_DIM(r,1)==total && PyArray_TYPE(r)==out_type && PyArray_IS_C_CONTIGUOUS(r) &&
                std::memcmp(PyArray_BYTES(r),PyArray_BYTES(out),PyArray_NBYTES(out))==0;
        }
        Py_DECREF(ref);
        if(!equal) {Py_DECREF(out);PyErr_SetString(PyExc_AssertionError,"native column_stack parity");return nullptr;}
        ++checked;
    }
    return reinterpret_cast<PyObject*>(out);
}
// Retain original callable semantics for keywords/unusual arity.
PyObject* stack_call(PyObject*,PyObject* const* args,Py_ssize_t nargs,PyObject* kwargs){
    if(nargs==1 && (!kwargs || PyTuple_GET_SIZE(kwargs)==0)) return stack(nullptr,args[0]);
    if(nargs==0 && kwargs && PyTuple_GET_SIZE(kwargs)==1 &&
       PyUnicode_CompareWithASCIIString(PyTuple_GET_ITEM(kwargs,0),"tup")==0)
        return stack(nullptr,args[0]);
    ++fallback;return PyObject_Vectorcall(original_stack,args,nargs,kwargs);
}
PyObject* config_clip(PyObject*,PyObject* fn){
    if(!PyCallable_Check(fn)){PyErr_SetString(PyExc_TypeError,"clip original callable");return nullptr;}
    Py_INCREF(fn);Py_XDECREF(original_clip);original_clip=fn;Py_RETURN_NONE;
}
template<class T> bool clip_into(T* dst,const T* x,npy_intp n,T lo,T hi){
    for(npy_intp i=0;i<n;i++){
        T z=x[i];if(!std::isfinite(z))return false;
        dst[i]=z<lo?lo:z>hi?hi:z;
    }
    return true;
}
bool scalar_bound(PyObject* x,double& v){
    if(PyFloat_CheckExact(x))v=PyFloat_AS_DOUBLE(x);
    else if(PyLong_CheckExact(x)){
        v=PyLong_AsDouble(x);
        if(PyErr_Occurred()){PyErr_Clear();return false;}
        if(std::abs(v)>9007199254740992.0)return false;
    } else return false;
    return std::isfinite(v);
}
PyObject* clip_call(PyObject*,PyObject* const* args,Py_ssize_t nargs,PyObject* kw){
    auto ref=[&](){++clip_fallback;return PyObject_Vectorcall(original_clip,args,nargs,kw);};
    if(nargs!=3 || (kw&&PyTuple_GET_SIZE(kw)) || !PyArray_CheckExact(args[0]))return ref();
    auto* a=reinterpret_cast<PyArrayObject*>(args[0]);int typ=PyArray_TYPE(a);npy_intp n=PyArray_SIZE(a);
    if((typ!=NPY_FLOAT&&typ!=NPY_DOUBLE)||!PyArray_ISCARRAY_RO(a)||!PyArray_ISNOTSWAPPED(a)||n>4096||PyArray_NDIM(a)<1)return ref();
    double lo,hi;
    if(!scalar_bound(args[1],lo)||!scalar_bound(args[2],hi)||lo>hi)return ref();
    if(typ==NPY_FLOAT && (std::abs(lo)>std::numeric_limits<float>::max()||std::abs(hi)>std::numeric_limits<float>::max()||(lo!=0&&std::abs(lo)<std::numeric_limits<float>::min())||(hi!=0&&std::abs(hi)<std::numeric_limits<float>::min())))return ref();
    auto* out=reinterpret_cast<PyArrayObject*>(PyArray_SimpleNew(PyArray_NDIM(a),PyArray_DIMS(a),typ));
    if(!out)return nullptr;
    bool ok=typ==NPY_FLOAT?clip_into(static_cast<float*>(PyArray_DATA(out)),static_cast<const float*>(PyArray_DATA(a)),n,float(lo),float(hi)):
        clip_into(static_cast<double*>(PyArray_DATA(out)),static_cast<const double*>(PyArray_DATA(a)),n,lo,hi);
    if(!ok){Py_DECREF(out);return ref();}++clip_calls;
    if(parity){
        PyObject* r=PyObject_Vectorcall(original_clip,args,nargs,kw);
        if(!r){Py_DECREF(out);return nullptr;}
        bool equal=PyArray_CheckExact(r);
        if(equal){auto* v=reinterpret_cast<PyArrayObject*>(r);
            equal=PyArray_TYPE(v)==typ&&PyArray_NDIM(v)==PyArray_NDIM(a)&&PyArray_NBYTES(v)==PyArray_NBYTES(out)&&
                !std::memcmp(PyArray_BYTES(v),PyArray_BYTES(out),PyArray_NBYTES(out));}
        Py_DECREF(r);
        if(!equal){Py_DECREF(out);PyErr_SetString(PyExc_AssertionError,"native clip parity");return nullptr;}++clip_checked;
    }
    return reinterpret_cast<PyObject*>(out);
}
// Hold official LightGBM FastConfig pointers in a native capsule. The Python
// owner keeps frozen Booster references alive. No feature or prediction memo.
using Init=int(*)(void*,int,int,int,int,int,const char*,void**);
using Run=int(*)(void*,const void*,int64_t*,double*);
using Free=int(*)(void*);
struct Bank {
    Run run=nullptr; Free release=nullptr;
    int width=0, type=0; std::vector<void*> configs;
    ~Bank(){ if(release)for(void* p:configs)if(p)release(p); }
};
void destroy(PyObject* cap) {
    auto* p=static_cast<Bank*>(PyCapsule_GetPointer(cap,"tl.frozen.bank"));
    if(p) delete p; else PyErr_Clear();
}
PyObject* make_bank(PyObject*,PyObject* args){
    unsigned long long init_addr,run_addr,free_addr;int width,dtype;
    PyObject* identities;
    if(!PyArg_ParseTuple(args,"KKKiiO",&init_addr,&run_addr,&free_addr,&width,&dtype,&identities))return nullptr;
    if(!PyTuple_CheckExact(identities)||PyTuple_GET_SIZE(identities)<1||width<1||(dtype!=NPY_FLOAT&&dtype!=NPY_DOUBLE)){
        PyErr_SetString(PyExc_ValueError,"invalid native bank domain");return nullptr;}
    auto b=std::make_unique<Bank>(); b->run=reinterpret_cast<Run>(run_addr);
    b->release=reinterpret_cast<Free>(free_addr);b->width=width;b->type=dtype;
    Init init=reinterpret_cast<Init>(init_addr);
    if(!init||!b->run||!b->release){PyErr_SetString(PyExc_ValueError,"null native API");return nullptr;}
    for(Py_ssize_t k=0;k<PyTuple_GET_SIZE(identities);k++){
        auto* row=PyTuple_GET_ITEM(identities,k);unsigned long long handle;int iterations;
        if(!PyArg_ParseTuple(row,"Ki",&handle,&iterations))return nullptr;
        void* config=nullptr;
        int ret=init(reinterpret_cast<void*>(handle),0,0,iterations,dtype==NPY_FLOAT?0:1,width,"num_threads=1",&config);
        if(ret!=0||!config){if(config)b->release(config);PyErr_SetString(PyExc_RuntimeError,"LightGBM FastConfig init");return nullptr;}
        b->configs.push_back(config);
    }
    PyObject* cap=PyCapsule_New(b.get(),"tl.frozen.bank",destroy);if(cap)b.release();return cap;
}
PyObject* predict(PyObject*,PyObject* args){
    PyObject* cap;PyObject* input;
    if(!PyArg_ParseTuple(args,"OO",&cap,&input))return nullptr;
    auto* b=static_cast<Bank*>(PyCapsule_GetPointer(cap,"tl.frozen.bank"));if(!b)return nullptr;
    if(!PyArray_CheckExact(input)){PyErr_SetString(PyExc_TypeError,"native bank array input");return nullptr;}
    auto* x=reinterpret_cast<PyArrayObject*>(input);
    if(PyArray_NDIM(x)!=2||PyArray_DIM(x,0)!=1||PyArray_DIM(x,1)!=b->width||
       PyArray_TYPE(x)!=b->type||!PyArray_ISCARRAY_RO(x)||!PyArray_ISNOTSWAPPED(x)){
        PyErr_SetString(PyExc_ValueError,"native bank shape/dtype");return nullptr;}
    npy_intp dims[2]={1,static_cast<npy_intp>(b->configs.size())};
    auto* out=reinterpret_cast<PyArrayObject*>(PyArray_SimpleNew(2,dims,NPY_DOUBLE));if(!out)return nullptr;
    auto* output=reinterpret_cast<double*>(PyArray_DATA(out));
    for(size_t i=0;i<b->configs.size();i++){
        int64_t n=0;
        if(b->run(b->configs[i],PyArray_DATA(x),&n,output+i)!=0||n!=1){
            Py_DECREF(out);PyErr_SetString(PyExc_RuntimeError,"LightGBM native bank output");return nullptr;}
    }
    ++banks;heads+=b->configs.size();return reinterpret_cast<PyObject*>(out);
}
PyObject* stats(PyObject*,PyObject*){
    return Py_BuildValue("{sK,sK,sK,sK,sK,sK,sK,sK,sK,sK,sK}","packed",packed,"mixed",mixed,"fallback",fallback,"checked",checked,"banks",banks,"heads",heads,"multirow",multi,"strided",strided,"clip_calls",clip_calls,"clip_checked",clip_checked,"clip_fallback",clip_fallback);
}
PyMethodDef methods[]={{"configure_stack",set_stack,METH_VARARGS,nullptr},{"column_stack",reinterpret_cast<PyCFunction>(stack_call),METH_FASTCALL|METH_KEYWORDS,nullptr},
    {"configure_clip",config_clip,METH_O,nullptr},{"clip",reinterpret_cast<PyCFunction>(clip_call),METH_FASTCALL|METH_KEYWORDS,nullptr},{"make_bank",make_bank,METH_VARARGS,nullptr},{"predict",predict,METH_VARARGS,nullptr},{"stats",stats,METH_NOARGS,nullptr},{nullptr,nullptr,0,nullptr}};
PyModuleDef module={PyModuleDef_HEAD_INIT,"_deep",nullptr,-1,methods,nullptr,nullptr,nullptr,nullptr};
}
PyMODINIT_FUNC PyInit__deep(){import_array();return PyModule_Create(&module);}
