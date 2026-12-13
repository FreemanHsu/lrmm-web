"""复核缺失掉落定义的控制流，只读取 SNAP ZoneServer 并经 stdin 交给 objdump。"""
import csv,json,re,hashlib,subprocess
from pathlib import Path
from collections import Counter
BASE=Path(__file__).resolve().parents[1]
def rows(file):
    with (BASE/'c'/(file+'.csv')).open() as f:return list(csv.DictReader(f))
def check():
    img='/Users/jun/Documents/lrmm/server-test/run/root-read.raw'
    raw=subprocess.run(['/opt/homebrew/opt/e2fsprogs/sbin/debugfs','-R','cat /root/mm2/server/zs1/ZoneServer',img],capture_output=True,check=True).stdout
    assert hashlib.sha256(raw).hexdigest()=='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
    data=subprocess.check_output(['/usr/bin/objdump','-d','--demangle','--no-show-raw-insn','-'],input=raw).decode(errors='replace')
    ops={int(h,16):s for h,s in re.findall(r'^\s*([\da-f]+):\s+(.+)$',data,re.M)}
    pins={
        0x8080f79:'S_ITEM_DATA::Reset',0x8080f87:'$0x4e20',0x806568a:'$0x0, 0x4(%eax)',
        0x80810ad:'0x83ccf84',0x8080472:'0x8378f8c',0x808057f:'0x8378fb4',0x80806ab:'0x8378fc8',
        0x80c6a43:'$0x64',0x80c6a57:'GetRandom',0x80c6a6e:'0x80c6bcf',0x80c6be3:'XMOB::DropItem',
        0x80c5664:'0x8378f8c',0x80c566d:'0x80c5954',0x80c56ce:'0x8378fb4',0x80c56dd:'0x814cc34',
        0x80c57a3:'$0x186a0',0x80c57aa:'GetRandom',0x80c57af:'$0x1',0x80c57b4:'0x80c56a0',
        0x80c57d0:'$0xb8',0x80c57db:'0x83ccf80',0x80c57e1:'0x4(%ebx)',0x80c57e4:'-0x58(%ebp)',
        0x8064df5:'$0x4e1e',0x8064dfa:'0x8064e51',0x80c5939:'-0x58(%ebp)',0x80c593e:'0x80c59a4',
        0x80c5947:'$0xa',0x80c59f3:'X_ZONE::AddFieldItem'}
    for va,s in pins.items():assert s in ops[va],hex(va)
    items={int(r['idx']) for r in rows('item')}
    missing=Counter()
    masked=[]
    for r in rows('mobitem'):
        slots={s:k for s,k,rate,count in json.loads(r['drops'])}
        for i in range(10):
            if not slots.get(i):
                masked.extend((int(r['idx']),j,k) for j,k in slots.items() if k and j>i)
                break
            if slots[i] not in items:missing[slots[i]]+=1
    assert masked==[(403,3,4365),(403,4,9999),(403,5,9999)]
    assert missing=={9999:1032,4369:6,4371:6}
    print('DropItem',len(pins),'checks, missing before break',dict(missing),'masked',masked)
if __name__=='__main__':check()
