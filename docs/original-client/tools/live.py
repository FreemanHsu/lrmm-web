"""Append observations for this 1707 large-window session, preserving original hashes."""
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone, timedelta

base = Path(__file__).resolve().parents[1]
research = Path.home()/'Documents/lrmm/original-client-research'
target = base/'evidence-index/live.tsv'
known = set()
for p in (base/'systems').glob('*.tsv'):
    with p.open() as fh:
        known.update(row['id'] for row in csv.DictReader(fh,delimiter='\t'))
header = 'id features grade scope client pixels mtime_SH path sha256 duration_s streams'.split()
seen = set()
if target.exists():
    with target.open() as f:
        reader = csv.DictReader(f,delimiter='\t')
        assert reader.fieldnames == header
        seen = {row['id'] for row in reader}
rows = []
for line in sys.stdin:
    if not line.strip():
        continue
    key, features, scope = line.strip().split('\t')
    assert key not in seen and set(features.split()) <= known and key[1:].isdigit()
    seen.add(key)
    folder, ext = dict(R=('screenshots','png'),A=('audio','wav'),C=('recordings','mov'))[key[0]]
    f = research/folder/(key+'.'+ext)
    data = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',f]))
    stamp = datetime.fromtimestamp(f.stat().st_mtime,timezone(timedelta(hours=8))).isoformat(timespec='seconds')
    size = '-'
    types = []
    for s in data['streams']:
        types.append(s['codec_name'])
        if s['codec_type']=='video':
            size = f"{s['width']}x{s['height']}"
        elif s['codec_type']=='audio':
            types.append(f"{s['sample_rate']}Hz/{s['channels']}ch")
    assert f.stat().st_size>0
    rows.append([key,features,'E1',scope,'1707 大窗 1024×768',size,stamp,
                 f.relative_to(research.parent).as_posix(),hashlib.sha256(f.read_bytes()).hexdigest(),
                 data['format'].get('duration','-'),','.join(types)])
if rows:
    with target.open('a',encoding='utf-8',newline='') as f:
        out = csv.writer(f,delimiter='\t',lineterminator='\n')
        if not f.tell():
            out.writerow(header)
        out.writerows(rows)
    print('added',len(rows))
