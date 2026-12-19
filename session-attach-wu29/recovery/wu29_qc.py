"""Independent WU29 decoder and output-parity QC; no market tape needed."""
import argparse, ctypes as C, json, hashlib, struct, tempfile
from pathlib import Path
import numpy as np
from warm_lifecycle.inference_checkpoint import bindings,verify_file,NAMES
from warm_lifecycle.component_checkpoint import load
from warm_lifecycle.lifecycle_checkpoint import bindings as life_bindings,NAMES as LIFE_NAMES
from warm_lifecycle.recovery_boundary import digest
from warm_lifecycle import python_inference_state as py

def populated_lifecycle_wire(lib,path):
    """Codec-only deterministic fixture: preserve actual open-trade header and
    deliberately populate three synthetic contract types. Never imported into
    a trading engine; no policy or execution outcome is altered."""
    data,m=load(path);header_fmt='<QI7q5i3?';h=struct.unpack_from(header_fmt,data);offset=struct.calcsize(header_fmt)
    _,_,frontier,utc,bid,ask,rows,trade,fill,*_=h
    assert trade>=0 and 0<=fill<frontier
    totals=[]
    pos=offset
    for _ in range(3):
        total,n,nn=struct.unpack_from('<QQQ',data,pos);assert n==nn==0
        totals.append(total);pos+=24
    age=120; due=utc+1000; deadline=utc+15000
    # Native Order, Alt and Shadow field sequence, canonical little endian.
    exit_record=struct.pack('<6iq??i',trade,fill,0,frontier-1,bid-ask,age,due,False,True,-25)
    exit_record+=b''.join(struct.pack('<4iq?i',7+i,50+i,-35,frontier-1,utc,i%2==0,i*10-15) for i in range(6))
    cliff_record=struct.pack('<4i3d2q???2i',fill,0,1,frontier-1,120.5,-3.25,120.,due,deadline,False,True,False,-25,0)
    protect_record=struct.pack('<5i2q???2i',0,fill,1,bid-ask,age,due,deadline,False,True,False,-25,0)
    def slot(total,record,bad=False):
        return struct.pack('<QQiQi',total+1,1,total+int(bad),1,total)+record
    def wire(bad=False):
        return data[:offset]+b''.join(slot(k,v,bad and i==0) for i,(k,v) in enumerate(zip(totals,(exit_record,cliff_record,protect_record))))+data[pos:]
    _,verify,_=life_bindings(lib)
    def call(b):
        a=(C.c_int64*len(LIFE_NAMES))(); buf=C.create_string_buffer(b,len(b))
        ok=verify(buf,len(b),rows,a); return ok,dict(zip(LIFE_NAMES,a))
    ok,st=call(wire());assert ok==1 and all(st[x]==1 for x in ('exit_shadows','cliff_shadows','protection_shadows'))
    assert call(wire(True))[0]==0 and call(wire()[:-1])[0]==0
    return dict(populated_exit=1,populated_cliff=1,populated_protection=1,canonical_native_decode=True,invalid_active_slot_rejected=True,truncated_rejected=True,fixture_only=True,actual_market_trigger_qualification=False)

def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--control',type=Path,required=True);p.add_argument('--binary',type=Path,required=True)
    a=p.parse_args();r=a.run;lib=C.CDLL(str(a.binary.resolve()));_,verify,_=bindings(lib)
    scope=digest(json.loads((r/'restart_scope.json').read_text()))
    checkpoints=json.loads((r/'inference_recovery_receipt.json').read_text())
    for item in checkpoints:
        s=item['native']['stats'];end=s['frontier']
        data,m=verify_file(lib,r/f'wu29_aovl_{end}.bin',scope)
        assert s==m['stats'] and all(s[f'v{i}_pending']>0 for i in range(12,22))
        corrupt=bytearray(data);corrupt[0]^=1
        b=C.create_string_buffer(bytes(corrupt),len(corrupt));out=(C.c_int64*len(NAMES))()
        assert not verify(b,len(corrupt),s['native_rows'],out)
        data2,m2=load(r/f'wu29_python_{end}.bin',scope);state=py.unpack(data2)
        assert state['frontier']==end and py.pack(state)==data2
        assert m2==item['python'] and m==item['native']
        assert all(m2['stats'][x]>0 for x in ('r99_rows','v12_active','v16_active'))
        try:py.unpack(data2[:-1])
        except (ValueError,json.JSONDecodeError):pass
        else:raise AssertionError('truncated Python state accepted')
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'state.bin';f.write_bytes(data2);f.with_suffix('.json').write_text(json.dumps(m2))
            try:load(f,'incorrect-scope')
            except ValueError:pass
            else:raise AssertionError('scope mismatch accepted')
            f.write_bytes(data2[:-1]+b'x')
            try:load(f,scope)
            except ValueError:pass
            else:raise AssertionError('digest mismatch accepted')
    with np.load(r/'native_outputs.npz') as x,np.load(a.control/'native_outputs.npz') as y:
        assert x.files==y.files and all(np.array_equal(x[k],y[k],equal_nan=True) for k in x.files);num=len(x.files)
    for name in ('trades.csv','hft08_guard_trace.bin'):assert (r/name).read_bytes()==(a.control/name).read_bytes()
    life=populated_lifecycle_wire(lib,r/'wu28_lifecycle_5075.bin')
    print(json.dumps(dict(fresh_process_native_and_python_wire_decode=True,all_ten_native_pending_groups_populated=True,python_r99_v12_v16_populated=True,native_output_arrays_exact=num,trades_exact=True,guard_trace_exact=True,malformed_checkpoint_rejected=True,stale_frontier_rejected=checkpoints[-1]['stale_rejected'],populated_lifecycle_codec=life,whole_runtime_restore=False)))
if __name__=='__main__':main()
