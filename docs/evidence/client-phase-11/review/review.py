"""Recheck the public source index. Read only approved public files. Never write runs."""
import argparse
from collections import Counter
import csv
from datetime import date
from functools import lru_cache
import io
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
M = HERE.parent/'matrix'
ROOT = HERE.parents[3]
sys.path.insert(0, str(M))
import matrix as m

PRIOR = Counter(沿用=93, 变更=40, 重做=24, 局部=74, 待适配=46, 延期=72, 取消=3)
BOUNDARY = {'延期','取消'}
PIN = 'dbb26e58ac19911d1e1c29b91cf5a5d7e755633330520927130e30fd47ea54fa'
PUBLIC = HERE.parent.relative_to(ROOT)
FLAGS = {'I09','I10','V12','V13','W07','W08','V11','K24','I16','W27'}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def expand(spec):
    for token in spec.split(','):
        match = re.fullmatch(r'([BIKLWV])(\d{2,3})(?:-(\d{2,3}))?', token)
        require(match, '编号段格式')
        prefix, start, end = match.groups()
        require(int(end or start)>=int(start),'反向编号段')
        for n in range(int(start),int(end or start)+1):
            yield f'{prefix}{n:02d}'


@lru_cache(None)
def public(path):
    p = ROOT/path
    require(not Path(path).is_absolute() and '..' not in p.parts and p.resolve()==p and p.is_file(), '文件路径')
    return p.read_text(encoding='utf-8')


def locate(spec, test):
    path, anchor = spec.split('@')
    if path.startswith('w:'):
        path = 'web/'+path[2:]
    elif path.startswith(('c:', 's:')):
        path = ('server/acceptance/client11/' if path.startswith('c:') else 'server/internal/') + path[2:]
    elif test:
        path = 'tests/js/test_'+(path[1:] if path.startswith('!') else 'remake_'+path)+'.js'
    else:
        path = 'web/'+(path[1:] if path.startswith('!') else 'remake-'+path)+'.js'
    require(re.fullmatch(r'(?:web|tests/js|server/internal|server/acceptance/client11)/[a-zA-Z0-9_./-]+\.(?:js|py|go|go.in)',path),
            '只允许代码定位')
    ref = path+' @ '+anchor
    location(ref)
    return ref


def location(ref):
    path,anchor = ref.split(' @ ')
    src = public(path).splitlines()
    hits = [n for n,line in enumerate(src,1) if anchor in line]
    require(len(hits)==1 and anchor, '定位失效或歧义 '+ref)
    return f'{path}#L{hits[0]}'


def groups(lines):
    result = {}
    for line in lines:
        if not line or line.startswith('#'):
            continue
        spec, entry, code, probe, scope, action, evidence = line.split('|')
        require(all([entry,scope,action,evidence]),'空缺复核项')
        refs = locate(code,False),locate(probe,True)
        for key in expand(spec):
            require(key not in result,'重复编号 '+key)
            result[key] = (entry,*refs,scope,action,evidence)
    return result


def publication(old, book):
    if old.startswith('skill:'):
        skill, = [s for s in book['skills'] if s['Key']==old[6:]]
        return f"{old} {skill['Name']} MP {skill['MP']} 射程 {skill['Range']} 冷却 {skill['Cooldown']}ms"
    if old.startswith('quest:'):
        q, = [q for q in book['quests'] if q['id']==int(old[6:])]
        return f"{old} {q['title']} {q['map']} {q['npc']} 前置 {q['previous']} 材料 {q['materials']}"
    return '-'


def build(data):
    mapping = groups(public(str((HERE/'scope.txt').relative_to(ROOT))).splitlines())
    require(mapping.keys()=={r['id'] for r in data['items']} and len(mapping)==352,'映射差异')
    require(Counter(r['finding'] for r in data['items'])==PRIOR,'分拣差异')
    book = json.loads(public('server/content/v010.json'))
    require(book['id']==PIN,'版本漂移')
    rows = []
    for r in data['items']:
        key, kind = r['id'],r['finding']
        entry, code, probe, note, action, extra = mapping[key]
        if kind in BOUNDARY:
            action = '仅查入口、限制说明与无写。相邻已开放能力另验，不执行旧动作'
            common = '菜单、路由或动作白名单、无提交及前后版本、独立重登'
            risk = '逐项核边界'
        else:
            common = '动作、页面提交、受理、写入、事件、终态、独立重登'
            risk = ('查新版差异' if key in FLAGS else '缺同项证明' if kind=='待适配' else
                    '拆验已开和缺口' if kind=='局部' else '按现行规则复验')
        rows.append(dict(id=key,name=r['name'],batch=r['batch'],case=r['case'],flow=r['flow'],h=r['h'],
                         finding=kind,policy=r['policy'],focus=risk,entry=entry,source=r["source"],code=code,probe=probe,
                         publication=publication(r['old_ref'],book['catalog']),expected=r['expected'],
                         static_scope=note,real_action=r['name']+'。'+action,check=r['retest'],
                         evidence=common+'。'+extra))
    return rows


def render(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n',delimiter='\t')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def state(data):
    require((M/'runs').resolve()==M/'runs','记录目录不可链接')
    for path in (M/'runs').glob('*.json'):
        require(path.resolve()==path,'不读取链接')
    runs = list(m.read_runs(M))
    target = json.loads(public(str((M/'target.json').relative_to(ROOT))),object_pairs_hook=m.unique)
    records = m.evaluate(data,runs,target)
    return records,target


def gap(record):
    if record['result']!='待验':
        return record['result']
    if record['observations']=='-':
        return '无矩阵记录'
    return '有待验样本' if record['run']!='-' else '仅有其他版本或通道'


def report_path(name):
    path = Path(name)
    allowed = (path.is_relative_to(PUBLIC) and path.parts[len(PUBLIC.parts)] not in ('matrix','review')
               if len(path.parts)>len(PUBLIC.parts) else False)
    require((allowed or name=='server/acceptance/CLIENT-11.md') and path.suffix in {'.md','.tsv'} and
            '..' not in path.parts and str(path)==name,'仅限独立去敏报告')
    require(re.fullmatch(r'[A-Za-z0-9_./-]+',name) and not any(part.startswith('.') for part in path.parts),
            '限公开路径')
    return public(name)


def prepare(key, obj, record, target):
    require(record['result']=='待验' and record['run']=='-' and record['observations']=='-', '有记录的项目请按原流程手工追加')
    require(set(obj)==set(m.RUN)|{'rows'} and isinstance(obj['rows'],list) and len(obj['rows'])==1,'一次仅一项')
    row, = obj['rows']
    require(set(row)==set(m.ROW) and row['id']==key and row['result']=='待验','只接受单项待验')
    m.scalar(obj,m.RUN)
    m.scalar(row,m.ROW)
    require(all(x.strip() not in {'-','无','待验','未填'} for x in (row['action'],row['actual'],row['gap'])),'必须填写动作、实际与缺口')
    require(obj['worktree']=='codex/client-11','工作树用分支名')
    require(obj['channel'] in m.CHANNELS and obj['package'] not in m.HISTORICAL,'通道或旧包')
    require(not target.get('AC') or target['AC']==obj['package'],'非当前冻结包')
    require(obj['content']==PIN and obj['schema']=='15','仅 v0.10 schema 15')
    require(re.fullmatch('[a-f0-9]{40}',obj['commit']) and date.fromisoformat(obj['date'])>=date(2026,12,17),'版本日期')
    for field in ('binary','package'):
        m.digest(obj[field])
    subprocess.run(['git','merge-base','--is-ancestor',m.BASE,obj['commit']],cwd=ROOT,check=True)
    require(not re.search(r'(?i)password|passwd|cookie|authorization|bearer|credential|token|secret|/users/|https?://|@|口令|密码|密钥',
                          json.dumps(obj,ensure_ascii=False)), '疑似私密数据或绝对路径')
    report = report_path(obj['evidence'])
    require(any(re.search(r'(?<![A-Za-z0-9])'+key+r'(?![A-Za-z0-9])',line) and row['actual'] in line and row['gap'] in line
                and row['action'] in line for line in report.splitlines()),'报告须同行列出编号、动作、实际与缺口')
    require(obj['package'] in report and obj['channel'] in report,'报告未标明包和通道')
    return obj


def main():
    parser = argparse.ArgumentParser()
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--write-index',action='store_true')
    options.add_argument('--show',metavar='ID')
    options.add_argument('--list',metavar='关键词')
    options.add_argument('--draft',metavar='ID')
    options.add_argument('--prepare',metavar='ID')
    args = parser.parse_args()
    data = m.catalog()
    rows = build(data)
    path = HERE/'review.tsv'
    if args.write_index:
        require(path.resolve()==path and path.parent==HERE,'输出目录')
        require(not path.exists() or path.stat().st_nlink==1, '输出文件不能有硬链接')
        path.write_text(render(rows),encoding='utf8')
    require(path.resolve()==path and path.read_bytes()==render(rows).encode(),'索引过时，请复核变更后重建')
    records, target = state(data)
    lookup = {r['id']:r for r in rows}
    key = args.draft or args.prepare or args.show
    if key:
        require(key in lookup,'无此单项')
        if args.draft:
            obj = dict.fromkeys(m.RUN,'')
            obj.update(rows=[dict(dict.fromkeys(m.ROW,''),id=key,result='待验')])
        elif args.prepare:
            obj = prepare(key,json.load(sys.stdin,object_pairs_hook=m.unique),records[key],target)
        else:
            obj = dict(lookup[key],status=gap(records[key]),observations=records[key]['observations'])
            obj['locations'] = [location(obj[field]) for field in ('code','probe')]
        print(json.dumps(obj,ensure_ascii=False,indent=2))
        return
    if args.list:
        for r in rows:
            status = gap(records[r['id']])
            if (r['finding']==args.list if args.list in PRIOR else args.list in '\t'.join([*r.values(),status])):
                print(*(r[k] for k in ('id','name','finding','focus','case','entry')),status,sep='\t')
        return
    print('352 项',dict(PRIOR))
    print('记录状态',dict(Counter(gap(records[r['id']]) for r in rows)))


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        if '--prepare' in sys.argv:
            raise SystemExit('输入或证据不合格，未生成待验记录。请核对字段、版本和报告。') from None
        raise SystemExit(str(error)) from None
