from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent;W=D.parent.parent
for n,h in json.loads((D/'source_pins.json').read_text()).items():
 assert hashlib.sha256((W/n).read_bytes()).hexdigest()==h,n
print('All 11 narrow source pins match')
