"""只用 debugfs 的 ls、cat 和静态二进制头。禁止默认导出敏感配置。"""
from pathlib import Path
from collections import Counter
import io,csv, hashlib, json, re, struct, subprocess, sys

OUT = Path(__file__).resolve().parent
LAB = Path('/Users/jun/Documents/lrmm')
IMG = LAB/'server-test/run/root-read.raw'
ROOT = '/root/mm2/server'
SHA = '36c82b81e82bab8ac2834ad595061547694fa40e84f4ec4e8317bc33cb268fb7'
def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def read(op, path):
    assert op in ('cat','ls -p') and re.fullmatch(r'[/a-zA-Z0-9_.<>-]+',path)
    return subprocess.run(['/opt/homebrew/opt/e2fsprogs/sbin/debugfs','-R',op+' '+path,IMG],
                          capture_output=True,check=True).stdout

def ls(path):
    result={}
    for row in read('ls -p',path).splitlines():
        if not row: continue
        _,ino,mode,_,_,name,size,_=row.decode().split('/')
        if name not in ('.','..') and int(ino):
            result[name]=(int(ino),int(size) if size else None)
    return result

def elf(raw):
    assert raw[:6]==b'\x7fELF\x01\x01' and raw[18:20]==b'\x03\x00'
    base,=struct.unpack_from('<I',raw,32)
    size,n,idx=struct.unpack_from('<3H',raw,46)
    sections=[struct.unpack_from('<10I',raw,base+i*size) for i in range(n)]
    names=sections[idx][4]
    sections={raw[names+s[0]:].split(b'\0',1)[0].decode():s for s in sections}
    return dict(format='ELF32-LE-i386',dynamic='.dynamic' in sections,
                symbols=sections['.symtab'][5]//16,debug_info='.debug_info' in sections,
                cfg=sorted(set(x.decode() for x in re.findall(rb'[A-Za-z0-9_]+\.cfg\b',raw))))

def publish(file,body):
    if '--write' in sys.argv:(OUT/file).write_text(body)
    else:assert (OUT/file).read_text()==body,file
def save(file,data):
    publish(file,json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n')

def run():
    if '--full' in sys.argv:
        with IMG.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=SHA: raise ValueError('镜像有变化')
    assert IMG.stat().st_size==9368593920
    report={'SNAP':SHA,'bytes':IMG.stat().st_size,'LAB':{},'elf':{},'config':{},'database':{}}
    for file in ['1707服务端实测.md','run/start-services.sh','run/start-zones.sh']:
        report['LAB']['server-test/'+file]=digest((LAB/'server-test'/file).read_bytes())
    rows=[]
    def add(src,role,status='verified',num=None):
        raw=read('cat',src if num is None else f'<{num}>')
        if not raw: raise ValueError(src)
        rows.append([src,role,status,len(raw),digest(raw)])
        return raw
    for i,name in enumerate(('lgs/LoginServer','gms/GameManagerServer','zs1/ZoneServer'),1):
        raw=add(f'/root/Desktop/{i}','launcher')
        d,b=name.split('/')
        assert ('cd '+ROOT+'/'+d).encode() in raw and ('./'+b).encode() in raw
        report['elf'][name]=elf(add(ROOT+'/'+name,'program'))
        for file in sorted(ls(ROOT+'/'+d)):
            if file.endswith('.cfg'):
                src=ROOT+'/'+d+'/'+file
                cfg=add(src,'config')
                report['config'][src]={k.decode():v.decode() for k,v in
                    re.findall(rb'^([A-Za-z_0-9]+)=([.A-Za-z_0-9]+)',cfg,re.M)
                    if k.endswith((b'_PORT',b'_NAME',b'_RATE',b'_FLAG',b'_ENABLE')) or
                    k in (b'EXP',b'MYVERSION',b'GMS_NUM',b'ZC_MAXCLIENT',b'EXE_VERSION')}
                if file=='myzone.cfg': order=[int(x) for x in cfg.splitlines()]
            elif file.endswith('~'): rows.append([ROOT+'/'+d+'/'+file,'backup','excluded',ls(ROOT+'/'+d)[file][1],''])
    assert len(set(order))==len(order)
    positions={m:i+1 for i,m in enumerate(order)}
    for d in ('map','script'):
        base=ROOT+'/zs1/'+d
        for file,(ino,size) in sorted(ls(base).items()):
            src=base+'/'+file
            if d=='map' and re.fullmatch(r'\d+\.xmp',file):
                pos=positions.get(int(file[:-4]))
                kind=('group-a' if pos%2 else 'group-b') if pos else 'unlisted'
                raw=add(src,kind,'verified' if pos else 'excluded',ino)
            elif d=='script' and file.lower().endswith('.lua'):
                raw=add(src,'lua','partial',ino)
                rows[-1][1]='lua51' if raw[:5]==b'\x1bLuaQ' else 'text'
            else:
                rows.append([src,'other','excluded',size,''])
                continue
            assert len(raw)==size
    report['map_order']=order
    mysql='/var/lib/mysql/'
    for db,(_,size) in sorted(ls(mysql.rstrip('/')).items()):
        if size is None:
            report['database'][db]=sum(f.endswith('.frm') for f in ls(mysql+db))
    def schema(path):
        return {f:digest(read('cat',f'<{ino}>')) for f,(ino,_) in ls(path).items() if f.endswith('.frm')}
    old,new=schema(ROOT+'/gamedata'),schema(mysql+'gamedata')
    report['schema_compare']={f:('same' if old.get(f)==new.get(f) else 'different' if f in old and f in new
        else 'copy_only' if f in old else 'mysql_only') for f in sorted(set(old)|set(new))}
    data=ls(ROOT+'/data')
    report['archives']={f:len(ls(ROOT+'/data/'+f)) for f,(ino,size) in sorted(data.items()) if size is None}
    assert not ls(ROOT+'/zs2')
    report['counts']=Counter(x[1] for x in rows)
    report['coverage']=Counter(x[2] for x in rows)
    with io.StringIO() as fh:
        w=csv.writer(fh,delimiter='\t',lineterminator='\n')
        w.writerow(['id','role','status','bytes','sha256'])
        w.writerows(rows)
        publish('assets.tsv',fh.getvalue())
    save('sources.json',report)
    print(report['counts'],report['coverage'],Counter(report['schema_compare'].values()))

if __name__=='__main__': run()
