"""Engineering QC, not training or performance sampling. Tests different cold starts,
exact prefix causality, no overlapping positions, and pinned raw population."""
import pathlib,hashlib, json, subprocess,csv,random,os
P=pathlib.Path(__file__).resolve().parent;raw=pathlib.Path(os.environ.get('TL_RAW',str(P.parent/'runtime/tl_range05_scratch/raw')));out=P/'results/qc'
out.mkdir(exist_ok=True,parents=True)
pins=json.loads((P/'tape_pins.json').read_text())
for m,pin in pins.items():
 f=raw/f'month{int(m):02}.bin';h=hashlib.sha256()
 with f.open('rb') as stream:
  for block in iter(lambda:stream.read(4<<20),b''):h.update(block)
 assert h.hexdigest()==pin['sha256'] and f.stat().st_size==16*pin['quotes'],m
rng=random.Random(20261219);tests=[]
for m in [2,4,8]:
 f=raw/f'month{m:02}.bin';offset=rng.randrange(0,pins[str(m)]['quotes']-150000)
 tape=out/f'm{m:02}_fixture.bin'
 with f.open('rb') as r,tape.open('wb') as w:r.seek(offset*16);w.write(r.read(120000*16))
 model='model3_four.bin' if m>=8 else 'model3_janfeb.bin'
 rows=[]
 for n in [90000,120000]:
  pref=out/f'm{m:02}_{n}'
  r=subprocess.run([str(P/'engine'),'replay',str(tape),str(P/model),str(pref),str(n),'0','0.15'],capture_output=True,text=True,check=True)
  meta=json.loads(r.stdout);pref.with_suffix('.json').write_text(json.dumps(meta,indent=2));rows.append((pref,meta))
 short=list(csv.DictReader(open(str(rows[0][0])+'.trades.csv')));long=list(csv.DictReader(open(str(rows[1][0])+'.trades.csv')))
 assert long[:len(short)]==short,(m,'causality prefix')
 assert all(int(z['entry_ms'])>=int(z['decision_ms']) and int(z['exit_ms'])>=int(z['entry_ms']) for z in long)
 assert all(int(b['entry_ms'])>=int(a['exit_ms']) for a,b in zip(long,long[1:])),m
 tests.append({'month':m,'offset':offset,'prefix_quotes':90000,'long_quotes':120000,'prefix_closed':len(short),'long_closed':len(long),'prefix_match':True,'qps':rows[0][1]['qps']})
 tape.unlink()
result={'tapes_sha256_verified':True,'total_quotes':sum(v['quotes'] for v in pins.values()),'cold_start_prefix_tests':tests}
(out/'receipt.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
