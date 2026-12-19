#!/usr/bin/env python3
"""Restore verified original deltas once using locally downloaded Drive archives.
No quote dataset is uploaded, rebuilt, or duplicated; only the pinned 45k prefix.
Run only on a fresh December 17 base workspace, not a modified checkout.
"""
import argparse,hashlib,json,pathlib,subprocess,sys,zipfile
P=pathlib.Path
ROOT=P(__file__).resolve().parent.parent

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--archives',type=P,required=True);p.add_argument('--build',action='store_true');p.add_argument('--confirm-fresh-base',action='store_true');a=p.parse_args()
    if not a.confirm_fresh_base:p.error('requires fresh compatible base; never overwrite an active modified checkout')
    m=json.loads((ROOT/'recovery/WU44_RESTORE_ORDER.json').read_text());archives=[]
    for x in m['archive_restore_order']:
        f=a.archives/x['filename'];assert f.stat().st_size==x['size'] and sha(f)==x['sha256'],f.name
        with zipfile.ZipFile(f) as z:
            for item in z.infolist():
                assert (ROOT/item.filename).resolve().is_relative_to(ROOT),item.filename
                assert not ((item.external_attr>>16)&0o170000)==0o120000,item.filename
        archives.append(f)
    tape=m['tape'];src=ROOT/tape['input'];dst=ROOT/tape['output']
    with src.open('rb') as f:prefix=f.read(tape['prefix_bytes'])
    assert hashlib.sha256(prefix).hexdigest()==tape['sha256'],'wrong original tape'
    for f in archives:
        with zipfile.ZipFile(f) as z:z.extractall(ROOT)
    dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(prefix)
    if a.build:
        for cmd in m['build']:subprocess.run(cmd.split(),cwd=ROOT,check=True)
    print('Protected source deltas and original tape verified and restored.')
if __name__=='__main__':main()
