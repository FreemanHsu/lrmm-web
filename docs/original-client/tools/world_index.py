"""Build offline 1707 world reference tables. Only game data and reviewed text inputs."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import struct


def verify(value, what):
    if not value:
        raise ValueError(what)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--client', required=True, type=Path, help='1707 game root')
    ap.add_argument('--base', required=True, type=Path, help='main 4de48598')
    ap.add_argument('--out', type=Path, help='explicit output directory, otherwise check sibling resources/')
    args = ap.parse_args()
    data = args.client.resolve() / 'data'
    base = args.base.resolve()
    out = args.out or Path(__file__).resolve().parents[1] / 'resources'
    if args.out:
        verify(not out.resolve().is_relative_to(args.client.resolve()), 'output inside source')
        out.mkdir(exist_ok=True, parents=True)

    def emit(name, header, rows):
        lines = [header.split()] + list(rows)
        for i, row in enumerate(lines):
            verify(len(row) == len(lines[0]), (name, i, row))
            verify(all(not re.search(r'[\x00-\x1f]', str(x)) for x in row), (name, i))
        payload = ''.join('\t'.join(map(str, r))+'\n' for r in lines).encode()
        dst = out / ('world-' + name + '.tsv')
        verify(not dst.is_symlink(), dst)
        if args.out:
            dst.write_bytes(payload)
        else:
            verify(dst.read_bytes() == payload, dst)
        print(dst.name, len(lines)-1, hashlib.sha256(payload).hexdigest()[:16])

    seen = {}
    def read(p):
        verify(not p.is_symlink(), p)
        b = p.read_bytes()
        label = ('client/' + str(p.relative_to(args.client.resolve())) if p.is_relative_to(args.client.resolve())
                 else 'main/' + str(p.relative_to(base)))
        seen[label] = (len(b), hashlib.sha256(b).hexdigest())
        return b

    table = bytes(json.loads(read(base/'gateway/cipher-table.json')))
    def sct(name):
        raw = read(data/'script'/(name+'.sct'))
        text = bytes(v ^ table[511-2*(i % 256)] ^ table[247] ^ table[500]
                     for i,v in enumerate(raw)).decode('gb18030')
        return [s.split('\t') for s in text.splitlines()]

    exe = read(data.parent/'MixMaster.exe')
    verify(hashlib.sha256(exe).hexdigest() == '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a', 'edition')
    messages = dict((int(r[0]), r[1]) for r in sct('gamemessage') if r[0] in ('382','383','384','385'))
    for i, word in [(382,'一般'),(383,'一般'),(384,'世界'),(385,'世界')]:
        verify(word+'任务' in messages[i], i)
    for n in (6,7,9,12,13,19,35,38,42,44,46):
        sct(f'h{n:03d}')
    quest = sct('QuestLog')
    verify(len(set(q[0] for q in quest)) == len(quest) == 228, 'quest rows')
    arts = []
    for path in sorted((data/'interface').glob('qu[0-9]*.an')):
        blob = read(path)
        *hdr,size = struct.unpack_from('<IhhHHI',blob)
        verify(hdr==[1,-152,-126,305,252] and len(blob)==size+16,path)
        qid = int(path.stem[2:])
        arts.append([qid,path.name,next((i for i,row in enumerate(quest,1) if int(row[0])==qid),'-'),*hdr,size])
    verify(len(arts)==251 and sum(r[2]!='-' for r in arts)==228,'quest art')
    emit('quest-art','id filename quest_line frames x y w h payload_bytes',arts)
    for x in [10,21]:
        verify(struct.unpack_from('<I',exe,0x5b72c+x*4)[0]=={10:0x45af24,21:0x45afa1}[x],x)
    counts = collections.Counter(q[2] for q in quest)
    links = {'1':'210/T558,T592','2':'251/T598,T615','3':'262/T631',
             '165':'300/T817','167':'300/T817', **{str(i):'383/T201' for i in [161,162,163]}}
    emit('quests','line id group category_E3 title same_title_count npc_crossref_E5',
         [(i,q,t,{'0':'世界','1':'一般'}[t],title,counts[title],links.get(q,'U'))
          for i,(q,t,title) in enumerate(quest,1)])

    verified = read(base/'tools/build_npc_assets.py').decode().split('VERIFIED = {',1)[1].split('\n}',1)[0]
    normal = set(map(int, re.findall(r"^    (\d+): \{",verified,re.M)))
    marked = set(map(int,re.findall(r'^    (\d+): \{',read(base/'tools/build_npc_assets.py').decode().split('MARKED_VERIFIED = {',1)[1].split('\n}',1)[0],re.M)))
    links = {210:'057/任务1/T558',251:'017/任务2/T598',262:'出生待查/任务3/T631',
             283:'057/免费旅行/T1075',281:'111/对话/T019',383:'130/奖励与旅行/T201',
             300:'113/通行咨询/T817',295:'文本候选/T014'}
    npcs = []
    for p in sorted((data/'script').glob('N[0-9]*.sct')):
        n = int(p.stem[1:])
        header,*body = sct(p.stem)
        ident,name,sprite,delay,raw,typ,count = header
        text = [r[0].strip() for r in body if r[0].strip()]
        flags = []
        if ident != str(n):
            flags.append('id' if ident.isdecimal() else 'format')
        menu = typ not in ('1','51')
        if len(text) != int(count)+int(menu):
            flags.append('text')
        npcs.append([p.stem,ident,name,sprite,delay,raw,typ,count,len(text),text[-1] if menu else '-',
                     ','.join(flags) or '-', 'normal' if n in normal else 'marked' if n in marked else '-',links.get(n,'U')])
    verify(len(npcs)==1596, 'npc files')
    emit('npcs','file header_id name sprite delay raw4 type body nonblank menu_text issue main_art_registry crossref_E5',npcs)

    def collect(folder, prefix, ext):
        items = {}
        for p in (data/folder).glob(prefix+'[0-9]*.'+ext):
            key = p.stem[len(prefix):]
            verify(len(key)==3 and key.isdecimal() and key not in items, p)
            items[key] = p
        return items

    labels = collect('script','','sct')
    mm = collect('map','mm','an')
    xmp = collect('map','','xmp')
    bg = collect('map','bg','ina')
    src = read(base/'tools/build_world.py').decode().split('MAPS = {',1)[1]
    web = set(re.findall(r"'(\d{3})': \{'label':", src))
    catalog = {f'{int(row[0]):03d}':[i]+row[1:] for i,row in enumerate(sct('map'),1)}
    verify((len(web),len(catalog),len(xmp),len(mm)) == (12,212,228,224), 'map inputs')
    maps,boxes,zones = [],[],[]
    attr = {}
    attrs = []
    for k in sorted(catalog.keys() | xmp.keys() | mm.keys() | labels.keys() | bg.keys()):
        a = ['-']*4
        if k in mm:
            b = read(mm[k])
            count,x,y,w,h,size = struct.unpack_from('<IhhHHI',b)
            verify(count==1 and len(b)==16+size,k)
            a = [x,y,w,h]
        values = ['-']*10
        if k in xmp:
            b = read(xmp[k])
            flag,_,_,w,h,t,s = struct.unpack_from('<B4I2H',b)
            off = 21 + w*h*5
            off += 4 + struct.unpack_from('<I',b,off)[0]*16
            num = struct.unpack_from('<I',b,off)[0]
            off += 4 + num*34
            size = b[off]
            for i in range(size):
                pos = off+1+i*10
                zones.append([k,i,pos,*struct.unpack_from('<5h',b,pos)])
            pos = off+1+size*10
            values = [flag,w,h,t,s,num,off,size,b[pos],len(b)-pos-1]
            candidates = collections.defaultdict(list)
            for index,(flags,tag,_) in enumerate(struct.iter_unpack('<BHH',b[21:21+w*h*5])):
                if 101<=tag<=32767:
                    candidates[tag].append((*divmod(index,h),flags))
            attr[k] = {}
            for tag,points in sorted(candidates.items()):
                attr[k][tag] = len(points)
                xs,ys,flags = zip(*points)
                visible = [(x,y) for x,y,f in points if not f&1]
                sample = ','.join(map(str,visible[0])) if visible else '-'
                attrs.append([k,tag,len(points),min(xs),max(xs),min(ys),max(ys),len(visible),sample])
        tips = sct(k) if k in labels else []
        for i,(l,t,r,b,name) in enumerate(tips,1):
            verify(0<=int(l)<int(r)<256 and 0<=int(t)<int(b)<256, k)
            boxes.append([k,i,l,t,r,b,name.rstrip()])
        maps.append([k,*catalog.get(k,['-']*8),*values,int(k in bg),*a,len(tips),int(k in web)])
    emit('maps','id line name world_x world_y col5 col6 col7 col8 xmp_flag w h tile secondary objects tail_offset regions bg_byte extra_bytes bg_ina mm_x mm_y mm_w mm_h tips main_MAPS', maps)
    emit('tips','map line left top right bottom label',boxes)
    emit('attributes','map attr cells xmin xmax ymin ymax bit0_clear first_bit0_clear',attrs)
    emit('regions','map index offset label xmin xmax ymin ymax',zones)
    part1 = json.loads(read(base/'docs/evidence/t924-map-frontier/source.json'))
    part2 = json.loads(read(base/'docs/evidence/t942-map014-source.json'))
    verify(part1['gate_source_sha256']==part2['gate_source_sha256'],'gate version')
    rows = {}
    for source,group in [('T924',part1['registered_outgoing']+part1['candidate_outgoing']),('T942',part2['gate_rows'])]:
        for offset,origin,mark,dest,layer in group:
            o,d = f'{origin:03d}', f'{dest:03d}'
            item = [o,mark,d,layer,attr[o][mark],','.join(str(z[1]) for z in zones if z[0]==d and z[3]==layer) or '-',int(d in web)]
            verify(rows.setdefault(offset,[*item,source])[:-1]==item,'gate overlap')
    emit('gates','offset_E5 from attr to layer source_cells_E3 target_regions_E3 target_main_MAPS evidence_E5',
         [[ix,*rows[ix]] for ix in sorted(rows)])
    verify(len(rows)==27 and sum(r[-2] for r in rows.values() if r[0] in web)==22,'gates')
    verify(len(zones)==2496 and len(boxes)==335,'rectangles')
    verify((len(normal),len(marked))==(41,2),'NPC profiles')
    emit('inputs','path bytes sha256',[[k,*seen[k]] for k in sorted(seen)])


if __name__ == '__main__':
    main()
