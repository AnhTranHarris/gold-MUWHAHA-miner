#define PY_SSIZE_T_CLEAN
#include <Python.h>
#define NPY_NO_DEPRECATED_API NPY_1_7_API_VERSION
#include <numpy/arrayobject.h>
#include <cstring>
#include <cstdint>
#include <vector>
#include <memory>
#include <limits>

namespace {
PyObject* original_stack = nullptr;
bool parity = false;
uint64_t packed=0, mixed=0, fallback=0, checked=0, banks=0, heads=0;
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
    // Exact NumPy ndarrays only. One row, native byte order, numeric, C-contiguous.
    // All other cases, including array protocols, subclasses, multirow, scalar
    // inputs, objects and datetime, stay with the original NumPy interface.
    if (!PyTuple_CheckExact(seq) && !PyList_CheckExact(seq)) return old_stack(seq);
    const bool is_tuple=PyTuple_CheckExact(seq);
    Py_ssize_t n=is_tuple?PyTuple_GET_SIZE(seq):PyList_GET_SIZE(seq);
    if(n<1 || n>128) return old_stack(seq);
    PyArrayObject* a[128]; npy_intp widths[128]; npy_intp total=0;
    bool homogeneous=true;
    int type=-1;
    for(Py_ssize_t k=0;k<n;k++) {
        PyObject* obj=is_tuple?PyTuple_GET_ITEM(seq,k):PyList_GET_ITEM(seq,k);
        if(!PyArray_CheckExact(obj)) return old_stack(seq);
        a[k]=reinterpret_cast<PyArrayObject*>(obj);
        int nd=PyArray_NDIM(a[k]), typ=PyArray_TYPE(a[k]);
        if ((nd!=1 && nd!=2) || PyArray_DIM(a[k],0)!=1 ||
            !PyArray_ISCARRAY_RO(a[k]) || !PyArray_ISNOTSWAPPED(a[k]) ||
            !eligible(typ)) return old_stack(seq);
        widths[k]=nd==1?1:PyArray_DIM(a[k],1);
        if (widths[k] > std::numeric_limits<npy_intp>::max()-total) return old_stack(seq);
        total+=widths[k];
        if(k==0) type=typ; else homogeneous&=type==typ;
    }
    // The result type is resolved by NumPy itself; casts use NumPy, not an
    // approximation of promotion or arithmetic. Same-dtype path is pure copy.
    PyArray_Descr* descr=homogeneous?PyArray_DescrFromType(type):PyArray_ResultType(n,a,0,nullptr);
    if(!descr) return nullptr;
    if(!eligible(descr->type_num)) {Py_DECREF(descr); return old_stack(seq);}
    const int out_type=descr->type_num; npy_intp dims[2]={1,total};
    auto* out=reinterpret_cast<PyArrayObject*>(PyArray_NewFromDescr(&PyArray_Type,descr,2,dims,nullptr,nullptr,0,nullptr));
    if(!out) return nullptr;
    char* dst=PyArray_BYTES(out); npy_intp item=PyArray_ITEMSIZE(out);
    for(Py_ssize_t k=0;k<n;k++) {
        PyArrayObject* src=a[k];
        if(PyArray_TYPE(src)!=out_type) {
            src=reinterpret_cast<PyArrayObject*>(PyArray_Cast(src,out_type));
            if(!src) {Py_DECREF(out); return nullptr;}
        }
        std::memcpy(dst,PyArray_BYTES(src),widths[k]*item);
        dst+=widths[k]*item;
        if(src!=a[k]) Py_DECREF(src);
    }
    ++packed; if(!homogeneous)++mixed;
    if(parity) {
        PyObject* ref=PyObject_CallOneArg(original_stack,seq);
        if(!ref) {Py_DECREF(out);return nullptr;}
        bool equal=PyArray_CheckExact(ref);
        if(equal) {
            auto* r=reinterpret_cast<PyArrayObject*>(ref);
            equal=PyArray_NDIM(r)==2 && PyArray_DIM(r,0)==1 &&
                PyArray_DIM(r,1)==total && PyArray_TYPE(r)==out_type &&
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
    return Py_BuildValue("{sK,sK,sK,sK,sK,sK}","packed",packed,"mixed",mixed,"fallback",fallback,"checked",checked,"banks",banks,"heads",heads);
}
PyMethodDef methods[]={{"configure_stack",set_stack,METH_VARARGS,nullptr},{"column_stack",reinterpret_cast<PyCFunction>(stack_call),METH_FASTCALL|METH_KEYWORDS,nullptr},
    {"make_bank",make_bank,METH_VARARGS,nullptr},{"predict",predict,METH_VARARGS,nullptr},{"stats",stats,METH_NOARGS,nullptr},{nullptr,nullptr,0,nullptr}};
PyModuleDef module={PyModuleDef_HEAD_INIT,"_dispatch",nullptr,-1,methods,nullptr,nullptr,nullptr,nullptr};
}
PyMODINIT_FUNC PyInit__dispatch(){import_array();return PyModule_Create(&module);}
