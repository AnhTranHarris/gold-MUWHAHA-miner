"""Apply only this chunk's source changes to an exact H3X branch created by its pinned generator."""
import hashlib,json,sys,shutil
from pathlib import Path
D=Path(__file__).resolve().parent; target=Path(sys.argv[1]);pins=json.loads((D/'source_pins.json').read_text());
for n,r in pins.items():
 assert hashlib.file_digest((target/n).open('rb'),'sha256').hexdigest()==r['parent_sha256'],n
shutil.copyfile(D/'authority_replay.hpp',target/'authority_replay.hpp')
f=target/'cooperative_trail.hpp';s=f.read_text();a='hgbranch::grant(i,j,fresh,gap,remaining,authority)';assert s.count(a)==1;f.write_text(s.replace(a,'hgbranch::grant(i,j,fresh,gap,remaining,authority,c.x.data())'))
for n,r in pins.items():assert hashlib.file_digest((target/n).open('rb'),'sha256').hexdigest()==r['extension_sha256'],n
print('Source-exact H3R extension restored')
