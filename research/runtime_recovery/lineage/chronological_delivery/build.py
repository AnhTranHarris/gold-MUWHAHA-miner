"""Rebuild final source owner without writing into the protected runtime or bundle."""
from pathlib import Path
import argparse, shutil, subprocess, sys, tempfile
d=Path(__file__).resolve().parent;l=d.parent
p=argparse.ArgumentParser()
p.add_argument("stage",type=Path,help="Isolated generated stage; fresh if --runtime is given")
p.add_argument("--runtime",type=Path,help="Protected inherited runtime; regenerate support headers first")
a=p.parse_args();s=a.stage.resolve()
if l.parent==s or l.parent in s.parents:raise RuntimeError("stage must be outside the sealed bundle")
if a.runtime:
 r=a.runtime.resolve()
 if not r.is_dir() or r==s or r in s.parents or s.exists():raise RuntimeError("fresh stage outside protected runtime required")
 # The inherited generator documents generated headers by writing to its own
 # lineage directory. Run it in a temporary copy; skip its intermediate build.
 with tempfile.TemporaryDirectory(prefix="tl_chrono_build_") as t:
  clone=Path(t)/"bundle";shutil.copytree(l.parent,clone,ignore=shutil.ignore_patterns("__pycache__"))
  script=clone/"lineage/source_heads/build_finite678.py"
  code=script.read_text();anchor="    run('bash',script)"
  if code.count(anchor)!=1:raise RuntimeError("unexpected inherited builder")
  script.write_text(code.replace(anchor,"    # Final compilation occurs after the chronological overlay."))
  subprocess.run([sys.executable,str(script),str(r),str(s)],check=True)
if not s.is_dir() or not (s/".build_native_retention.sh").is_file():raise RuntimeError("missing isolated generated support stage")
for directory,names in [
 ("cooperative_event_owner",["aovl_native.hpp","source_records.hpp","v17_received.hpp","v18_received.hpp","v19_received.hpp","v20_received.hpp","v21_received.hpp"]),
 ("r4_finite_native",["r4_finite.hpp"]),("native_v1415_owner",["v14_received.hpp","v15_received.hpp","native_v1415.hpp","policy_fusion_native.inc"]),
 ("bounded_memory/native_overlay",["v12_received.hpp","v13_received.hpp","v16_received.hpp"]),
 ("shared_evidence_plane",["shared_evidence.hpp"]),("chronological_delivery",["chronological_agenda.hpp","maturity_packet.hpp"]),("finite_policy_owner",["finite_market.hpp"]),("continuity_owner",["rolling_market.hpp"]),("cooperative_inference_owner",["passage_owner.hpp"])]:
 for name in names:
  dest=s/name
  if dest.is_symlink():dest.unlink()
  shutil.copy2(l/directory/name,dest)
dest=s/"engine_aovl_native_retention.so"
if dest.is_symlink():dest.unlink()
subprocess.run([sys.executable,str(l/"whole_engine_bounded/install_source_memory.py"),str(s)],check=True)
subprocess.run([sys.executable,str(l/"source_receipt_owner/install.py"),str(s)],check=True)
subprocess.run([sys.executable,str(l/"operational_retirement/install_source.py"),str(s)],check=True)
subprocess.run(["bash",str(s/".build_native_retention.sh")],check=True)
print("Final chronological source owner:",dest)
