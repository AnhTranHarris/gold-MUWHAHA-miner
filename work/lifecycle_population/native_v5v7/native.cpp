// Exact synchronous views of receiver-owned memory and final V5 packet packing.
// No retained pointer, time horizon, model, or learner state is owned here.
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#define NPY_NO_DEPRECATED_API NPY_1_7_API_VERSION
#include <numpy/arrayobject.h>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <algorithm>

namespace {
struct Ref {
    PyObject* obj;
    explicit Ref(PyObject* o=nullptr):obj(o) {}
    ~Ref(){Py_XDECREF(obj);}
    Ref(const Ref&)=delete;
    Ref& operator=(const Ref&)=delete;
};
PyObject* arr_fallback=nullptr;
PyObject* view_fallback=nullptr;
unsigned long long arr_count=0,view_count=0,arr_old=0,view_old=0,v5_count=0;
PyObject* error(const char* s){PyErr_SetString(PyExc_RuntimeError,s);return nullptr;}
PyObject* configure(PyObject*,PyObject* args){
    PyObject *a,*b;
    if(!PyArg_ParseTuple(args,"OO",&a,&b))return nullptr;
    if(!PyCallable_Check(a)||!PyCallable_Check(b))return error("view fallback");
    Py_INCREF(a);Py_INCREF(b);Py_XDECREF(arr_fallback);Py_XDECREF(view_fallback);
    arr_fallback=a;view_fallback=b;Py_RETURN_NONE;
}
int typecode(PyObject* s) {
    if(!PyUnicode_CheckExact(s)||PyUnicode_GetLength(s)!=2)return NPY_NOTYPE;
    const char* p=PyUnicode_AsUTF8(s);if(!p)return NPY_NOTYPE;
    if(!strcmp(p,"f4"))return NPY_FLOAT32;
    if(!strcmp(p,"f8"))return NPY_FLOAT64;
    if(!strcmp(p,"i1"))return NPY_INT8;
    if(!strcmp(p,"i2"))return NPY_INT16;
    if(!strcmp(p,"i4"))return NPY_INT32;
    if(!strcmp(p,"i8"))return NPY_INT64;
    if(!strcmp(p,"u1"))return NPY_UINT8;
    if(!strcmp(p,"u2"))return NPY_UINT16;
    if(!strcmp(p,"u4"))return NPY_UINT32;
    if(!strcmp(p,"u8"))return NPY_UINT64;
    return NPY_NOTYPE;
}
PyObject* buffer_view(PyObject* args,PyObject* old,unsigned long long& count,unsigned long long& fallback){
    if(PyTuple_GET_SIZE(args)!=3)return error("native view arity");
    auto* p=PyTuple_GET_ITEM(args,0);auto* d=PyTuple_GET_ITEM(args,1);auto* n=PyTuple_GET_ITEM(args,2);
    int typ=typecode(d);
    if(PyErr_Occurred())return nullptr;
    if(typ==NPY_NOTYPE||!PyLong_CheckExact(p)||!PyLong_CheckExact(n)) {
        ++fallback;return PyObject_CallObject(old,args);
    }
    Py_ssize_t len=PyLong_AsSsize_t(n);void* address=PyLong_AsVoidPtr(p);
    if(PyErr_Occurred())return nullptr;
    if(len<=0||!address){++fallback;return PyObject_CallObject(old,args);}
    npy_intp size=len;
    Ref descriptor((PyObject*)PyArray_DescrFromType(typ));if(!descriptor.obj)return nullptr;
    const auto item=PyDataType_ELSIZE((PyArray_Descr*)descriptor.obj);
    if(len>PY_SSIZE_T_MAX/item)return error("native view overflow");
    Ref mem(PyMemoryView_FromMemory(static_cast<char*>(address),len*item,PyBUF_WRITE));
    if(!mem.obj)return nullptr;
    // The original ctypes.from_address path also borrows native-owner memory.
    // A memoryview base mirrors its non-owning, non-resizable view contract.
    Ref array(PyArray_SimpleNewFromData(1,&size,typ,address));if(!array.obj)return nullptr;
    Py_INCREF(mem.obj);
    if(PyArray_SetBaseObject((PyArrayObject*)array.obj,mem.obj)<0)return nullptr;
    ++count;Py_INCREF(array.obj);return array.obj;
}
PyObject* arr(PyObject*,PyObject* args){return buffer_view(args,arr_fallback,arr_count,arr_old);}
PyObject* view(PyObject*,PyObject* args){return buffer_view(args,view_fallback,view_count,view_old);}
template<class T> const T* array(PyObject* o,int typ,npy_intp n){
    if(!PyArray_CheckExact(o))return nullptr;
    auto* a=(PyArrayObject*)o;
    if(PyArray_TYPE(a)!=typ||PyArray_SIZE(a)!=n||!PyArray_ISCARRAY_RO(a)||!PyArray_ISNOTSWAPPED(a))return nullptr;
    return (const T*)PyArray_DATA(a);
}
bool tup(PyObject* o,int n){return PyTuple_CheckExact(o)&&PyTuple_GET_SIZE(o)==n;}
PyObject* pack(PyObject*,PyObject* args){
    if(!tup(args,8))return error("V5 pack arity");
    auto get=[&](int i){return PyTuple_GET_ITEM(args,i);};
    const auto* x=array<float>(get(0),NPY_FLOAT32,342);
    const auto* raw=array<double>(get(1),NPY_FLOAT64,30);
    const auto* base=array<double>(get(2),NPY_FLOAT64,19);
    const auto* pr=array<double>(get(3),NPY_FLOAT64,19);
    const auto* g=array<int64_t>(get(4),NPY_INT64,1);
    auto* prob=get(5);auto* scores=get(6);
    const auto* th=array<double>(get(7),NPY_FLOAT64,48);
    if(!x||!raw||!base||!pr||!g||!th||!tup(prob,9)||!tup(scores,12))Py_RETURN_NONE;
    double pp[9],op[12];int64_t dirs[12];
    for(int i=0;i<9;i++){auto* p=array<double>(PyTuple_GET_ITEM(prob,i),NPY_FLOAT64,1);if(!p)Py_RETURN_NONE;pp[i]=p[0];}
    for(int i=0;i<12;i++){
        auto* p=PyTuple_GET_ITEM(scores,i);if(!tup(p,2))Py_RETURN_NONE;
        auto* d=array<int64_t>(PyTuple_GET_ITEM(p,0),NPY_INT64,1);
        auto* o=array<double>(PyTuple_GET_ITEM(p,1),NPY_FLOAT64,1);
        if(!d||!o)Py_RETURN_NONE;dirs[i]=d[0];op[i]=o[0];
    }
    npy_intp dim[]={1,492};Ref out(PyArray_SimpleNew(2,dim,NPY_FLOAT64));if(!out.obj)return nullptr;
    auto* dest=(double*)PyArray_DATA((PyArrayObject*)out.obj);int j=0;
    auto add=[&](const auto* a,int n){for(int i=0;i<n;i++)dest[j++]=double(a[i]);};
    add(x,342);add(raw,30);add(base,19);add(pr,19);add(g,1);add(pp,9);add(dirs,12);add(op,12);
    for(int i=0;i<12;i++)for(int k=0;k<4;k++)dest[j++]=double(op[i]>=th[i*4+k]);
    if(j!=492)return error("V5 output width");
    for(int i=0;i<j;i++)if(!std::isfinite(dest[i]))return error("V5 original finite contract");
    ++v5_count;Py_INCREF(out.obj);return out.obj;
}
PyObject* stats(PyObject*,PyObject*){
    return Py_BuildValue("{sK,sK,sK,sK,sK}","arr_native",arr_count,"view_native",view_count,"arr_fallback",arr_old,"view_fallback",view_old,"v5_pack",v5_count);
}
PyMethodDef methods[]={{"configure",configure,METH_VARARGS,nullptr},{"arr",arr,METH_VARARGS,nullptr},{"view",view,METH_VARARGS,nullptr},{"pack",pack,METH_VARARGS,nullptr},{"stats",stats,METH_NOARGS,nullptr},{nullptr,nullptr,0,nullptr}};
PyModuleDef module={PyModuleDef_HEAD_INIT,"_native",nullptr,-1,methods,nullptr,nullptr,nullptr,nullptr};
}
PyMODINIT_FUNC PyInit__native(){import_array();return PyModule_Create(&module);}
