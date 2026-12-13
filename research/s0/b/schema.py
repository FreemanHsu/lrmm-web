"""Offline MySQL 5.0 FRM reader for the 1707 snapshot. Python 3, standard library."""
import argparse
import csv
from collections import Counter
import hashlib
import io
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
DEBUGFS = '/opt/homebrew/opt/e2fsprogs/sbin/debugfs'
DB = '/var/lib/mysql/'
SERVERS = ['lgs/LoginServer', 'gms/GameManagerServer', 'zs1/ZoneServer']
TYPES = {0:'DECIMAL', 1:'TINYINT', 2:'SMALLINT', 3:'INT', 4:'FLOAT', 5:'DOUBLE', 7:'TIMESTAMP',
         8:'BIGINT', 9:'MEDIUMINT', 10:'DATE', 11:'TIME', 12:'DATETIME', 13:'YEAR', 14:'DATE',
         15:'VARCHAR', 16:'BIT', 246:'DECIMAL', 247:'ENUM', 248:'SET', 249:'TINYBLOB',
         250:'MEDIUMBLOB', 251:'LONGBLOB', 252:'BLOB', 254:'CHAR'}
BITS = {1:8, 2:16, 3:32, 8:64, 9:24}

def read(cmd):
    return subprocess.check_output([DEBUGFS, '-R', cmd, str(IMAGE)], stderr=subprocess.DEVNULL)

def listing(path):
    return {s.split('/')[5]: s.split('/')[2] for s in read('ls -p '+path).decode().splitlines()
            if s and s.split('/')[5] not in ('.','..')}

def num(data, offset, size=2):
    return int.from_bytes(data[offset:offset+size], 'little')

def parse(raw):
    assert raw[:2] == b'\xfe\x01' and raw[2] in (9,10)
    form = num(raw,64+num(raw,4),4)
    n = num(raw,form+258)
    start = form+288+num(raw,form+260)
    end = start+17*n
    names = raw[end:end+num(raw,form+268)].split(b'\xff')[1:-1]
    assert len(names)==n==len(set(names))
    at=end+num(raw,form+268)
    enums=raw[at:at+num(raw,form+274)].split(b'\x00')[:-1]
    assert len(enums)==num(raw,form+270)
    fields=[]
    for i,name in enumerate(names):
        loc = start+17*i
        d = raw[loc:loc+17]
        flag, t = num(d,8), d[13]
        domain=enums[d[12]-1][1:-1].replace(b'\xff',b'|').decode('ascii') if d[12] else ''
        precision = ('u' if not flag&1 else 'i')+str(BITS[t]) if t in BITS else {
            4:'binary32', 7:'second', 12:'second',14:'day',247:'enum',248:'set',
            252:'65535 B max',251:'4294967295 B max'}.get(t, str(num(d,3))+' B max')
        fields.append(dict(precision=precision,domain=domain,name=name.decode('ascii'), ordinal=i+1, frm_offset=loc,
                           row_offset=num(d,5,3)-1, type=TYPES[t], length=num(d,3),
                           flag=hex(flag), nullable=int(bool(flag & 32768)),
                           collation=d[14]+256*d[11], interval=d[12], code=t))
    assert sum(c['nullable'] for c in fields)==num(raw,form+282)
    for i,c in enumerate(fields):
        c['bytes']=(fields[i+1]['row_offset'] if i+1<n else num(raw,16))-c['row_offset']
        assert c['bytes']>0
        if c['code'] in BITS:
            assert c['bytes']*8==BITS[c['code']]
    keys=[]
    k=num(raw,6)
    pos=k+6
    for _ in range(raw[k]):
        flags, length, count = num(raw,pos),num(raw,pos+2),raw[pos+4]
        pos+=8
        parts=[]
        for j in range(count):
            index=(num(raw,pos)&0x3fff)-1
            assert 0<=index<n and num(raw,pos+2)-1==fields[index]['row_offset']
            parts.append(fields[index]['name']+'('+str(num(raw,pos+7))+')')
            pos+=9
        keys.append(dict(unique=int(not flags&1),flags=hex(flags),parts=','.join(parts)))
    key_names=raw[pos:pos+num(raw,k+4)].split(b'\xff')[1:-1]
    assert len(key_names)==len(keys)
    for key,name in zip(keys,key_names):
        key['name']=name.decode('ascii')
    return fields,keys

def tables():
    for db,mode in sorted(listing(DB).items()):
        if not mode.startswith('04'):
            continue
        files=listing(DB+db)
        for member in sorted(files):
            if member.endswith('.frm'):
                path=DB+db+'/'+member
                raw=read('cat '+path)
                try:
                    fields,keys=parse(raw)
                except Exception:
                    print(path,raw[:10])
                    raise
                yield db+'.'+member[:-4],raw,fields,keys

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def tab(rows):
    output=io.StringIO()
    writer=csv.DictWriter(output,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()

def logical(t):
    return re.sub(r'_[0-9]$', '_*', t)

def extract():
    directory=HERE.parents[2]/'server/migration'
    with (directory/'mapping.tsv').open() as f:
        mapping={row['logical']:row['target'] for row in csv.DictReader(f,delimiter='\t')}
    programs=[]
    statements=[]
    for server in SERVERS:
        path='/root/mm2/server/'+server
        raw=read('cat '+path)
        programs.append(dict(id=server.split('/')[0],source='SNAP:'+path,status='verified',sha256=sha(raw)))
        for m in re.finditer(rb'[ -~]{10,}',raw):
            st=m.group().decode()
            verb=re.match(r'\s*(select|insert|update|replace|delete|load)\s',st,re.I)
            if verb:
                statements.append((programs[-1]['id'],m.start(),verb[1].upper(),st))
    index,columns,indices,sql=[],[],[],[]
    by_logical={}
    for t,raw,fields,keys in tables():
        db,table=t.split('.')
        name=logical(t)
        target=mapping['mysql.*' if db=='mysql' else name]
        assert raw[3]==9 and num(raw,51,4)==50095 and b'MyISAM' in raw
        if db not in ('mysql','test'):
            assert read('cat '+DB+db+'/db.opt').splitlines()==[b'default-character-set=latin1',b'default-collation=latin1_swedish_ci']
        if name not in by_logical:
            token=re.escape(name.split('.')[1]).replace(r'\*','%d')
            pattern=re.compile(r'(?<!\w)'+token+r'(?!\w)',re.I)
            for program,offset,verb,statement in statements:
                if db!='mysql' and pattern.search(statement):
                    references=[c['name'] for c in fields if re.search(r'\b'+re.escape(c['name'])+r'\b',statement,re.I)]
                    sql.append(dict(logical=name,program=program,file_offset=hex(offset),verb=verb,
                                    field_tokens=','.join(references)))
            by_logical[name]=(fields,keys)
        else:
            if name=='gamedata.u_BillItem_*':
                original=by_logical[name][0]
                assert [a['name'] for a,b in zip(original,fields) if a['flag']!=b['flag']]==['nKey','TakeType']
                assert [a['name'] for a in fields]==[a['name'] for a in original]
            else:
                assert by_logical[name]==(fields,keys),t
        index.append(dict(id=t,source='SNAP:'+DB+db+'/'+table+'.frm',status='verified',
                          logical=name,target=target,fields=len(fields),keys=len(keys),
                          pk=next((k['parts'] for k in keys if k['name']=='PRIMARY'),''),
                          sql_hits=sum(h['logical']==name for h in sql),collation=raw[38],
                          row_bytes=num(raw,16),frm_version=raw[2],mysql_version=num(raw,51,4),
                          engine='MyISAM',sha256=sha(raw)))
        columns.extend(dict(table=t,**c) for c in fields)
        indices.extend(dict(table=t,**k) for k in keys)
    assert set(mapping)=={n for n in by_logical if not n.startswith('mysql.')}|{'mysql.*'}
    counts=Counter(t['id'].split('.')[0] for t in index)
    assert counts==dict(gamedata=49,S_Data=34,Member=5,LogDB=8,Web_Account=3,mysql=17)
    assert set(db for db,mode in listing(DB).items() if mode.startswith('04'))==set(counts)|{'test'}
    assert not listing(DB+'test')
    print('physical',counts,'logical',len(by_logical),'fields',len(columns),'keys',len(indices),
          'primary',sum(bool(t['pk']) for t in index),'sql',len(sql))
    for db in counts:
        print(db, sum(c['table'].startswith(db+'.') for c in columns), 'fields',
              sum(k['table'].startswith(db+'.') for k in indices),'keys')
    return {'tables':index,'fields':columns,'keys':indices,'sql':sql,'programs':programs}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true',help='replace generated TSVs')
    args=p.parse_args()
    for stem,rows in extract().items():
        out=HERE/(stem+'.tsv')
        if args.write:
            out.write_text(tab(rows))
        else:
            assert out.read_text()==tab(rows),stem
