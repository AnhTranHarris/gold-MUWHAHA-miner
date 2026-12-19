// WU19: exact synchronous native frontier marshaling; no model or policy math.
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#define NPY_NO_DEPRECATED_API NPY_1_7_API_VERSION
#include <numpy/arrayobject.h>
#include <cstdint>
#include <cstddef>
#include <array>
#include <limits>

namespace {
struct Call { int64_t i[9]; const void* in[5]; void* out[3]; };
static_assert(sizeof(void*)==8 && sizeof(Call)==136 && offsetof(Call,in)==72 && offsetof(Call,out)==112);
struct Field { int n,type,alignment; };
constexpr Field P{2,NPY_INT32,4};
constexpr Field X{72,NPY_FLOAT,4},R{84,NPY_FLOAT,4},PX{104,NPY_FLOAT,4};
constexpr Field D{60,NPY_FLOAT,4},M{96,NPY_FLOAT,4};
struct Layout { int ni,na; Field inputs[5]; Field outputs[3]; };
constexpr Layout layout[3]={
 {9,2,{P,X},{ {854,NPY_DOUBLE,8},{48,NPY_INT32,4},{48,NPY_FLOAT,4}}},
 {9,4,{P,X,R,PX},{ {696,NPY_DOUBLE,8},{40,NPY_INT32,4},{40,NPY_FLOAT,4}}},
 {6,5,{P,P,D,R,M},{ {593,NPY_DOUBLE,8},{38,NPY_INT32,4},{38,NPY_FLOAT,4}}}
};
enum Stat {PACKETS,ROWS,SCALARS,IN_VIEWS,OUT_VIEWS,IN_BYTES,OUT_BYTES,COUNT};
uint64_t counters[3][COUNT]{};
PyObject* array(const void* p,Field f,bool input) {
    if(!p || reinterpret_cast<uintptr_t>(p)%f.alignment) {
        PyErr_SetString(PyExc_ValueError,"dependency packet null/unaligned receiver field");return nullptr;
    }
    npy_intp dims[]={f.n};
    auto* obj=PyArray_SimpleNewFromData(1,dims,f.type,const_cast<void*>(p));
    if(obj&&input)PyArray_CLEARFLAGS(reinterpret_cast<PyArrayObject*>(obj),NPY_ARRAY_WRITEABLE);
    return obj;
}
struct Args {PyObject* v[17]{};int n=0;~Args(){for(int i=0;i<n;++i)Py_XDECREF(v[i]);}bool add(PyObject* x){if(!x)return false;v[n++]=x;return true;}};
PyObject* dispatch(PyObject*,PyObject* args) {
    int stage,n;PyObject *addr,*fn;
    if(!PyArg_ParseTuple(args,"iOiO",&stage,&addr,&n,&fn))return nullptr;
    if(stage<19||stage>21||n<1||!PyCallable_Check(fn)){
        PyErr_SetString(PyExc_ValueError,"invalid dependency group ABI");return nullptr;
    }
    const auto* p=static_cast<const Call*>(PyLong_AsVoidPtr(addr));
    if(PyErr_Occurred())return nullptr;
    if(!p || reinterpret_cast<uintptr_t>(p)%alignof(Call)){
        PyErr_SetString(PyExc_ValueError,"invalid dependency group address");return nullptr;
    }
    const auto& l=layout[stage-19];auto& c=counters[stage-19];
    // Keep the original row order. No pointers or state are cached across
    // rows/packets. Independent owner is called precisely once per record.
    for(int k=0;k<n;++k){
        const auto& r=p[k];Args a;
        for(int j=0;j<l.ni;++j)if(!a.add(PyLong_FromLongLong(r.i[j])))return nullptr;
        for(int j=0;j<l.na;++j)if(!a.add(array(r.in[j],l.inputs[j],true)))return nullptr;
        for(int j=0;j<3;++j)if(!a.add(array(r.out[j],l.outputs[j],false)))return nullptr;
        PyObject* ret=PyObject_Vectorcall(fn,a.v,static_cast<size_t>(a.n),nullptr);
        if(!ret)return nullptr;
        int ok=PyObject_IsTrue(ret);Py_DECREF(ret);
        if(ok<0)return nullptr;
        if(!ok)Py_RETURN_FALSE;
        // Count only successfully consumed, original callback rows.
        ++c[ROWS];c[SCALARS]+=l.ni;c[IN_VIEWS]+=l.na;c[OUT_VIEWS]+=3;
        for(int j=0;j<l.na;++j)c[IN_BYTES]+=uint64_t(l.inputs[j].n)*l.inputs[j].alignment;
        for(int j=0;j<3;++j)c[OUT_BYTES]+=uint64_t(l.outputs[j].n)*l.outputs[j].alignment;
    }
    ++c[PACKETS];Py_RETURN_TRUE;
}
PyObject* stats(PyObject*,PyObject*) {
    PyObject* ans=PyDict_New();if(!ans)return nullptr;
    for(int s=0;s<3;++s){
        const auto& c=counters[s];PyObject* d=Py_BuildValue("{s:K,s:K,s:K,s:K,s:K,s:K,s:K}",
            "packets",(unsigned long long)c[PACKETS],"rows",(unsigned long long)c[ROWS],
            "scalar_fields",(unsigned long long)c[SCALARS],"input_views",(unsigned long long)c[IN_VIEWS],
            "output_views",(unsigned long long)c[OUT_VIEWS],"borrowed_input_bytes",(unsigned long long)c[IN_BYTES],
            "borrowed_output_bytes",(unsigned long long)c[OUT_BYTES]);
        PyObject* key=PyLong_FromLong(19+s);
        if(!d||!key||PyDict_SetItem(ans,key,d)<0){Py_XDECREF(d);Py_XDECREF(key);Py_DECREF(ans);return nullptr;}
        Py_DECREF(d);Py_DECREF(key);
    }
    return ans;
}
PyObject* abi(PyObject*,PyObject*){return PyLong_FromSize_t(sizeof(Call));}
PyMethodDef methods[]={{"dispatch",dispatch,METH_VARARGS,nullptr},{"stats",stats,METH_NOARGS,nullptr},{"abi",abi,METH_NOARGS,nullptr},{nullptr,nullptr,0,nullptr}};
PyModuleDef mod={PyModuleDef_HEAD_INIT,"_dependency_packet",nullptr,-1,methods};
}
PyMODINIT_FUNC PyInit__dependency_packet(){import_array();return PyModule_Create(&mod);}
