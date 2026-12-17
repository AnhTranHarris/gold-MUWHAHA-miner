from pathlib import Path
import hashlib,zipfile,csv
D=Path('/mnt/data');out=D/'plerci_action';
ids='''EARLY_EXIT_SOURCE_FORENSIC 1yQHKwEAn5v0g1Zb3ySBGlIjMzcvdZf9i
EARLY_EXIT_E01_E06 1NCZ9okpXFcJb32zPnsELKVJQsV8gsbaz
EARLY_EXIT_E07 1km28FZVRHTSbaNInavRI4kDCQid0oBl1
EARLY_EXIT_E08_E12 1ec8AV3Wo1MFj88abDCRUpfZR9friZi-V
REARM_FORENSIC 1JLcIyi8wxzkwYfhIJ49_Zb1gSeJVzDBX
PLERCI_PROFIT_RELAPSE 1VNhrtO02x9nZkcQpnOd2AQCbQJf40E9N
PLERCI_04_07 1uoeI0CnRTNC09XHT1y9uzohJTMTRXuYq
PLERCI_08_10 1Ai8tP3kPHJJ3SHvz8qgX6FZ2esGxXKrH
PLERCI_11_12 1dLnGsfeUkn8QVHu4I1dHar6u3TnYoJqE
PLERCI_13_15 145kkis96BAbZWqub1SwPVQqdV1Zd5FJy
PLERCI_16_19 1pydyZLwL0xUzD1TWle0lDOZX1fu0g8np
WHATIF_V3 1QTRQ0jW26BbYy5pyxAzKY_k8BUm_esyP
H06R_CYCLE4C 1Sb2o3A1_5-dJPHnSOIfs33EUjX_yXcUe
H06R_CYCLE4J 1w8Yri_L028yqLr16K_HeWIJwfRGR8qLj
H06R_CYCLE4P 1G3Ryc7Y8mRtISm-AQq-KiVS6fg2irjmb
H06R_CYCLE4U 1xZoWi2OOOhiYmYmMiavVLcm5YJZUaZlm
HFT02_ 1Ru6SUYFdJF_YEqdEbn_BAeVVg3KdzIIp
HFT03_ 1_dLU9X7-lu1YYCUZ4Pkl7RheeZ0diH1_
HFT04_ 1_kNbFNpONIZIHag_84WEzzZLERq42XqC
HFT05_ 1-wJDJsXSOOHQAsJmMLPfoHVyMV-zvvP8
HFT06_ 1yteau390C55ZuJsPTKTWnU8JKy-uK6MD
HFT07_ 1EIqWtCUaz8phO6Kynt3F2SdHTlyVFXS-
HFT08_ 13AASi0UyKp9qPWmzfExvYX1eM3qB-qlU
HFT09_ 1ILB9-wk6jm_6ylDT65cu10A8BXAkcjDB
SOURCE_LEDGER_NET 1ToNqago-SfwMrO1Pp8rR1znIG_Fyquha'''
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[];paths=list(D.glob('*/*.zip'))
for i,line in enumerate(ids.splitlines()):
 key,id=line.split();p,=[p for p in paths if p.name.startswith('HybridGate_'+key)];h=digest(p);r=D/p.name;remote=r.exists() and digest(r)==h
 if i<12:assert remote
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None;ns=set(z.namelist());m=next((n for n in ns if n.endswith(('MANIFEST.sha256','SHA256SUMS'))),None);ncheck=0
  if m:
   for l in z.read(m).decode().splitlines():
    if not l.strip():continue
    a,b=l.split(maxsplit=1);b=b.lstrip('*').removeprefix('./');b=b if b in ns else str(Path(m).parent/b);assert b in ns and hashlib.sha256(z.read(b)).hexdigest()==a,(p,b);ncheck+=1
  rows.append(dict(archive=p.name,bytes=p.stat().st_size,sha256=h,zip_members=len(ns),internal_hashes_verified=ncheck,drive_id=id,drive_url=f'https://drive.google.com/file/d/{id}/view?usp=drivesdk',remote_status='byte_verified' if remote else 'uploaded_size_verified',role='existing_early_exit_and_account_checkpoint' if i<11 else 'frozen_replay' if i==11 else 'restored_pinned_replay_dependency'))
with open(out/'preservation_index.csv','w') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(len(rows),sum(x['internal_hashes_verified'] for x in rows),sum(x['bytes'] for x in rows),sum(x['remote_status']=='byte_verified' for x in rows))
