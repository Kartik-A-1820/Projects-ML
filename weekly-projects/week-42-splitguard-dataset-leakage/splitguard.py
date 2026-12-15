import argparse, hashlib, json
from collections import defaultdict, Counter
from pathlib import Path
from PIL import Image, ImageOps

def fingerprint(path):
    with Image.open(path) as im:
        p=list(ImageOps.exif_transpose(im).convert('L').resize((9,8)).tobytes())
    return sum((p[y*9+x]>p[y*9+x+1])<< (y*8+x) for y in range(8) for x in range(8))

def pairs(hashes, radius):
    if not 0<=radius<64: raise ValueError('radius must be 0..63')
    buckets=defaultdict(list); edges=[]; comparisons=0
    for i,h in enumerate(hashes):
        candidates=set(); keys=[]
        for j in range(radius+1):
            a=j*64//(radius+1); b=(j+1)*64//(radius+1)
            k=(j,(h>>a)&((1<<(b-a))-1)); keys.append(k); candidates.update(buckets[k])
        for k in sorted(candidates):
            comparisons+=1
            if (h^hashes[k]).bit_count()<=radius: edges.append((k,i))
        for k in keys: buckets[k].append(i)
    return edges,comparisons

def audit(rows, radius=4):
    if not isinstance(rows,list) or any(not isinstance(r,dict) or any(not isinstance(r.get(k),str) or not r[k] for k in ('id','path','label')) for r in rows): raise ValueError('invalid manifest')
    rows=sorted((dict(r) for r in rows),key=lambda r:r['id']); ids=[r['id'] for r in rows]
    if len(set(ids))!=len(ids): raise ValueError('duplicate IDs')
    hashes=[fingerprint(r['path']) for r in rows]; edges,n=pairs(hashes,radius)
    parent=list(range(len(rows)))
    def root(i):
        while parent[i]!=i: parent[i]=parent[parent[i]]; i=parent[i]
        return i
    def union(i,j): parent[root(j)]=root(i)
    seen={}; parents={}
    for i,r in enumerate(rows):
        digest=hashlib.sha256(Path(r['path']).read_bytes()).hexdigest(); r['sha256']=digest
        if digest in seen: union(seen[digest],i)
        seen[digest]=i
        if r.get('parent'):
            if r['parent'] in parents: union(parents[r['parent']],i)
            parents[r['parent']]=i
    for i,j in edges: union(i,j)
    groups=defaultdict(list)
    for i in range(len(rows)): groups[root(i)].append(i)
    totals=Counter(r['label'] for r in rows); counts=defaultdict(Counter); ratios={'train':.8,'val':.1,'test':.1}
    for g in sorted(groups.values(),key=lambda g:(-len(g),ids[g[0]])):
        labels={rows[i]['label'] for i in g}
        if len(labels)>1: split='quarantine'
        else:
            label=next(iter(labels)); split=max(ratios,key=lambda s: ratios[s]*totals[label]-counts[s][label]); counts[split][label]+=len(g)
        for i in g: rows[i].update(split=split,group=ids[g[0]],dhash=f'{hashes[i]:016x}')
    assert all(rows[i]['split']==rows[j]['split'] for i,j in edges)
    return {'manifest_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),'radius':radius,'rows':rows,'candidate_count':n,'near_edges':len(edges),'quarantined':sum(r['split']=='quarantine' for r in rows)}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('manifest'); p.add_argument('output'); p.add_argument('--radius',type=int,default=4); a=p.parse_args()
    result=audit(json.loads(Path(a.manifest).read_text()),a.radius)
    Path(a.output).write_text(json.dumps(result,indent=2,sort_keys=True))
