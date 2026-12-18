"""Validate the consolidated restore overlay; apply only on explicit request."""
import argparse,hashlib,json,os,pathlib,tempfile,zipfile
ap=argparse.ArgumentParser()
ap.add_argument('archive',type=pathlib.Path)
ap.add_argument('--root',type=pathlib.Path,default=pathlib.Path.cwd())
ap.add_argument('--sha256',help='Optional independently pinned Drive archive SHA-256')
ap.add_argument('--apply',action='store_true',help='Apply only validated overlay files; does not restore the raw/source base')
args=ap.parse_args()
root=args.root.resolve()
if args.sha256:
    with args.archive.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==args.sha256
manifest_name='recovery/FAST_RESTORE_WU16_MANIFEST.json'
with zipfile.ZipFile(args.archive) as z:
    manifest=json.loads(z.read(manifest_name))
    files=manifest['files']
    assert len(z.namelist())==len(set(z.namelist()))==len(files)+1
    assert set(z.namelist())==set(files)|{manifest_name}
    for name,expected in files.items():
        p=pathlib.PurePosixPath(name)
        assert not p.is_absolute() and '..' not in p.parts and not (p.name.startswith('month') and p.suffix=='.bin')
        if args.apply:assert (root/name).resolve().is_relative_to(root)
        with z.open(name) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected,name
    if args.apply:
        # Verify the entire archive before creating any output.
        for name in list(files)+[manifest_name]:
            target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
            assert target.resolve().is_relative_to(root)
            fd,tmp=tempfile.mkstemp(dir=target.parent)
            try:
                with os.fdopen(fd,'wb') as out,z.open(name) as inp:
                    while b:=inp.read(1<<20):out.write(b)
                mode=(z.getinfo(name).external_attr>>16)&0o777
                if mode:os.chmod(tmp,mode)
                os.replace(tmp,target)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
print(json.dumps({'validated_files':len(files),'applied':args.apply,'raw_quote_tape_included':False}))
