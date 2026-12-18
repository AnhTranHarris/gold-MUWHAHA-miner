"""Deduplicate the pinned restore overlays, without adding any tick data.
Retain every final archive member (including archived QC), with last overlay
winning, not a copy of the live source workspace or its raw tick population.
"""
import hashlib,json,pathlib,zipfile
R=pathlib.Path('recovery');chain=json.loads((R/'WU16_RESTORE_CHAIN.json').read_text());orig=R/'restore'
sha=lambda b:hashlib.sha256(b).hexdigest()
members={}
for a in chain['archives']:
    p=orig/a['name']
    if not p.exists():p=R/a['name']
    if a['name']=='TL_WARM_LIFECYCLE_WU15_20261218_DELTA.zip' and not p.exists():p=orig/'WU15.zip'
    assert p.stat().st_size==a['bytes'] and sha(p.read_bytes())==a['sha256'],p
    with zipfile.ZipFile(p) as z:
        for x in z.infolist():
            if x.is_dir():continue
            dst=pathlib.PurePosixPath(a['extract_to'])/x.filename
            assert not dst.is_absolute() and '..' not in dst.parts
            assert not (dst.name.startswith('month') and dst.suffix=='.bin'),dst
            members[str(dst)]=(p,x.filename)
# Add current WU16 overlay, pinned separately in manifest, no raw data.
p=R/'TL_WARM_LIFECYCLE_WU16_20261218_DELTA.zip'
assert p.is_file()
with zipfile.ZipFile(p) as z:
    for x in z.infolist():
        if x.is_dir():continue
        dst=pathlib.PurePosixPath(x.filename)
        assert not dst.is_absolute() and '..' not in dst.parts
        assert not(dst.name.startswith('month') and dst.suffix=='.bin')
        members[str(dst)]=(p,x.filename)
manifest=dict(purpose='One cumulative restore overlay over the existing intact base workspace. Requires original source/data base; no raw quote tape included.',package_versions=chain['packages'],prior_archives=chain['archives'],current_delta=dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p.read_bytes())),files={})
out=R/'TL_WARM_LIFECYCLE_WU16_FAST_RESTORE_20261218.zip'
# Group archive handles to avoid repeated central directory reads.
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as target:
    by={}
    for dst,(arc,src) in members.items():by.setdefault(arc,[]).append((dst,src))
    for arc,rows in by.items():
        with zipfile.ZipFile(arc) as z:
            for dst,src in rows:
                b=z.read(src);manifest['files'][dst]=sha(b)
                original=z.getinfo(src);info=zipfile.ZipInfo(dst,date_time=original.date_time)
                info.external_attr=original.external_attr;info.create_system=original.create_system
                target.writestr(info,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)
    target.writestr('recovery/FAST_RESTORE_WU16_MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    for dst,expected in manifest['files'].items():assert sha(z.read(dst))==expected,dst
print(json.dumps(dict(path=str(out.resolve()),size=out.stat().st_size,sha256=sha(out.read_bytes()),files=len(manifest['files']),no_raw_quote_tape=True)))
