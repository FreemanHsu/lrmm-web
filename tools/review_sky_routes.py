"""Sky City evidence only. Never used to authorize travel, rewards or progress."""
import argparse
from collections import defaultdict
import csv
import io
import json
from pathlib import Path
import sys


BASE=Path(__file__).resolve().parents[1]
S0=BASE/'research/s0'
OUT=BASE/'docs/evidence/client-phase-9/sky-statues.tsv'
FLOORS=set(range(103,111))
PIECES=(8622,8625,8628,8631,8783,8786,8789,8792)


def need(ok,message):
    if not ok:
        raise ValueError(message)


def table(path):
    with (S0/path).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream,delimiter='\t' if path.endswith('.tsv') else ','))


def moves(calls):
    dest=defaultdict(list)
    for r in calls:
        if r['api']=='MoveZone' and r['function'].startswith(('D084.','D085.','D105.')):
            owner,zone,layer=r['args'].split(',')
            need(owner=='%cnum' and layer=='254','recipient or layer')
            dest[r['function']].append(int(zone))
    for n in range(8):
        need(sorted(dest[f'D084.0.{n+2}'])==sorted(FLOORS-{103+n}),'floor menu')
    need(sum(map(len,dest.values()))==56+128+64,'unexpected moves')
    return dest


def pairs(npcs,calls):
    dest=moves(calls)
    byfn={}
    for npc in npcs:
        for fn in npc['functions'].split(','):
            if fn.startswith(('D085.','D105.')):
                need(fn not in byfn and npc['zone'] and npc['type']=='51','ambiguous placement')
                byfn[fn]=npc
    need(len(byfn)==192,'missing return statue')
    result=[]
    for floor in range(8):
        for family in range(8):
            fn='D085.0.'+str(family*16+floor+1)
            back='D085.0.'+str(family*16+floor+9)
            a,b=byfn[fn],byfn[back]
            z,h=int(a['zone']),int(b['zone'])
            need(z==103+floor and h not in FLOORS and dest[fn]==[h] and dest[back]==[z]
                 and a['name']==b['name'],'D085 direction')
            alt=''
            if family>=4:
                other='D105.0.'+str((family-4)*16+floor+1)
                reverse='D105.0.'+str((family-4)*16+floor+9)
                need(byfn[other]==a and byfn[reverse]==b and dest[other]==[h]
                     and dest[reverse]==[103],'D105 direction')
                alt=dest[reverse][0]
            result.append((a,b,alt,PIECES[family]))
    need(len({b['zone'] for _,b,_,_ in result})==64,'duplicate branch map')
    return result


def monsters():
    drops={r['idx']:{i for _,i,weight,count in json.loads(r['drops']) if weight>0 and count>0}
           for r in table('c/mobitem.csv')}
    actors,items=defaultdict(set),defaultdict(set)
    for row in table('c/mob.csv'):
        for _,zone,_,rate,*_ in json.loads(row['spawns']):
            if zone and rate>0:
                actors[zone].add(row['monster_type'])
                for item in drops.get(row['mobitem_idx'],set()) & set(PIECES):
                    items[item].add(zone)
    return actors,items


def report():
    npc=table('d/npcs.tsv')
    routes=pairs(npc,table('d/calls.tsv'))
    zones={int(r['idx']):r for r in table('c/zone.csv')}
    maps={int(r['id']):r for r in table('c/maps.csv') if r['configured']=='1'}
    pins={int(r['id']):r for r in table('h/client-maps.tsv') if r['configured']=='1'}
    actors,items=monsters()
    buf=io.StringIO()
    out=csv.writer(buf,delimiter='\t',lineterminator='\n')
    out.writerow('本层 石像 出发NPC 坐标 支图 支图名 返程NPC 返程坐标 D085返图 D105返图 碰撞差格 其他差异 正出现率物种 该系碎片候选'.split())
    for a,b,alt,piece in routes:
        z,h=int(a['zone']),int(b['zone'])
        for i in (z,h):
            zone,m=zones[i],maps[i]
            need(zone['restriction']=='4' and zone['revive_zone_layernum']=='254'
                 and '254' in json.loads(m['layers']) and not json.loads(m['exits']),'configuration')
        p=pins[h]
        need(pins[z]['client_sha256']==maps[z]['sha256'] and not actors[z] and actors[h],'floor evidence')
        same=p['client_sha256']==maps[h]['sha256']
        need(same==(p['status']=='verified'),'client comparison')
        extra=','.join(k for k in p['changed_segments'].split(',') if k!='cells')
        out.writerow([z,a['name'],a['id'],a['x']+','+a['y'],f'{h:03}',zones[h]['name'],b['id'],
                      b['x']+','+b['y'],z,alt or '—',0 if same else int(p['flag_bit0']),
                      extra or '—',len(actors[h]),piece if h in items[piece] else '—'])
    return buf.getvalue()


def distances(grid, starts, x, y):
    # Daily service goals use 4 cells. A stationary contact uses 16.
    best={}
    for u in range(max(0,x-16),min(256,x+17)):
        for v in range(max(0,y-16),min(256,y+17)):
            component=grid.cc[u*256+v]
            if component>=0:
                d=max(abs(u-x),abs(v-y))
                best[component]=min(best.get(component,17),d)
    return [best.get(grid.cc[i],17) for i in starts if grid.cc[i]>=0]


def raw_paths(client):
    """Verify same-cell movement on both raw maps. Does not model combat."""
    sys.path.insert(0,str(S0/'c'))
    from maps import Grid
    from snapshot import RawExt, IMAGE, digest
    fs=RawExt(IMAGE)
    maps={int(r['id']):r for r in table('c/maps.csv') if r['configured']=='1'}
    pins={int(r['id']):r for r in table('h/client-maps.tsv') if r['configured']=='1'}
    placements=defaultdict(list)
    for r in table('c/npc.csv'):
        placements[int(r['birth_zone_idx'])].append((int(r['birth_zone_x']),int(r['birth_zone_y'])))
    targets=defaultdict(list)
    for a,b,_,_ in pairs(table('d/npcs.tsv'),table('d/calls.tsv')):
        for n in (a,b):
            targets[int(n['zone'])].append((int(n['x']),int(n['y'])))
    results=[]
    try:
        for z,points in sorted(targets.items()):
            old=fs.load(maps[z]['source'][5:])
            current=(client/'data/map'/f'{z:03}.xmp').read_bytes()
            need(digest(old)==maps[z]['sha256'] and digest(current)==pins[z]['client_sha256'],'map digest')
            g,h=Grid(old),Grid(current)
            need(g.w==g.h==h.w==h.h==256,'map size')
            for x,y in placements[z]:
                for dx in (-1,0,1):
                    for dy in (-1,0,1):
                        if 0<=x+dx<256 and 0<=y+dy<256:
                            g.open[(x+dx)*256+y+dy]=0
            g.open=bytearray(a==b==1 for a,b in zip(g.open,h.open))
            g.components()
            starts=g.layer(254)
            common=starts & h.layer(254)
            for x,y in points:
                ds=distances(g,common,x,y)
                results.append((z,len(starts),len(common),len(ds),
                                sum(d<=4 for d in ds),sum(d<=16 for d in ds),
                                min(ds,default=17),max(ds,default=17)))
    finally:
        fs.f.close()
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    content=report()
    if args.check:
        need(OUT.read_bytes()==content.encode(),'stale sky table')
        print('64 statue pairs, two script variants, static only')
    else:
        sys.stdout.write(content)
    if args.client_root:
        results=raw_paths(args.client_root)
        for group in (True,False):
            subset=[r for r in results if (r[0] in FLOORS)==group]
            print('floors' if group else 'branches',len(subset),
                  'landings per destination',tuple(map(sum,zip(*(r[1:6] for r in subset)))),
                  '4 cells',sum(r[4]>0 for r in subset),
                  '16 cells',sum(r[5]>0 for r in subset),
                  'distance range',min(r[6] for r in subset),max(r[7] for r in subset),
                  'partial',sorted({r[0] for r in subset if r[5]!=r[1]}))
