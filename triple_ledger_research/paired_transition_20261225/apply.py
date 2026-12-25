from pathlib import Path
import hashlib,json,subprocess,sys
s=Path(sys.argv[1]).resolve();d=Path(__file__).resolve().parent
pins=json.loads((d/'source_pins.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name,pin in pins.items():
 f=s/name
 if sha(f)!=pin['parent']:raise RuntimeError('unexpected parent source: '+name)
 if f.is_symlink():b=f.read_bytes();f.unlink();f.write_bytes(b)
subprocess.run(['patch','--batch','--fuzz=0','-p1','-d',str(s),'-i',str(d/'paired_transition.patch')],check=True)
for name,pin in pins.items():
 if sha(s/name)!=pin['replacement']:raise RuntimeError('unexpected patched source: '+name)
