#define PY_SSIZE_T_CLEAN
#define NPY_NO_DEPRECATED_API NPY_1_7_API_VERSION
#include <Python.h>
#include <numpy/arrayobject.h>
static PyObject* address(PyObject*,PyObject* a){
    if(PyArray_CheckExact(a))return PyLong_FromVoidPtr(PyArray_DATA(reinterpret_cast<PyArrayObject*>(a)));
    // Preserve the original Python attribute behavior for non-exact ndarray,
    // including user subclasses. Never store an address or change ownership.
    PyObject* c=PyObject_GetAttrString(a,"ctypes");
    if(!c)return nullptr;
    PyObject* result=PyObject_GetAttrString(c,"data");Py_DECREF(c);return result;
}
static PyMethodDef methods[]={{"address",address,METH_O,"Exact ndarray data address"},{nullptr,nullptr,0,nullptr}};
static PyModuleDef mod={PyModuleDef_HEAD_INIT,"_native_pointer",nullptr,-1,methods};
PyMODINIT_FUNC PyInit__native_pointer(){import_array();return PyModule_Create(&mod);}
