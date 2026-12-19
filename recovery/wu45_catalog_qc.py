"""Check actual native source selector against the authenticated causal Python catalog.
No simulated trading results or market quote timestamps are fabricated."""
import ctypes as C
from datetime import datetime,timezone
from pathlib import Path
import subprocess,sys,tempfile
import numpy as np
W=Path(__file__).resolve().parents[1]/'work/runtime/triple_ledger_cumulative'
sys.path.insert(0,str(W))
from inherited_dual_entry.model_catalog import ModelCatalog,SourceBundle,ARCHIVE_AVAILABILITY
def ms(date):return int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)
points=sorted(set([t+d for t in ARCHIVE_AVAILABILITY.values() for d in (-1,0,1) if -(1<<63)<=t+d]+[ms(x) for x in ('2026-12-19','2027-01-01','2027-06-15','2028-01-01')]))
catalogs=[ModelCatalog.approved_archive(),ModelCatalog([SourceBundle(ARCHIVE_AVAILABILITY[1],1),SourceBundle(ms('2027-01-20'),9)])]
with tempfile.TemporaryDirectory() as folder:
    p=Path(folder)
    (p/'verify.cpp').write_text('''#include "source_month.hpp"
extern "C" int verify(const int64_t*times,const int*ids,int n,int64_t t) {
 hgsource::Catalog c;
 for(int i=0;i<n;++i)c.push_back({times[i],ids[i]});
 hgsource::Scope scope(c);
 try {return aovl_source_month(t)+1;}catch(...){return -1;}
}
''')
    subprocess.run(['g++','-std=c++17','-O2','-shared','-fPIC','-I'+str(W),str(p/'verify.cpp'),'-o',str(p/'verify.so')],check=True)
    lib=C.CDLL(str(p/'verify.so'));f=lib.verify;f.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int64];f.restype=C.c_int
    count=0
    for cat in catalogs:
        times=np.asarray([b.available_ms for b in cat.bundles],'i8');ids=np.asarray([b.source_id for b in cat.bundles],'i4')
        for t in points+[ms('2027-01-20')-1,ms('2027-01-20'),ms('2027-01-20')+1]:
            expected=cat.select(t).source_id
            assert f(times.ctypes.data,ids.ctypes.data,len(ids),t)==expected
            count+=1
    assert catalogs[0].select(ms('2027-01-01')).source_id==9
    assert catalogs[1].select(ms('2027-01-20')-1).source_id==1
    assert catalogs[1].select(ms('2027-01-20')).source_id==9
    try:ModelCatalog([SourceBundle(ms('2026-08-31'),9)])
    except ValueError:pass
    else:raise AssertionError('future model activation accepted')
    print(f'PASS {count} native/Python eligibility cases; January 2027 uses bundle 9; delayed activation and pre-eligibility rejection pass.')
