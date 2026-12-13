"""Resolve candidate IDs for nonliteral quest sites in the four pinned 1707 chunks."""
import argparse
import csv
from check import index
from scan import HERE, Lua51Reader, LOG, debug, digest, table


def generate():
    files = index('scripts')
    quests = index('quests')
    with (HERE/'calls.tsv').open() as src:
        dynamic = [r for r in csv.DictReader(src,delimiter='\t')
                   if r['api'] in LOG and not r['args'].split(',')[-1].isdigit()]
    result = []
    for fid in sorted({r['function'].split('.')[0] for r in dynamic}):
        file = files[fid]
        path = file['source'].removeprefix('SNAP:')
        data = debug(f'cat "{path}"')
        assert digest(data)==file['sha256']
        root = Lua51Reader(data).prototype()
        fields = {}
        for pc,w in enumerate(root['code'],1):
            op,b,c = w&63, w>>23, (w>>14)&511
            if op==9 and b>=256 and c>=256:
                field = root['constants'][b-256]
                if field in ('quest1id','quest2id','qidx'):
                    fields.setdefault(field,[]).append((pc,int(root['constants'][c-256])))
        for row in dynamic:
            if not row['function'].startswith(fid+'.'):
                continue
            fn = root['children'][int(row['function'].split('.')[-1])-1]
            code, k = fn['code'], fn['constants']
            pos = int(row['positions'])
            assert code[pos-1]&63==28
            param = row['args'].split(',')[-1]
            if fid=='D110':
                # EQ/LT are followed by JMP on the false path for A=0.
                assert pos==346 and row['api']=='StartQuest'
                for i in (336,339,344,349):
                    w = code[i-1]
                    assert w&63==5 and k[w>>14]=='req'
                for i in (337,340):
                    w=code[i-1]
                    assert w&63==24 and (w>>6)&255==0
                    jump=code[i]
                    assert jump&63==22 and i+2+(jump>>14)-131071==358
                lo,hi=k[(code[336]>>23)-256],k[((code[339]>>14)&511)-256]
                assert (lo,hi)==(100,106)
                for i,amount in ((345,8),(350,920)):
                    w=code[i-1]
                    assert w&63==12 and k[((w>>14)&511)-256]==amount
                candidates = list(range(int(lo)+9,int(hi)+8))
                source = 'PC336-346:100<req<106,req+8;PC347-352:switch=req+920'
            else:
                field = 'qidx' if param=='@qidxlocal' else param.split('.')[-1]
                at = 41 if param=='@qidxlocal' else pos-1
                w=code[at-1]
                assert w&63==6 and k[((w>>14)&511)-256]==field
                source = f'PC{at}:GETTABLE.{field}'
                if param=='@qidxlocal':
                    w=code[41]
                    assert w&63==8 and fn['upvalues'][w>>23]=='qidxlocal'
                    source += '->PC42:SETUPVAL.qidxlocal'
                source += ';root.SETTABLE@'+','.join(str(p) for p,_ in fields[field])
                candidates = [value for _,value in fields[field]]
            assert all(str(n) in quests and quests[str(n)]['line'] for n in candidates)
            result.append(dict(id=row['function']+'@'+str(pos),source=file['source'],trace=source,status='partial',
                               api=row['api'],candidates=','.join(map(str,candidates))))
    assert len({r['id'] for r in result})==len(dynamic)==22
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    rows=generate()
    path=HERE/'dynamic.tsv'
    if args.write:
        path.write_text(table(rows))
    assert path.read_text()==table(rows)
    print('OK dynamic_sites',len(rows),'candidate_ids',len({n for r in rows for n in r['candidates'].split(',')}))
