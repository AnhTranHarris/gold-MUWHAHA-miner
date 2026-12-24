#!/usr/bin/env python3
"""Relocate a hash-pinned causally authorized research runtime without touching the inherited root."""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, sys
from importlib.metadata import version
P=pathlib.Path
def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def verify(base, pins):
    for rel,sha in pins.items():
        path=base/rel
        if not path.is_file() or digest(path)!=sha:
            raise RuntimeError(f"Missing or changed pinned input: {path}")
def copy(src,dst):
    if dst.is_symlink():dst.unlink()
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,dst)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--runtime",type=P,required=True,help="Original protected triple_ledger_cumulative")
    ap.add_argument("--work",type=P,required=True,help="Fresh directory for runtime and outputs")
    ap.add_argument("--tape",type=P,help="Authentic bid/ask quote tape (16-byte records). Default is the inherited September QC tape.")
    ap.add_argument("--session-calendar",type=P,help="Verified broker session windows CSV, independent of model selection")
    ap.add_argument("--session-calendar-sha256",help="Expected SHA256 of the supplied broker schedule")
    v18=ap.add_mutually_exclusive_group()
    v18.add_argument("--finite-v18",action="store_true",help="Explicitly request the default finite V18 research owner.")
    v18.add_argument("--legacy-v18",action="store_true",help="Compatibility audit only: use the inherited infinite-adaptive-memory V18 reference.")
    ap.add_argument("--check",action="store_true",help="Run per-decision reference comparison: slower diagnostic.")
    ap.add_argument("--early-check",action="store_true",help="Compare V1/V4/V11 native packets against legacy formulas; keep finite V18.")

    ap.add_argument("--offset",type=int,default=5015135)
    ap.add_argument("--n",type=int,default=90000)
    ap.add_argument("--chunk",type=int,default=317)
    ap.add_argument("--tag",default="restored90k")
    ap.add_argument("--verify-only",action="store_true")
    ap.add_argument("--lean-replay",action="store_true",help="Omit research-only H06 shadow scans, broad basis checksum and disconnected broad R61 receipt inference; active R61 specialists and all trading authorities remain")
    ap.add_argument("--operational-replay",action="store_true",help="No retired trade/decision history; only active receipts and aggregate reporting. Implies lean mode.")
    ap.add_argument("--operational-witness",action="store_true",help="Record bounded stream checksums for QC without retaining historical rows.")
    a=ap.parse_args()
    if a.operational_witness and not a.operational_replay:ap.error("witness requires operational mode")
    if a.operational_replay and (a.check or a.early_check or a.legacy_v18):ap.error("operational mode requires the connected finite production candidate, not archival research")
    if a.finite_v18 and a.check:ap.error("--finite-v18 cannot be compared to the infinite-memory reference with --check")
    bundle=P(__file__).resolve().parent; root=a.runtime.resolve(); work=a.work.resolve()
    if not root.is_dir() or work.exists() or work==root or root in work.parents or bundle in work.parents:
        raise RuntimeError("Use the protected inherited runtime and a fresh external work directory")
    if a.offset<0 or a.n<2 or a.chunk<1 or not a.tag.replace("_","").isalnum():raise ValueError("invalid replay arguments")
    m=json.loads((bundle/"manifest.json").read_text())
    if sys.version_info[:2]!=(3,12):raise RuntimeError("Python 3.12 required by the validated ABI")
    for name,v in m["python_versions"].items():
        if version(name)!=v:raise RuntimeError(f"Dependency version mismatch: {name} requires {v}")
    verify(bundle,m["files"])
    verify(root,m["base_pins"])
    verify(root.parent,m["sibling_pins"])
    tape=a.tape.resolve(strict=True) if a.tape else root.parent/"tl_range05_scratch/raw/month09.bin"
    if tape.stat().st_size%16 or (a.offset+a.n)*16>tape.stat().st_size:raise RuntimeError("Quote range exceeds tape")
    work.mkdir(parents=True)
    private=work/"runtime/triple_ledger_cumulative";private.mkdir(parents=True)
    subprocess.run(["cp","-as",str(root)+"/.",str(private)],check=True)
    for name in ("tl_range05_scratch","tl_run_results","V5R03_PROTECTED"):
        (private.parent/name).symlink_to(root.parent/name,target_is_directory=True)
    lineage=work/"lineage";shutil.copytree(bundle/"lineage",lineage)
    sys.path.insert(0,str(lineage/"v11_compact_analog"))
    from install_private import install as install_r46
    install_r46(private)
    stage=work/"candidate";stage.mkdir()
    subprocess.run(["cp","-as",str(private)+"/.",str(stage)],check=True)
    for f in (bundle/"candidate").iterdir():copy(f,stage/f.name)
    copy(bundle/"execution/engine_native_trailing_owner.so",private/"engine_native_trailing_owner.so")
    for binary in [private/"engine_native_trailing_owner.so",*stage.glob("engine_aovl_historical_independence.so"),*(lineage.rglob("*.so"))]:
        r=subprocess.run(["ldd",str(binary)],capture_output=True,text=True,check=True)
        if "not found" in r.stdout:raise RuntimeError(f"Unresolved native library: {binary}\n{r.stdout}")
    print("PASS: bundle hashes, inherited inputs, Python versions, native library linkage",flush=True)
    if a.verify_only:return
    env=dict(os.environ,TL_EVIDENCE_LINEAGE=str(lineage),TL_HISTORICAL_STAGE=str(stage),
        TL_INHERITED_RUNTIME=str(private),TL_QUOTE_TAPE=str(tape),TL_NATIVE_RETENTION_REPORT="1",TL_MEMORY_LANE_QC="1" if a.check else "0",TL_UPSTREAM_CHECK="1" if a.check else "0",TL_FUSION_CHECK="1" if a.check else "0",TL_R03_GOVERNOR="1",TL_EVENT_UNION_NATIVE="1",TL_GEOMETRY_CAP="1",
        OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
    env["TL_V18_FINITE"]="0" if a.check or a.legacy_v18 else "1"
    env["TL_LEAN_REPLAY"]="1" if a.lean_replay or a.operational_replay else "0"
    env["TL_OPERATIONAL_REPLAY"]="1" if a.operational_replay else "0"
    env["TL_OPERATIONAL_WITNESS"]="1" if a.operational_witness else "0"
    env["TL_EARLY_PACKET_CHECK"]="1" if a.check or a.early_check else "0"
    # Single-row resident models already use one thread. Avoid OpenMP workers
    # spinning on the sequential source clock.
    env.update(OMP_THREAD_LIMIT="1",NUMBA_NUM_THREADS="1",OMP_WAIT_POLICY="PASSIVE",GOMP_SPINCOUNT="0")

    # Clear optional experiment switches rather than inadvertently enabling stress or calibration.
    for k in ("TL_CALIBRATED","TL_STRESS_CAPITAL_CENTS","TL_RESIDENT_CHECK","TL_PLANE_ROUTE_CHECK","TL_EVIDENCE_CHECK"):env.pop(k,None)
    if bool(a.session_calendar)!=bool(a.session_calendar_sha256):raise ValueError("session calendar requires path and SHA256")
    env.pop("TL_VERIFIED_SESSION_CALENDAR",None);env.pop("TL_VERIFIED_SESSION_SHA256",None)
    if a.session_calendar:
        # Freeze a private copy before either native consumer opens the file.
        path=a.session_calendar.resolve(strict=True);dst=work/"authorized_session_windows.csv"
        copy(path,dst)
        if digest(dst)!=a.session_calendar_sha256.lower():raise ValueError("session calendar hash mismatch")
        env["TL_VERIFIED_SESSION_CALENDAR"]=str(dst)
        env["TL_VERIFIED_SESSION_SHA256"]=a.session_calendar_sha256.lower()
    env["PYTHONPATH"]=os.pathsep.join([os.environ.get("PYTHONPATH",""),str(private),str(lineage/"v11_compact_analog")]).strip(os.pathsep)
    subprocess.run([sys.executable,"-u",str(lineage/"bounded_memory/run.py"),"--offset",str(a.offset),"--n",str(a.n),"--chunk",str(a.chunk),"--tag",a.tag],env=env,check=True)
    subprocess.run([sys.executable,str(lineage/"single_execution_owner/grade.py"),a.tag],env=env,check=True)
if __name__=="__main__":main()
