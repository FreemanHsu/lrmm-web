"""逐图复核客户端同名资源。仅输出摘要、差异计数与分段名称。"""
import csv,io,json,struct,sys
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'c'))
from snapshot import RawExt, IMAGE, digest
LAB=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/map')
def segments(data):
    w,h=struct.unpack_from('<2I',data,9)
    i=21+5*w*h
    parts=[data[:21],data[21:i]]
    for size in (16,34):
        j=i+4+size*struct.unpack_from('<I',data,i)[0]
        parts.append(data[i:j]);i=j
    j=i+1+10*data[i]
    assert j<=len(data)
    return parts+[data[i:j],data[j:]]
def run():
    with (HERE.parent/'c/maps.csv').open() as f:
        maps={r['id']:r for r in csv.DictReader(f)}
    pins={}
    for n in ('map-registered-regions','map-frontier'):
        for k,v in json.loads((ROOT/'tools'/(n+'.json')).read_text())['maps'].items():
            pins[f'{int(k):03}']=v['sha256']
    clients={p.stem:p for p in LAB.iterdir() if p.suffix.lower()=='.xmp'}
    fs=RawExt(IMAGE)
    buf=io.StringIO()
    output=csv.writer(buf,delimiter='\t',lineterminator='\n')
    output.writerow('id configured status client_sha256 web_pin changed_segments flag_bit0 attr other_grid'.split())
    counts=Counter()
    for k in sorted(maps.keys()|clients.keys()):
        row=maps.get(k,{})
        client=clients[k].read_bytes() if k in clients else None
        sha=digest(client) if client else ''
        web='-' if k not in pins else 'match' if sha==pins[k] else 'different'
        diff=[]
        grid=['']*3
        if not client or not row:
            diff=['client_only' if client else 'server_only']
        elif sha!=row['sha256']:
            old=fs.load(row['source'][5:])
            assert digest(old)==row['sha256']
            a,b=segments(old),segments(client)
            diff=[part for part,x,y in zip('header cells objects16 objects34 layers tail'.split(),a,b) if x!=y]
            if len(a[1])==len(b[1]):
                pairs=list(zip(struct.iter_unpack('<BHH',a[1]),struct.iter_unpack('<BHH',b[1])))
                grid=[sum(bool((x[0]^y[0])&1) for x,y in pairs),sum(x[1]!=y[1] for x,y in pairs),
                      sum((x[0]>>1,x[2])!=(y[0]>>1,y[2]) for x,y in pairs)]
        status='excluded' if row.get('configured')!='1' else 'verified' if not diff else 'partial'
        counts[status]+=1
        output.writerow([k,row.get('configured',0),status,sha,web,','.join(diff),*grid])
    fs.f.close()
    out=HERE/'client-maps.tsv'
    if '--write' in sys.argv:out.write_text(buf.getvalue())
    assert out.read_text()==buf.getvalue()
    print('client',len(clients),'union',counts)
if __name__=='__main__':run()
