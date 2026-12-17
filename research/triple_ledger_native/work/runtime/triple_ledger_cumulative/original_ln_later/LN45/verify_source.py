import pathlib,hashlib,json,zipfile
P=pathlib.Path(__file__).parent;W=P.parent/'raw';D=pathlib.Path(__import__('os').environ.get('LN_PARENT_ARCHIVES','/mnt/data'));receipt={}
def h(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for tag in ['LN43_CLEAN','LN44_']:
 p=next(D.glob(tag+'*.zip'));z=zipfile.ZipFile(p);mf=next(n for n in z.namelist() if n.endswith('/MANIFEST.json'));m=json.loads(z.read(mf));root=mf.rsplit('/',1)[0];assert z.testzip() is None
 for n,v in m.items():assert hashlib.sha256(z.read(root+'/'+n)).hexdigest()==v['sha256']
 receipt[tag]={'sha256':h(p),'members':len(m)}
s=json.loads((P.parent/'LN44/source_receipt.json').read_text());receipt['months']={}
for i in range(1,10):
 p=W/f'month{i:02}.bin';a=h(p);assert a==s['months'][str(i)]['sha256'];receipt['months'][i]={'sha256':a,'rows':p.stat().st_size//16}
(P/'source_receipt.json').write_text(json.dumps(receipt,indent=2));print(receipt,flush=True)
