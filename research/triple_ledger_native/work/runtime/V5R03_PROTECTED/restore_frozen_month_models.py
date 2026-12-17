from pathlib import Path
import hashlib,zipfile,json,re,sys
D=Path(__file__).resolve().parent;M=Path('/tmp/hg_integrated/models');R=Path('/tmp/hg_integrated/root');m=int(sys.argv[1]);mm=f'{m:02}';P={n:h for l in ((D/'clean_v4/V3_PARENT_ARCHIVES.sha256').read_text()+(D/'clean_v4/V4_PARENT_ARCHIVES.sha256').read_text()).splitlines() for h,n in [l.split()]}; receipts=[]
def restore(key,dst,pattern):
 p=next(D.parent.glob(f'*{key}*.zip'));assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==P[p.name];items=[]
 with zipfile.ZipFile(p) as z:
  for n in z.namelist():
   if not re.fullmatch(pattern,n):continue
   dest=dst/n;dest.parent.mkdir(parents=True,exist_ok=True);b=z.read(n);h=hashlib.sha256(b).hexdigest()
   if dest.exists():assert hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()==h
   else:dest.write_bytes(b)
   items.append([n,h])
 assert items,(key,pattern);receipts.append(dict(archive=p.name,sha256=P[p.name],members=items));print(key,len(items),flush=True)
if m>=2:
 restore('HFT07',M,rf'HFT07/(persist_)?model_{m}\.npz');restore('HFT09',M,rf'HFT09/model_{m}\.npz');restore('PLERCI_PROFIT',R/'plerci',rf'shock_(m{mm}_.*\.(txt|npz)|cal_{mm}\.csv)');restore('PLERCI_04',R/'plerci_next',rf'm{mm}_(leaves\.npz|partition[0-2]\.txt)');restore('PLERCI_11',R/'plerci_capital',rf'entry_{mm}_.*\.txt')
 if m>=3:restore('PLERCI_08',R/'plerci_seq',rf'm{mm}_(transition|joint_head)[0-2]\.txt|chain_table_{mm}\.npz')
 if m>=4:
  restore('PLERCI_13',R/'plerci_cliff',rf'model_{mm}\.npz')
(D/f'frozen_models_m{mm}.json').write_text(json.dumps(receipts,indent=2))
