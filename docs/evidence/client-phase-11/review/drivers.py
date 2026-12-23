"""Cross-reference public assertions only. No matrix writer, accounts or run logs."""
from collections import Counter
import argparse
import csv
from hashlib import sha256
import io
from pathlib import Path
import re
from review import HERE, ROOT, expand, require

CODE=ROOT/'server/acceptance/client11'
aliases=dict(x.split(':') for x in """C:controls/main F:feedback/main D:desktop/run G:progression/verify P:party/main T:bands/team B:boundaries/run X:boundaries/contracts J:bands/journeys A:bands/extra M:bands/main Q:coverage/combat.go.in H:petchecks/main U:workshop/main S:storage/checks N:social/main R:competition/main E:entry/main Y:compat/peer O:coverage/maps Z:restart/verify V:calendarcheck/observe L:coverage/maps.js W:extension/play K:ledger I:performance/run""".split())

KINDS={'网页','局部','合成','边界','条件','邻项'}
EXTRA={
    'B53':('C389 C394 D419','数字键和面板火球另核单体目标及 15 MP'),
    'B63':('A74','自动甲壳另核宠物目标，未覆盖旧遮蔽效果'),
    'B91':('A74','自动甲壳不能替代手动宠技资格'),
    'W47':('V71','三颗声音宝珠交付时只查验'),
    'I85':('N138','仅对可弃且已授权的测试公会另验解散'),
}
HEAD=['id','name','case','flow','policy','kind','source_lines','observes','gap','next_test','matrix_expectation','scope']
PIN=['ref','path','line','sha256','source_excerpt']


def read(name):
    return list(csv.DictReader((HERE/name).read_text().splitlines(),delimiter='\t'))


def table(header,values):
    out=io.StringIO()
    w=csv.writer(out,delimiter='\t',lineterminator='\n')
    w.writerow(header)
    w.writerows(values)
    return out.getvalue()


def points():
    rows={}
    for line in (HERE/'drivers.txt').read_text().splitlines():
        if line.startswith('#'):
            continue
        ids,tier,refs,scope,gap,extra=line.split('|')
        require(tier in KINDS and all((refs,scope,gap,extra)),ids)
        for key in expand(ids):
            require(key not in rows,'重复 '+key)
            codes=refs.split()
            note=scope
            if key in EXTRA:
                other,desc=EXTRA[key]
                codes.extend(other.split())
                note+='。'+desc
            rows[key]=(tier,list(dict.fromkeys(codes)),note,gap,extra)
    return rows


def anchor(code):
    require(re.fullmatch('[A-Z][1-9][0-9]*',code) and code[0] in aliases,code)
    src=aliases[code[0]]
    path=CODE/(src if src.endswith(('.in','.js')) else src+'.py')
    require(path.resolve(strict=True)==path and CODE in path.parents,code)
    line=int(code[1:])
    text=path.read_text().splitlines()[line-1].strip()
    require(text and not text.startswith(('#','//')),code)
    return [code,str(path.relative_to(ROOT)),line,sha256(text.encode()).hexdigest(),' '.join(text.split())]


def build():
    mapping=points()
    base=read('review.tsv')
    require(len(base)==len(mapping)==352 and set(mapping)=={r['id'] for r in base},'S0 编号')
    require([(r['id'],r['name']) for r in base]==[(r['id'],r['name']) for r in read('../matrix/items.tsv')],'矩阵编号或名称')
    refs={name:anchor(name) for name in sorted({c for row in mapping.values() for c in row[1]})}
    rows=[]
    for r in base:
        key,name=r['id'],r['name']
        kind,codes,check,gap,more=mapping[key]
        boundary=r['policy'] in ('取消','延期')
        require(boundary==(kind=='边界'),'边界分拣 '+key)
        if r['publication'].startswith('skill:'):
            check+='。对应 '+r['publication']
            gap+='。'+r['expected'].split('。')[-1]
        if boundary:
            more+='。只观察入口、提示与无写入，不执行旧动作'
        links=' '.join(f'{refs[code][1]}#L{refs[code][2]}' for code in codes)
        rows.append([key,name,r['case'],r['flow'],r['policy'],kind,links,check,
                     name+'／'+gap,name+'／'+more,r['expected'],r['static_scope']])
    return table(HEAD,rows),table(PIN,refs.values()),Counter(row[5] for row in rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--refresh',action='store_true',help='review all line changes before accepting refreshed tables')
    ap.add_argument('--show')
    args=ap.parse_args()
    report,pins,counts=build()
    for file,data in [('driver-points.tsv',pins),('drivers.tsv',report)]:
        path=HERE/file
        require(not path.is_symlink(),file)
        if args.refresh:
            path.write_text(data)
        require(path.read_text()==data,file+' 变化，请先复核断言含义和行号')
    if args.show:
        row,=[r for r in read('drivers.tsv') if r['id']==args.show]
        for k,v in row.items():
            print(k,v)
        markers=points()[args.show][1]
        for code in markers:
            print(code,anchor(code)[-1])
    else:
        print('仅源码定位',sum(counts.values()),dict(counts))


if __name__=='__main__':
    main()
