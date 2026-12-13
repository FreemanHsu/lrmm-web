"""Static four-neighbour gates, landing components and route witnesses."""
from collections import Counter, defaultdict
from snapshot import digest, ZS, unpack_from, struct
import json
import re

def around(i, w, h):
    if i >= h:
        yield i-h
    if i < (w-1)*h:
        yield i+h
    if i % h:
        yield i-1
    if i % h != h-1:
        yield i+1

def bounds(points):
    xs, ys = zip(*points)
    return [min(xs),max(xs),min(ys),max(ys)]


class Grid:
    def __init__(self, raw):
        self.w, self.h = w,h = unpack_from('<II',raw,9)
        end=21+5*w*h
        self.layers=defaultdict(list)
        p=end
        for size in (16,34):
            p+=4+size*unpack_from('<I',raw,p)[0]
        for i in range(raw[p]):
            k,x,X,y,Y=unpack_from('<5h',raw,p+1+10*i)
            assert 0<=x<=X<w and 0<=y<=Y<h
            self.layers[k].append([x,X,y,Y])
        self.attrs=defaultdict(list)
        self.open=bytearray(w*h)
        for i,(flag,a) in enumerate(struct.iter_unpack('<BHxx',raw[21:end])):
            if a:
                self.attrs[a].append(i)
            if not flag & 1:
                self.open[i]=1 if a<100 else 2

    def layer(self, k):
        return {x*self.h+y for a,b,c,d in self.layers.get(k,[])
                for x in range(a,b+1) for y in range(c,d+1)}

    def components(self):
        self.cc=[-1]*len(self.open)
        for a,flag in enumerate(self.open):
            if flag!=1 or self.cc[a]!=-1:
                continue
            self.cc[a]=a
            todo=[a]
            for i in todo:
                for j in around(i,self.w,self.h):
                    if self.open[j]==1 and self.cc[j]==-1:
                        self.cc[j]=a
                        todo.append(j)

    def entrances(self, a):
        return {i:{self.cc[j] for j in around(i,self.w,self.h) if self.cc[j]>=0}
                for i in self.attrs.get(a,[]) if self.open[i]}

    def shortest(self, start, target):
        todo=[start]
        parent={start:None}
        for i in todo:
            if i==target:
                path=[]
                while i is not None:
                    path.append(list(divmod(i,self.h)))
                    i=parent[i]
                return path[::-1]
            for j in around(i,self.w,self.h):
                if j not in parent and (j==target or self.open[j]==1):
                    parent[j]=i
                    todo.append(j)
        raise ValueError('inaccessible pin')


def reachable(graph, origin):
    seen={origin}
    todo=[origin]
    for a in todo:
        for b in sorted(graph.get(a,())):
            if b not in seen:
                todo.append(b)
                seen.add(b)
    return seen


def inspect(fs, tables, root):
    zones={r['idx']:r for r in tables['zone']}
    cfg=list(map(int,fs.load(ZS+'myzone.cfg').split()))
    assert len(set(cfg))==len(cfg) and set(cfg)==set(zones)
    resources={int(n[:-4]):n for n in fs.names(ZS+'map/')}
    pins={}
    for n in ('map-registered-regions','map-frontier'):
        for k,v in json.loads((root/'tools'/(n+'.json')).read_text())['maps'].items():
            pins[int(k)]=v['sha256']
    rows=[tuple(r.values()) for r in tables['gate']]
    exits=defaultdict(set)
    arrivals=defaultdict(set)
    base=defaultdict(set)
    for _,a,s,b,d in rows:
        exits[a].add(s)
        arrivals[b].add(d)
        base[a].add(b)
    grids={}
    landing={}
    lips={}
    info={}
    layers={}
    for z in sorted(set(zones)|set(resources)):
        key=f'{z:03}'
        name=resources.get(z,key+'.xmp')
        record=info[z]=dict(id=key,source='SNAP:'+ZS+'map/'+name,
                            status='verified' if z in zones else 'excluded',
                            configured=int(z in zones),name=zones.get(z,{}).get('name',''))
        if z not in resources:
            record.update(status='unknown',reason='missing_xmp')
            continue
        raw=fs.load(ZS+'map/'+name)
        g=Grid(raw)
        layers[z]=g.layers
        pin='unlisted' if z not in pins else 'same' if digest(raw)==pins[z] else 'different'
        record.update(sha256=digest(raw),web_registry=pin,width=g.w,height=g.h,
                      layers=dict(g.layers),extra_attrs=sorted(k for k in g.attrs if k>=100 and k not in exits[z]),
                      exits=sorted(exits[z]),arrivals=sorted(arrivals[z]))
        if z not in zones:
            record.update(reason='resource_only')
            continue
        if pin=='different':
            record.update(status='partial',reason='registry_mismatch')
        if z not in exits and z not in arrivals:
            continue
        g.components()
        if z in (57,3,6,23):
            grids[z]=g
        for k in exits[z]:
            cells=g.attrs.get(k,[])
            lip=g.entrances(k)
            lips[z,k]=(bounds(divmod(i,g.h) for i in cells) if cells else [],len(cells),
                       sum(bool(v) for v in lip.values()),sorted(set().union(*lip.values())))
        for k in arrivals[z]:
            cells=g.layer(k)
            cc=Counter(g.cc[i] for i in cells if g.cc[i]>=0)
            landing[z,k]=(bounds(divmod(i,g.h) for i in cells) if cells else [],len(cells),
                          sum(cc.values()),sorted(cc))
    spawn=91*256+110
    home=grids[57]
    assert home.cc[spawn]>=0 and spawn in home.layer(254)
    sample=dict(zone=57,width=home.w,height=home.h,spawn=[91,110],layer=254,
                bounds=home.layers[254][0],cells=[list(divmod(i,home.h)) for i in sorted(home.layer(254)) if home.open[i]==1],
                source=info[57]['source'],sha256=info[57]['sha256'])
    graph=defaultdict(set)
    edges=[]
    counts=Counter((a,s) for _,a,s,_,_ in rows)
    for off,a,s,b,d in rows:
        src,n,usable,left=lips.get((a,s),([],0,0,[]))
        dst,m,free,right=landing.get((b,d),([],0,0,[]))
        issues=[]
        if not left:
            issues.append('no_exit')
        if not right:
            issues.append('no_landing')
        if len(right)>1:
            issues.append('split_landing')
        if counts[a,s]!=1:
            issues.append('ambiguous_source')
        reverse=[o for o,x,y,u,v in rows if (x,y,u,v)==(b,d,a,s)]
        if not reverse:
            issues.append('no_exact_reverse')
        for i in left:
            graph[a,i].update((b,j) for j in right)
        edges.append(dict(id=f'gate:{off}',source=f'SNAP:/var/lib/mysql/S_Data/s_gate.MYD@{off}',
            status='partial' if issues else 'verified',origin=a,attr=s,destination=b,layer=d,
            exit_bounds=src,exit_cells=n,lip_cells=usable,exit_components=left,
            arrival_bounds=dst,arrival_cells=m,open_cells=free,arrival_components=right,
            reverse_offsets=reverse,reverse_map=int(a in base[b]),issues=issues))
    start=(57,home.cc[spawn])
    reached=reachable(graph,start)
    back=defaultdict(set)
    for a,targets in graph.items():
        for b in targets:
            back[b].add(a)
    returns=reachable(back,start)
    direct=reachable(base,57)
    for z,r in info.items():
        r.update(gate_reached=int(z in direct),walk_reached=int(any(x==z for x,_ in reached)),
                 round_trip=int(any(x==z for x,_ in reached & returns)))
    for e in edges:
        a=e['origin']
        e['from_spawn']=int(any((a,i) in reached for i in e['exit_components']) and e['open_cells']>0)
        if e['issues'] and a in zones:
            info[a]['status']='partial'
    js=(root/'web/daily-route.js').read_text()
    routes={tuple(map(int,key.split(':'))):json.loads(vals) for key,vals in
            re.findall(r"'(\d{3}:\d{3})':(\[.*?\])[,]?$",js,re.M)}
    checked=[]
    for (a,b),(s,src,d,dst,pin) in routes.items():
        edge,=[e for e in edges if (e['origin'],e['attr'],e['destination'],e['layer'])==(a,s,b,d)]
        assert edge['exit_bounds']==src and edge['arrival_bounds']==dst and not edge['issues']
        checked.append(edge['id'])
    assert len(checked)==80
    order=[57,3,6,23,6,3,57]
    trace=[]
    starts={spawn}
    for a,b in zip(order,order[1:]):
        s,_,d,_,pin=routes[a,b]
        g=grids[a]
        target=pin[0]*g.h+pin[1]
        assert starts and all(g.cc[i] in g.entrances(s)[target] for i in starts)
        path=g.shortest(min(starts),target)
        starts={i for i in grids[b].layer(d) if grids[b].open[i]==1}
        assert starts
        trace.append(dict(origin=a,destination=b,attr=s,layer=d,pin=pin,
                          walk_steps=len(path)-1,path=path,open_arrivals=len(starts)))
    assert all(home.cc[i]==home.cc[spawn] for i in starts)
    return list(info.values()),edges,layers,sample,dict(web_gates=checked,legs=trace,
        home_path=home.shortest(min(starts),spawn))
