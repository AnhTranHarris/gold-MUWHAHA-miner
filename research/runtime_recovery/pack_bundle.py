"""Package the native artifacts + pinned lineage for fast relocation, never copy bulk quote tapes."""
from pathlib import Path
import hashlib, json, shutil, sys, zipfile, importlib.metadata as md
P=Path; root=P(sys.argv[1]).resolve(); src=P(sys.argv[2]).resolve(); fixed=P(sys.argv[3]).resolve()
binary=P(sys.argv[4]).resolve(); dest=P(sys.argv[5]).resolve()
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def copy(a,b):b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(a,b)
assert not dest.exists()
dest.mkdir()
for f in src.rglob("*"):
    if f.is_file() and "__pycache__" not in f.parts and not f.name.startswith(("historical8k","historical90k","control90k")) and not f.name.endswith(".initial") and f.suffix in (".py",".hpp",".cpp",".sh",".md",".json",".sha256",".so",".bin",".txt"):
        copy(f,dest/"lineage"/f.relative_to(src))
for name in ["engine_aovl_historical_independence.so","finite_routes.so","density.so","v6_geometry_view.so","v7_geometry_view.so","v8_scan_view.so","v9_scan_view.so","v10_scan_view.so","v11_scan_view.so"]:
    copy(fixed/name,dest/"candidate"/name)
copy(binary,dest/"execution"/binary.name)
for name in ("restore_and_run.py","requirements-runtime.txt","pack_bundle.py","README.md"):
    copy(P(__file__).resolve().parent/name,dest/name)
# Pin the base native ABI and critical transport inputs. Other original model families retain
# their inherited per-family SHA manifests; graph and immutable artifact bytes are pinned too.
base_names=["engine_aovl.cpp","test_native_forward_entry.py","run_native.py","build_triple_native_catalog.sh","build_h06r4r_event_engine.sh","inherited_dual_entry/model_catalog.py","inherited_dual_entry/forward_entry.py","original_plerci/session_windows_2026.csv","SHA256SUMS"]
base_names += [p.name for p in root.glob("*.so")]
siblings=["tl_range05_scratch/raw/month09.bin","tl_run_results/inherited_dual_entry/m07_loss_entry.json"]
versions=["numpy","scipy","numba","llvmlite","lightgbm","narwhals","pandas","scikit-learn","joblib","torch"]
manifest={"lineage":"168489f33fc4706fb578e996788d9bd598bc5d13","architecture":"Linux x86_64 CPython 3.12, isolated native research replay","python_versions":{x:md.version(x) for x in versions},"base_pins":{x:sha(root/x) for x in base_names},"sibling_pins":{x:sha(root.parent/x) for x in siblings},"frozen_checkpoints":{"directional_r123":{"drive_id":"1CzDDgURvAwEIGoX5iJvBDvgsdEKjf4IB","sha256":"5ace33a8ac70702bf8123a1fcfa904edcf807ca27d4c2956dfb0a1b8bb875a32"},"cooperative":{"drive_id":"1-9wiU15yhg9oSieYrpOQUGrgDWBNpCWp","sha256":"d98700f67a0aa0a60a07167b6a8c866b51648de29e3fc0b59a38717b21f10cf7"},"source_graph":"d02ffdce5cfa2528b597bd4f392d5f1f5430cd54533852cc5fabd61dcfc04691"}}
manifest["files"]={str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob("*")) if p.is_file()}
(dest/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("Bundle files",len(manifest["files"]),"base pins",len(manifest["base_pins"]))
