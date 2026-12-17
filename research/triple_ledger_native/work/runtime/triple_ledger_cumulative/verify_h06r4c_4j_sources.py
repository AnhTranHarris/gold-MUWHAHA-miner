"""Verify recovered original archive hashes and preserved member bytes."""
from pathlib import Path
import zipfile,hashlib,json
W=Path(__file__).resolve().parent;B=W.parent;R=B/'h06r_recovery';D=W/'original_h06r_dependencies'
PINS={
'HybridGate_H06R_CYCLE1_EXECUTABLE_PERSISTENCE_20261128.zip':'537545c1c97760464d4454f583ae8e9b0b0460af68c4cf9c1ba28377228ca705',
'HybridGate_H06R_CYCLE2_SEQUENTIAL_AUTHORITY_20261128.zip':'66aad883605d759045a28aba29c7b81e5e95997479b4d5874e0c3675b0b73781',
'HybridGate_H06R_FORENSIC_HOLD_SURVIVABILITY_BASELINE_20261128.zip':'bf42546fffb8e5a2809ebe2c2e238fcae85e6653accadbc7962f48d595b4eec1',
'HybridGate_H06R_CYCLE4A_APEEG_GRID_DIAGNOSTIC_20261128.zip':'f52e72c3bc691c01a6faf4ba8d5ca9ce2e72f59a902800d548a440befbf5e026',
'HybridGate_H06R_CYCLE4C_APEEG_FULL_HARVEST_STRESS_20261128.zip':'81cb1066704ffe835c56e453b9d6d70cc9e4585a7c7c2f7d17c562343aed5aea',
'HybridGate_H06R_CYCLE4F_APEEG_LEDGER_SEQUENTIAL_EXIT_20261128.zip':'c57bf8cfdd04b2bdc16ac1c2863803a92a3e9e1c58a5502427d75dce1d3a3b93',
'HybridGate_H06R_CYCLE4G_APEEG_LEDGER_INCREMENTAL_EXIT_20261128.zip':'422977c4fc5f0d0a2bddfc85def855dcc31d40957d285c37a4a490b7f4a31ac8',
'HybridGate_H06R_CYCLE4H_ENTRY_DUAL_LEDGER_EXIT_CLOCK_20261128.zip':'56fb5d94fe7eecda21da27f12462bebb8ba53b107da4c6a943220df2a178e438',
'HybridGate_H06R_CYCLE4I_ENTRY_DUAL_LEDGER_EXIT_TARGET_20261128.zip':'2034f10eb14641c2b41cd79ea52a40548a13afbf643388e8b675748711076898',
'HybridGate_H06R_CYCLE4J_EXACT_PAIRED_ENTRY_EXIT_ATLAS_20261128.zip':'177596b92f71b97e97a83a197cf7999c70ec1337e1333a976698141e1524d625',
'AOVL30_v6_dual_ledger_corrective_research.zip':'ff7b7a6a4ae9a304d681d8a88da1bbdec46e282d0b36660973dab35a68134cb5',
'HybridGate_ENTRY_FREEZE_V21_20261128.zip':'51ca8e9a52ccf75f78f74cdbb5636e2d6cf794025b16260aecbdb68c19e2bea4',
'R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip':'4681779bd3be25256c7331090ab366cae56e444e693defbe3cd7655b070f665b',
'R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip':'335717b740c1ab8684f7d4f73e638f4cd5ca8485587e7107336ec9d462683837'}
FOLDERS={'HybridGate_H06R_CYCLE4C_APEEG_FULL_HARVEST_STRESS_20261128.zip':W/'original_h06r_cycle4c','HybridGate_H06R_CYCLE4J_EXACT_PAIRED_ENTRY_EXIT_ATLAS_20261128.zip':W/'original_h06r_cycle4j'}
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
records=[]
for n,pin in PINS.items():
    candidates=[R/n,B/n,D/n,B/'TL_V16_MASK_REPAIR_WORK/archives'/n];p=next(p for p in candidates if p.is_file());assert sha(p)==pin,n
    dest=FOLDERS.get(n,D/Path(n).stem);count=0
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for info in z.infolist():
            if info.is_dir():continue
            if dest.is_dir():
                assert sha(dest/info.filename)==hashlib.sha256(z.read(info)).hexdigest(),info.filename;count+=1
    records.append(dict(archive=n,sha256=pin,extracted_members_verified=count))
# Preserve source-only recovery inventory without misclassifying these mechanisms as connected.
source_only=[]
for p in sorted(R.glob('HybridGate_H06R*.zip')):
    if p.name not in PINS:source_only.append(dict(name=p.name,sha256=sha(p),status='source recovered, connection not performed in this increment'))
for p in sorted(B.glob('HybridGate_H06R_CYCLE4P*.zip'))+sorted(B.glob('HybridGate_H06R_CYCLE4U*.zip')):source_only.append(dict(name=p.name,sha256=sha(p),status='source recovered, connection not performed in this increment'))
result=dict(verified_archives=records,source_only_recovery=source_only)
(W/'h06r4c_4j_source_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('Pinned archives:',len(records),'original extracted members:',sum(r['extracted_members_verified'] for r in records),'source-only recovered archives:',len(source_only))
