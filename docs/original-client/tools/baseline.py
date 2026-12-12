"""Reindex original 1707 media and selected historical evidence, offline."""
import csv
import json
import hashlib
import struct
import sys
import wave
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

here = Path(__file__).resolve().parents[1]
repo = Path(sys.argv[2]) if len(sys.argv) > 2 else here.parents[1]
lab = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / 'Documents/lrmm'
output = Path(sys.argv[3]) if len(sys.argv) > 3 else here
client = lab / 'client-test/猎人mm客户端'
data = client / 'data'
sys.path[:0] = [str(repo / 'gateway'), str(repo / 'tools')]
from protocol import crypt, TABLE
from ina import resolve
from effect import parse_effect_ina

def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def dump(label, header, rows):
    (output / label).parent.mkdir(parents=True, exist_ok=True)
    with (output / (label+'.tsv')).open('w', newline='', encoding='utf-8') as file:
        out = csv.writer(file, delimiter='\t', lineterminator='\n')
        out.writerow(header.split())
        out.writerows(rows)

def read(name):
    datafile = data / 'script' / (name+'.sct')
    raw = crypt(datafile.read_bytes(), 123, TABLE[500])
    return [line.split('\t') for line in raw.decode('gb18030','replace').splitlines()
            if line.split('\t')[0].isdigit()]

def evidence():
    names = [
        ('选服实测','L02','选服单行与连接按钮'),('选角实测','L03','三槽与下方四按钮'),
        ('中文输入实测','L04','创建表单与五点分配后画面'),('进图实测','L05 V01 W03 I01 I02','新手区 HUD'),
        ('移动实测','V02 W33 W36','新手区 NPC 对话'),('分图跨图实测','V03 W25','象牙海岸落点'),
        ('分图返程实测','V03 W25','布迈返程'),('-mini第三轮连续坐标','V04 W09 W14','同屏重复点击坐标拼图'),
        ('-mini原路终点','V04 W09 W14','马吉利塔终点')]
    files = [('client-test/1707'+n+'.png',key,desc,'800×600 小窗') for n,key,desc in names]
    files.extend([
        ('resource-lab/research/runtime-observations.json','V04 V05 B09 W15 W21','移动、三宠和树前后人工记录','大窗推定'),
        ('resource-lab/research/runtime/calibration.json','V04 W09 W14','七路采样汇总','原生进程'),
        ('client-test/1707客户端实测.md','L01 L02 L03 L04 L05 L06 L08 L10 V03 V04','兼容、进退与跨服报告','双版本'),
        ('client-test/1707-mini走路时序.log','V04 W09 W14','上行至首个非空下行','800×600 小窗'),
        ('resource-lab/output/original-map-111-reference.png','V03 W25','布迈 HUD 原版参考图','800×600 小窗'),
        ('resource-lab/research/runtime/movement-samples.ndjson','V04 W09 W14','S11 观测源，非逐帧录像','原生进程'),
        ('client-test/1707回跳坐标实测.png','V04 W09 W14','反向坐标拼图，无输入时戳','800×600 小窗'),
        ('client-test/1707角色认证实测.png','L02 L03 L08 I06','选角台空位前显示认证处理中，非已返回空列表','800×600 小窗'),
        ('client-test/1707小窗口实测.png','L01','默认色，黑底及空白确定框，奇幻百变猎人','800×600 小窗'),
        ('client-test/1707游戏窗口.png','L01','默认色，黑底及空白确定框，磁星骑士','原包大窗'),
        ('client-test/1707单地图原路复测.png','W09 W14 V04','单地图副本第三轮12个HUD样本','800×600 小窗'),
        ('client-test/1707完整201图原路复测.png','W09 W14 V04','201图分组第三轮12个HUD样本','800×600 小窗')])
    rows=[]
    for i,(p,feat,scene,mode) in enumerate(files,1):
        f=lab/p
        size='-'
        if f.suffix=='.png':
            size='%dx%d'%struct.unpack('>II',f.read_bytes()[16:24])
        stamp=datetime.fromtimestamp(f.stat().st_mtime,timezone(timedelta(hours=8))).isoformat(timespec='seconds')
        rows.append((f'S{i:02}',feat,'E2',scene,mode,size,stamp,p,sha(f)))
    dump('evidence-index/history','id features grade scope client pixels mtime_SH path sha256',rows)

def routes():
    root = lab/'resource-lab/research/runtime'
    cal = json.loads((root/'calibration.json').read_text())
    assert sha(root/'movement-samples.ndjson') == cal['sample_sha256']
    reports = []
    for case in cal['cases']:
        for a in case['actors']:
            origin = case['epoch_ms']
            first, last = a['start_interval_ms']
            assert last == a['start_ms'] and first < last
            reports.append([case['name'], a['slot'], first-origin, last-origin,
                            a['samples'][-1]['ms'], a['stop_ms']-origin,
                            ' '.join(f'{x},{y}' for x,y in a['cells'])])
    assert len(reports)==28
    dump('evidence-index/movement','route slot prev_idle_ms first_moving_ms last_change_ms first_stopped_ms cells',reports)

def items():
    rows=read('item')
    assert all(len(r)>=23 for r in rows)
    dump('resources/items','id name kind stack_field candidate_slots icon_action icon_step label',
         [(r[0],r[1],r[9],r[7],','.join(r[14:17]),*divmod(int(r[4]),10000),r[22].split('@@')[0]) for r in rows])
    print('items',len(rows),len(set(r[0] for r in rows)),Counter(r[9] for r in rows))

def sounds():
    tracks=read('map')
    sounds=read('sound')
    files=sorted((data/'effect').glob('*.wav'))+sorted((data/'bgm').glob('*.mp3'))
    refs=[(row[0],f'effect/{int(row[1]):04}.wav') for row in sounds]
    refs.extend((row[0],'bgm/'+row[4]+'.mp3') for row in tracks)
    disk={p.relative_to(data).as_posix():p for p in files}
    rows=[]
    for name in sorted(set(disk)|{n for _,n in refs}):
        f=disk.get(name)
        rate=channels=frames='-'
        if f and f.suffix=='.wav':
            try:
                with wave.open(str(f)) as w:
                    rate,channels,frames=w.getframerate(),w.getnchannels(),w.getnframes()
            except (wave.Error,EOFError):
                rate='unparsed'
        rows.append([name,','.join(k for k,n in refs if n==name) or '-',rate,channels,frames,sha(f) if f else 'missing'])
    print('audio',len(files),len(refs),[r[0] for r in rows if r[-1]=='missing'])
    dump('resources/audio','data_path sound_row_or_map Hz channels samples_per_channel sha256',rows)

def actors():
    rows=[]
    for name,layers in [('hg000',[1,2,4]),('mh001',[0]),('mh059',[4]),('mh537',[0]),('ef170',[0]),('ef171',[0]),('es017',[0])]:
        ina=parse_effect_ina(data/'sprite'/(name+'.ina'))
        for act in ina['actions']:
            for d in range(ina['directions']):
                for layer in layers:
                    frames=[]
                    for step in act['steps']:
                        if step['layers'][layer]['frame']<0 or not step['layers'][layer]['flags'] & 32:
                            frames.append('-')
                        else:
                            i,flip=resolve(ina,act,step,layer,d)
                            frames.append(str(i)+('m' if flip else ''))
                    rows.append((name,act['id'],d,layer,len(frames),','.join(frames)))
    dump('resources/motion','ina action direction layer steps frames',rows)

if __name__=='__main__':
    assert sha(client/'MixMaster.exe')=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
    evidence()
    routes()
    items()
    sounds()
    actors()
