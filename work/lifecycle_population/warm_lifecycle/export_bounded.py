"""Offline, bounded reporting over durable matured evidence.

Use the original downstream formulas and original frozen models. No
archive data is supplied to the trading runtime; no model is fitted.
Outputs are uniquely keyed disk records and fixed-size Early Exit shards.
"""
from pathlib import Path
from itertools import islice
from types import SimpleNamespace
from collections import Counter
import ast,inspect,textwrap,hashlib,json
import numpy as np
from .report_spool import EvidenceStore

class Records:
    def __init__(self,table):self.table=table
    def __iter__(self):return self.table.values()
    def __getitem__(self,i):return self.table[i]
    def __len__(self):return len(self.table)

def original_read(cache,q,cutoff,execution,gap):
    """Extract original NativeFrontier single-path grader; only its cache is disk-backed."""
    import h06r4hi_native_frontier as H
    node=ast.parse(textwrap.dedent(inspect.getsource(H.NativeFrontier.__init__))).body[0]
    read=next(x for x in node.body if isinstance(x,ast.FunctionDef) and x.name=='read')
    env=dict(H.__dict__,self=SimpleNamespace(cache=cache),q=q,cutoff=cutoff,execution=execution,g=gap)
    exec(compile(ast.Module(body=[read],type_ignores=[]),inspect.getsourcefile(H.NativeFrontier),'exec'),env)
    return env['read']

def histories(store,root):
    from plerci_capital_connection import HISTORY
    db=store.db;ret={}
    for book in (1,2):
        for side in (0,1):
            n=db.execute('SELECT count(*) FROM path_index WHERE book=? AND side=?',(book,side)).fetchone()[0]
            path=root/f'history_{book}_{side}.npy'
            v=np.lib.format.open_memmap(path,mode='w+',dtype='i8',shape=(3,n+1));v[:,0]=0
            cur=db.execute('SELECT ready,cash FROM path_index WHERE book=? AND side=? ORDER BY ready,anchor',(book,side))
            pos=0;tail=np.empty(0,'i8')
            while True:
                rows=cur.fetchmany(4096)
                if not rows:break
                ar=np.asarray(rows,'i8');cash=np.r_[tail,ar[:,1]]
                st=HISTORY(cash)[len(tail)+1:];ob=HISTORY(-cash if book==2 else cash)[len(tail)+1:]
                m=len(ar);v[0,pos:pos+m]=ar[:,0];v[1,pos+1:pos+m+1]=st;v[2,pos+1:pos+m+1]=ob
                tail=cash[-3:];pos+=m
            assert pos==n;v.flush()
            ret[book,side]=(v[0,:n],v[1],v[2])
    return ret

def account(source,out,q,month,cut,orders,fills,root):
    from h06r4hi_connection import gaps
    from plerci_sequence_connection import SequenceReceiver
    from plerci_capital_connection import ActualChain,CapitalReceiver,CapitalBank
    q=q[:cut];g=gaps(q)
    cache=out.map('graded_paths');reader=original_read(cache,q,cut,orders,g)
    lane=out.map('qualified_lane_identity')
    for key,_,ident,own,peer,ready in source.map('h04-lanes').values():
        a,b=reader(own),reader(peer)
        if a is None or (peer is not None and b is None):continue
        ready=max(ready,a['ready'],b['ready'] if b else -1)
        if ready>=cut:continue
        for origin,packet in [('own',a),('peer',b)]:
            if packet is not None:
                lane[(key,origin,packet['identity'])]=int(packet['fill'])
    rec=out.map('path_records');exits=out.map('reference_exits');lookup=out.map('path_identity_index')
    out.db.executescript('''CREATE TABLE path_index(book INTEGER,side INTEGER,ready INTEGER,anchor INTEGER,cash INTEGER);
    CREATE INDEX path_chrono ON path_index(book,side,ready,anchor);''')
    next_id=0
    for p in cache.values():
        if p is None:continue
        i=next_id;next_id+=1;identity=p['identity'];ref=p['grades']['reference']
        lookup[identity]=i;exits[identity]=ref['exit']
        r=dict(identity=identity,book=p['book'],side=p['side'],fill=p['fill'],ready=p['ready'],exit=p['observed_exit'],cash=p['observed_signed_cash'],reference=int(p['requests']['reference'][0]),reference_cash=ref['cash'],reference_known=ref['known'])
        rec[i]=r
        if r['book'] in (1,2) and r['fill']<r['exit']<r['ready']<len(q):
            close=int(q['b'][r['exit']]-q['a'][r['fill']]-2 if r['side']==0 else q['b'][r['fill']]-q['a'][r['exit']]-2)
            if close==r['cash']:out.db.execute('INSERT INTO path_index VALUES(?,?,?,?,?)',(r['book'],r['side'],r['ready'],identity[0],r['cash']))
    out.flush();out.db.commit()
    # Bounded path processing, independent original sequence/capital heads.
    frontier=SimpleNamespace(q=q,month=month,records=Records(rec),lane_map=[])
    seq=SequenceReceiver(frontier,np.asarray(fills,'i4'),exits)
    cap=CapitalReceiver.__new__(CapitalReceiver);cap.seq=seq;cap.q=q;cap.bank=CapitalBank(month)
    f=np.repeat(np.asarray(fills,'i4'),2);cap.account=ActualChain(q,f,np.ascontiguousarray(orders[:len(f)]),month,complete_journal=True)
    cap.hist=histories(out,root);cap.lanes={};cap.cache={}
    payload=out.map('derived_paths');membership=out.map('derived_lane_membership')
    # Calculate each unique path exactly once, including its source labels.
    for (key,origin,identity),_ in lane.items():
        i=lookup[identity];membership[(key,origin,identity)]=i
        if i in payload:continue
        v=cap.packet(i);p=v['p'];r=rec[i]
        d=dict(identity=np.array(identity,'i8'),ordinals=p['j'],entry=v['A'],exit=v['X'],signed_close=p['signed_close'],signed_hold=p['signed_hold'],known=p['known'],entry_known=v['entry_known'],entry_signed=v['entry_signed'])
        d.update({f'capital_{k}':a for k,a in v['forecast'].items() if a is not None})
        d.update({f'seq_{k}':a for k,a in p['forecast'].items()})
        if v['context'] is not None:d.update({f'chain_{k}':a for k,a in v['context'].items() if isinstance(a,np.ndarray)})
        payload[i]=d
        cap.cache.clear();seq.cache.clear()
    out.flush();out.db.commit()
    return dict(records=len(rec),paths=len(payload),memberships=len(membership))

def early(source,root,q,month,cut,batch):
    from early_exit_family_connection import Family
    from lifecycle_ordinary_consumers import LANES
    fam=Family();source_rows=source.map('early-records');it=iter(source_rows.values())
    files=[];n=0;qhash=hashlib.sha256(memoryview(q)).hexdigest()
    while True:
        rows=list(islice(it,batch))
        if not rows:break
        d=dict(meta=np.asarray([r[0] for r in rows],'i8').reshape(-1,11),x=np.asarray([r[1] for r in rows],'f4').reshape(-1,58),p=np.asarray([r[2] for r in rows],'f4').reshape(-1,8),y=np.asarray([r[3] for r in rows],'f4').reshape(-1,6),quote_rows=len(q),frontier=cut,month=month,frontier_ms=int(q['t'][cut]),quote_hash=qhash,complete_month=False)
        data=fam.capture(d,q);data.update({'reference_'+k:v for k,v in fam.frozen(month,data['early_x']).items()})
        p=root/f'early_{len(files):06}.npz';tmp=p.with_suffix('.tmp.npz');np.savez_compressed(tmp,**data);tmp.replace(p)
        with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
        files.append({'name':p.name,'rows':len(rows),'sha256':sha});n+=len(rows)
    assert n==len(source_rows)
    return dict(events=n,files=files,lane_memberships=sum(len(source.map(f'early-lane:{k}')) for k in LANES))

def export(source_path,root,q,month,cut,orders,fills,batch=512):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    source=EvidenceStore(source_path,create=False);out=EvidenceStore(root/'derived.sqlite')
    e=early(source,root,q,month,cut,batch)
    a=account(source,out,q,month,cut,orders,fills,root)
    out.commit(cut)
    result=dict(early=e,account=a,archive=out.finish(),month=month,cut=cut,batch=batch,fit_called=False,authority_changed=False)
    (root/'manifest.json').write_text(json.dumps(result,indent=2))
    source.close();out.close()
    return result
