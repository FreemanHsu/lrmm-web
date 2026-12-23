"""Independent atlas, projection and receipt checks. No browser or service imports."""
import base64
import json
import math
import re
from pathlib import Path


def group_name(value):
    if not re.fullmatch(r'walking(?:[1-9][0-9]*)?',value):
        raise ValueError('walking group required')
    return value


def zone(name):
    z = json.loads((Path(__file__).resolve().parents[4]/'server/internal/maps/atlas.json').read_bytes())['zones'][name]
    raw = base64.b64decode(z['ground'],validate=True)
    assert len(raw)==8192
    ground = {(x,y) for x in range(256) for y in range(256) if raw[32*x+y//8] & (1<<(y%8))}
    gates = {tuple(c) for portal in z['portals'] for c in portal['cells']}
    assert ground.isdisjoint(gates)
    return ground,gates


def adjacent(terrain,start):
    ground,gates = terrain
    x,y = start
    assert (x,y) in ground
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            if not (dx or dy):
                continue
            if dx and dy and ((x+dx,y) not in ground or (x,y+dy) not in ground):
                continue
            end = (x+dx,y+dy)
            if end in ground or end in gates:
                yield end


def followers(terrain,hero):
    cells = [c for c in adjacent(terrain,hero) if c in terrain[0]]
    return [cells[(slot*max(1,len(cells)//3))%len(cells)] for slot in range(3)]


def project(cell):
    x,y = cell
    return ((x+y+1)*32,(y-x+1)*16)


def check_frame(frame,terrain):
    path = frame['path']
    assert tuple(path[0]) in terrain[0] and len(path)<=5
    for a,b in zip(path,path[1:]):
        assert tuple(b) in adjacent(terrain,a)
    dt = max(0,frame['dt'])
    t = min(1.4,dt/125,len(path)-1)
    index = int(t)
    a,b = project(path[index]),project(path[min(index+1,len(path)-1)])
    blend = max(0,1-dt/100)
    assert math.hypot(*frame['offset'])<=96.001
    for j in range(2):
        pos = frame['pos'][j]
        expect = a[j]+(b[j]-a[j])*(t-index)+blend*frame['offset'][j]
        assert abs(pos-expect)<0.01
        assert abs(pos-frame['camera'][j]-frame['size'][j]/2)<=0.501
    return math.dist(project(path[0]),frame['pos'])


def examine(frames,terrain,start,end):
    assert frames and all(f['map']=='057' for f in frames)
    errors = [check_frame(f,terrain) for f in frames]
    cells = []
    for f in frames:
        cell = tuple(f['path'][0])
        if not cells or cells[-1]!=cell:
            cells.append(cell)
    assert cells[0]==start and cells[-1]==end and errors[-1]<0.01
    assert not frames[-1]['moving'] and any(f['moving'] for f in frames)
    assert all(b in adjacent(terrain,a) for a,b in zip(cells,cells[1:]))
    assert max(errors)>1
    return dict(cells=cells,frames=len(frames),max_distance_px=round(max(errors),3),
                max_offset_px=round(max(math.hypot(*f['offset']) for f in frames),3),
                intermediate=sum(d>0.01 for d in errors))


def scroll_check(old,new,ack,rows):
    a,b = old['world'],new['world']
    assert old['epoch']==new['epoch'] and new['entry_generation']==old['entry_generation']+1
    assert a['map']=='003' and b['map']=='057' and not b['motion']['moving']
    assert b['player']['cell']==[91,110] and b['player']['entry_layer']==254
    assert a['player']['id']==b['player']['id'] and a['player']['gold']==b['player']['gold']
    assert ack['version']==a['game']['version']+1==b['game']['version']
    assert ack['replayed'] and ack['result']=='已返回马吉利塔'
    item, = [v for v in a['game']['bag'] if v['kind']==431]
    assert item['qty']==1 and item['bound']
    assert b['game']['bag']==[v for v in a['game']['bag'] if v!=item]
    assert len(rows)==1
    row, = rows
    assert (row['request_id'],row['result'],row['version'])==(ack['request_id'],ack['result'],ack['version'])
    assert row['item_id']==item['id'] and row['after'] is None
    prior = row['before']
    assert prior['place']=='bag' and all(prior[k]==item[k] for k in ('id','kind','bound','qty','slot'))
