import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance
from splitguard import audit, pairs, fingerprint

def run(directory):
    d=Path(directory); d.mkdir(parents=True,exist_ok=True)
    rows=[]
    for name,number,parent,page in [('a','1001','A',1),('b','1002','B',1),('a2','1001','A',2),('c','2001','C',1)]:
        im=Image.new('L',(640,800),255); draw=ImageDraw.Draw(im)
        draw.text((40,40),f'INVOICE {number} PAGE {page}',fill=0)
        for y in range(160,650,50):
            draw.line((40,y,600,y),fill=0,width=2); draw.text((50,y+8),f'ITEM {y}   10.00',fill=0)
        if page==2 or name=='c': draw.rectangle((350,650,590,750),fill=0)
        path=d/f'{name}.png'; im.save(path); rows.append(dict(id=name,path=str(path),label='invoice',parent=parent))
    with Image.open(d/'a.png') as im: ImageEnhance.Contrast(im.rotate(1,fillcolor=255)).enhance(.8).save(d/'rescan.png')
    rows.append(dict(id='rescan',path=str(d/'rescan.png'),label='invoice',parent='A'))
    h=[fingerprint(r['path']) for r in rows]; edges=set(pairs(h,4)[0]); oracle={(i,j) for j in range(len(h)) for i in range(j) if (h[i]^h[j]).bit_count()<=4}
    known={(0,4)}; result=audit(rows); groups={r['id']:r['group'] for r in result['rows']}
    false=[(a['id'],b['id']) for i,a in enumerate(rows) for b in rows[i+1:] if a['parent']!=b['parent'] and groups[a['id']]==groups[b['id']]]
    return dict(oracle_equal=edges==oracle,known_rescan_recall=len(edges&known),false_groupings=false,groups=groups,edges=sorted(edges),parent_integrity=len({groups[x] for x in ('a','a2','rescan')})==1)
if __name__=='__main__': print(json.dumps(run('invoice-fixture'),indent=2))
