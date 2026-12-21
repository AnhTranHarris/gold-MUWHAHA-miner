"""Diagnostic only: add scopes in isolated bundle, never alter the sealed baseline."""
import hashlib,json,subprocess,sys
from pathlib import Path
bundle=Path(sys.argv[1]).resolve()
p=bundle/'lineage/single_execution_owner/build_owner.py'
s=p.read_text()
anchor="src=d/'owner_generated.cpp';src.write_text(s)"
assert s.count(anchor)==1
patch=r'''
# Audit-only scopes; all trading expressions remain unchanged.
s = r"""
#include <chrono>
#include <cstdio>
namespace owner_audit {
 enum Id {Prediction, GeometryAdvance, PlaneNext, PlaneMake, BroadModel, GeometryMake, Hash, R61, Peer, Hold, HftActual, HftCorrection, Pair, Virtual, Snapshot, Count};
 static constexpr const char* names[]={"Prediction","GeometryAdvance","PlaneNext","PlaneMake","BroadModel","GeometryMake","Hash","R61","Peer","Hold","HftActual","HftCorrection","Pair","Virtual","Snapshot"};
 static unsigned long long ns[Count]{},calls[Count]{};
 struct Scope{Id id;std::chrono::steady_clock::time_point t;explicit Scope(Id x):id(x),t(std::chrono::steady_clock::now()){}~Scope(){ns[id]+=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count();++calls[id];}};
 struct Report{~Report(){for(int i=0;i<Count;i++)std::fprintf(stderr,"OWNER_AUDIT %s %llu %llu\n",names[i],calls[i],ns[i]);}};
}
""" + s
def audit_replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
audit_replace("Task run_owner(Owner&owner,int argc,char**argv){try{","Task run_owner(Owner&owner,int argc,char**argv){try{owner_audit::Report audit_report;")
audit_replace("geom.advance();if(!p.next(q))return false;","owner_audit::Scope all(owner_audit::Prediction);{owner_audit::Scope t(owner_audit::GeometryAdvance);geom.advance();}if(![&]{owner_audit::Scope t(owner_audit::PlaneNext);return p.next(q);}())return false;")
audit_replace("auto f=p.make(&heritage,eligible);auto y=model.predict(f);","auto f=[&]{owner_audit::Scope t(owner_audit::PlaneMake);return p.make(&heritage,eligible);}();auto y=[&]{owner_audit::Scope t(owner_audit::BroadModel);return model.predict(f);}();")
audit_replace("geom.make(f.sources,f.primary,x,geom.reason,dc,geo);hash=", "{owner_audit::Scope t(owner_audit::GeometryMake);geom.make(f.sources,f.primary,x,geom.reason,dc,geo);}hash=")
audit_replace("for(auto&s:x)for(float z:s){uint32_t v;memcpy(&v,&z,4);hash^=v;hash*=1099511628211ULL;}","{owner_audit::Scope t(owner_audit::Hash);for(auto&s:x)for(float z:s){uint32_t v;memcpy(&v,&z,4);hash^=v;hash*=1099511628211ULL;}}")
audit_replace("if(!group)return;double frame[631];","if(!group)return;owner_audit::Scope t(owner_audit::R61);double frame[631];")
audit_replace("peer=links.infer(pub,geom.reason);","{owner_audit::Scope t(owner_audit::Peer);peer=links.infer(pub,geom.reason);}")
audit_replace("void advance(int i,const Receiver&r){","void advance(int i,const Receiver&r){owner_audit::Scope t(owner_audit::Hold);")
audit_replace("sink.frontier=q[i].t;hft.advance(","sink.frontier=q[i].t;{owner_audit::Scope t(owner_audit::HftActual);hft.advance(")
audit_replace("sink.live.ordinal+sink.live.side:-1);if(paired){","sink.live.ordinal+sink.live.side:-1);}if(paired){")
audit_replace("correction.frontier=q[i].t;correction_hft.advance(","correction.frontier=q[i].t;{owner_audit::Scope t(owner_audit::HftCorrection);correction_hft.advance(")
audit_replace("correction.live.ordinal+correction.live.side:-1);","correction.live.ordinal+correction.live.side:-1);}")
audit_replace("if(i){if(!step(observer->handle","if(i){owner_audit::Scope t(owner_audit::Pair);if(!step(observer->handle")
audit_replace("virt.advance(i,links,&parent);","{owner_audit::Scope t(owner_audit::Virtual);virt.advance(i,links,&parent);}")
audit_replace("if(!snapshot(engine.handle,&owner.snapshot))throw runtime_error(\"owner snapshot\");","{owner_audit::Scope t(owner_audit::Snapshot);if(!snapshot(engine.handle,&owner.snapshot))throw runtime_error(\"owner snapshot\");}")
'''
p.write_text(s.replace(anchor,patch+'\n'+anchor))
subprocess.run([sys.executable,str(p)],check=True)
m=bundle/'manifest.json'
data=json.loads(m.read_text())
for f in (p,p.parent/'owner.so'):
 data['files'][str(f.relative_to(bundle))]=hashlib.sha256(f.read_bytes()).hexdigest()
m.write_text(json.dumps(data,indent=2)+'\n')
